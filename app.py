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

import agents
import privacy
import library
import support
import workflow
from workflow import Conflict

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
    for old in INDEX.keys() - set(rows):
        del INDEX[old]
    missing = [row for row in rows if row not in INDEX]
    while len(missing) > 18:
        batch, missing = missing[:18], missing[18:]
        vectors = ollama(
            "embed",
            model="qwen3-embedding:0.6b",
            input=[" ".join(row[1:]) for row in batch],
            keep_alive="15s",
        )["embeddings"]
        INDEX.update(zip(batch, vectors, strict=True))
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
    history = [privacy.protect(text) for text in history]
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
    if followup or any(
        query.casefold().strip(" .!?") == prev.casefold().strip(" .!?")
        for prev in history[:-1]
    ):
        return dict(
            answer="Kirjaa tukipyyntöön, mitä kokeilit ja miten ongelma vaikuttaa työhön.",
            sources=[],
            handoff=True,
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
        rows = library.rows(db)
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
                    "describes the same issue as this article, otherwise false. Article: "
                    + title
                    + " "
                    + solution,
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


def process(db, path, data):
    if path == "/assist":
        return agents.document(data)
    if path == "/stats":
        return agents.statistics(db)
    if path == "/mask":
        text = privacy.protect(data.get("text"))
        if len(text) > 600:
            raise ValueError()
        return dict(text=text)
    if path in ("/library", "/candidate", "/preview", "/approve", "/withdraw"):
        return library.process(db, path, data)
    if path == "/chat":
        history = data.get("history")
        if (
            isinstance(history, list)
            and 1 <= len(history) <= 8
            and all(isinstance(s, str) and s.strip() and len(s) <= 600 for s in history)
        ):
            result = chat(db, history)
            sources = dict(db.execute("SELECT id,source FROM cards"))
            result["sources"] = [
                (key, title, solution + ("\n" + sources[key] if key in sources else ""))
                for key, title, solution in result["sources"]
            ]
            return result
    return workflow.process(db, path, data)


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
