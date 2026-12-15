"""Loopback-only Finnish support assistant."""

import json
import secrets
from pathlib import Path
import math
import sqlite3
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, BoundedSemaphore

import support

HOST = "127.0.0.1:8765"
LOCK = Lock()
INDEX = {}


def ollama(route, **body):
    with closing(HTTPConnection("127.0.0.1", 11434, timeout=180)) as client:
        client.request(
            "POST",
            "/api/" + route,
            json.dumps(body),
            {"Content-Type": "application/json"},
        )
        response = client.getresponse()
        if response.status != 200:
            raise OSError(response.status)
        return json.load(response)


def rank(rows, query):
    missing = [row for row in rows if row not in INDEX]
    inputs = [" ".join(row[1:]) for row in missing] + [query]
    vectors = ollama("embed", model="qwen3-embedding:0.6b", input=inputs, keep_alive=0)[
        "embeddings"
    ]
    INDEX.update(zip(missing, vectors[:-1], strict=True))
    # Ollama embed returns unit vectors.
    return sorted(
        ((math.sumprod(INDEX[row], vectors[-1]), row) for row in rows), reverse=True
    )


def chat(db, history):
    query = history[-1]
    matches = support.search(db, query)
    followup = not matches and query.lower().strip(" .!?") in {
        "ei auttanut",
        "kokeilin jo",
        "ei vieläkään",
        "ei toimi vieläkään",
        "kokeilin jo, ei auttanut",
        "mitä seuraavaksi",
        "ei toimi edelleen",
    }
    if followup:
        for previous in reversed(history[:-1]):
            matches = support.search(db, previous)
            if matches:
                return dict(
                    answer="Kiitos tarkistuksesta. Kirjaa kokeilemasi vaiheet "
                    "tukipyyntöön ja ota yhteys IT-tukeen.",
                    sources=matches,
                )
    if matches:
        matches.sort(key=lambda hit: hit[0] not in ("KB-012", "KB-013"))
        return dict(
            answer="Kokeile alla olevaa ohjetta. Kerro, jos se ei auta."
            if len(matches) == 1
            else "Löysin useita ohjeita. Tarkista, mikä sopii tilanteeseesi.",
            sources=matches,
        )
    miss = dict(
        answer="En löytänyt sopivaa ohjetta. Kerro laitteen tai sovelluksen nimi "
        "tai täydennä tukipyyntö.",
        sources=[],
    )
    if not LOCK.acquire(blocking=False):
        return dict(
            answer="Paikallinen malli on varattu. Yritä hetken päästä uudelleen.",
            sources=[],
        )
    try:
        rows = db.execute(
            "SELECT id,title,keywords,solution FROM articles ORDER BY id"
        ).fetchall()
        ranked = rank(rows, query)
        if (
            not ranked
            or ranked[0][0] < 0.50
            or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.10)
        ):
            return miss
        key, title, _, solution = ranked[0][1]
        # Constrain the model to relevance assessment. Never render its free text.
        result = ollama(
            "chat",
            model="qwen2.5:3b",
            stream=False,
            keep_alive=0,
            format={
                "type": "object",
                "properties": {"relevant": {"type": "boolean"}},
                "required": ["relevant"],
            },
            options=dict(temperature=0, num_ctx=2048, num_predict=24),
            messages=[
                dict(
                    role="system",
                    content="Classify two Finnish helpdesk texts. Set relevant to true if the user "
                    "describes the same issue as this article, otherwise false. Article: " + title + " " + solution,
                ),
                dict(role="user", content=query),
            ],
        )
        if json.loads(result["message"]["content"]).get("relevant") is True:
            return dict(
                answer="Tämä ohje saattaa auttaa. Vastaako se tilannettasi?",
                sources=[(key, title, solution)],
            )
        return miss
    except (
        OSError,
        HTTPException,
        ValueError,
        KeyError,
        AttributeError,
        IndexError,
        TypeError,
    ):
        return dict(
            answer="Ollama ei vastannut oikein. Avainsanahaku toimii edelleen. "
            "Tarkista paikallinen palvelu ja mallit.",
            sources=[],
        )
    finally:
        LOCK.release()


class Conflict(Exception):
    pass


def number(value):
    if type(value) is not int or not 1 <= value < 2**63:
        raise ValueError()
    return value


def process(db, path, data):
    if path == "/chat":
        history = data.get("history")
        if (
            isinstance(history, list)
            and 1 <= len(history) <= 8
            and all(isinstance(s, str) and s.strip() and len(s) <= 600 for s in history)
        ):
            return chat(db, history)
    if path == "/tickets":
        before = number(data.get("before", 2**63 - 1))
        rows = db.execute(
            "SELECT id,created_at,substr(issue,1,100) FROM tickets "
            "WHERE id < ? ORDER BY id DESC LIMIT 21",
            (before,),
        ).fetchall()
        return dict(items=rows[:20], more=len(rows) > 20)
    if path == "/ticket":
        row = db.execute(
            "SELECT issue,impact,attempted,revision FROM tickets WHERE id=?",
            (number(data.get("id")),),
        ).fetchone()
        if not row:
            raise Conflict()
        return dict(fields=row[:3], revision=row[3])
    if path in ("/save", "/update") and data.get("confirmed") is True:
        fields = [data.get(k) for k in ("issue", "impact", "attempted")]
        if all(isinstance(s, str) and s.strip() and len(s) <= 2000 for s in fields):
            with db:
                if path == "/update":
                    key = number(data.get("id"))
                    revision = number(data.get("revision"))
                    changed = db.execute(
                        "UPDATE tickets SET issue=?,impact=?,attempted=?,"
                        "revision=revision+1 WHERE id=? AND revision=?",
                        (*[s.strip() for s in fields], key, revision),
                    )
                    if not changed.rowcount:
                        raise Conflict()
                    return dict(id=key)
                return dict(
                    id=db.execute(
                        "INSERT INTO tickets(issue,impact,attempted) VALUES(?,?,?)",
                        [s.strip() for s in fields],
                    ).lastrowid
                )
    raise ValueError()


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *args):
        pass

    def reply(self, status, body, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; "
            "style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        assets = {
            "/": ("index.html", "text/html"),
            "/ui.js": ("ui.js", "text/javascript"),
            "/style.css": ("style.css", "text/css"),
        }
        if self.path in assets and self.headers.get("Host") == HOST:
            name, mime = assets[self.path]
            self.reply(200, Path(__file__).with_name(name).read_bytes(), mime)
        else:
            self.reply(404, b"{}")

    def do_POST(self):
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
            or self.headers.get_content_type() != "application/json"
        ):
            return self.reply(403, b"{}")
        if not secrets.compare_digest(
            self.headers.get("Authorization", "").encode(),
            b"Bearer " + self.server.access_key,
        ):
            return self.reply(401, b"{}")
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 80000:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
            if self.path == "/unlock":
                return self.reply(200, b"{}")
            with closing(sqlite3.connect(support.DATABASE)) as db:
                result = process(db, self.path, data)
        except (ValueError, TypeError):
            return self.reply(400, b"{}")
        except Conflict:
            return self.reply(409, b"{}")
        except sqlite3.Error:
            return self.reply(500, b"{}")
        self.reply(200, json.dumps(result).encode())


class Server(ThreadingHTTPServer):
    slots = BoundedSemaphore(12)

    def process_request(self, request, address):
        self.slots.acquire()
        super().process_request(request, address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


if __name__ == "__main__":
    with Server(("127.0.0.1", 8765), Handler) as server:
        with closing(support.connect()) as connection:
            support.initialize(connection)
        server.access_key = secrets.token_hex(32).encode()
        keyfile = Path(__file__).with_name("access.key")
        keyfile.unlink(missing_ok=True)
        with keyfile.open("xb") as file:
            file.write(server.access_key)
        print("http://" + HOST + "/   Key file: " + str(keyfile), flush=True)
        try:
            server.serve_forever()
        finally:
            keyfile.unlink(missing_ok=True)
