"""Loopback-only Finnish support assistant."""

from collections import Counter
from time import perf_counter
import json
import os
import re
from http.cookies import SimpleCookie, CookieError
import identity
import guidepacks
import incidents
import finnish
import desk
import entra
import backups
import vault
from waitress import serve
from pathlib import Path
import math
import sqlcipher3 as sqlite3
from contextlib import closing
from http.client import HTTPConnection, HTTPException

from threading import Lock

import bridge
import performance
import routing
import quality
import agents
import privacy
import library
import support
import workflow
from workflow import Conflict

HOST = "127.0.0.1:8765"
LOCK = Lock()
INDEX = {}
METRIC_LOCK = Lock()
COUNTS = Counter()


def diagnostics():
    with METRIC_LOCK:
        return dict(
            keyword_only=os.getenv("SUPPORT_KEYWORD_ONLY") == "1",
            busy=LOCK.locked(),
            strands=os.getenv("SUPPORT_STRANDS") == "1",
            counts=dict(COUNTS),
            stages=performance.snapshot(),
        )


def measured_model(route, **body):
    performance.model_call()
    with METRIC_LOCK:
        COUNTS[route] += 1
    return ollama(route, **body)


def ollama(route, **body):
    host = (
        "host.docker.internal"
        if os.getenv("SUPPORT_CONTAINER") == "1"
        and os.getenv("SUPPORT_DOCKER_OLLAMA") == "1"
        else "127.0.0.1"
    )
    with closing(HTTPConnection(host, 11434, timeout=180)) as client:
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
        vectors = measured_model(
            "embed",
            model="qwen3-embedding:0.6b",
            input=[" ".join(row[1:]) for row in batch],
            keep_alive="15s",
        )["embeddings"]
        INDEX.update(zip(batch, vectors, strict=True))
    inputs = [" ".join(row[1:]) for row in missing] + [query]
    vectors = measured_model(
        "embed", model="qwen3-embedding:0.6b", input=inputs, keep_alive=0
    )["embeddings"]
    INDEX.update(zip(missing, vectors[:-1], strict=True))
    # Ollama embed returns unit vectors.
    return sorted(
        ((math.sumprod(INDEX[row], vectors[-1]), row) for row in rows), reverse=True
    )


def chat(db, history, *, keyword_only=None):
    start = perf_counter()
    steps = []

    def stage(label):
        steps.append(label)

    result = resolve(db, history, keyword_only, stage)
    result["steps"] = steps
    method = result.setdefault("method", "keyword" if result["sources"] else "dialog")
    with METRIC_LOCK:
        if "strands" in steps:
            COUNTS["graphs"] += 1
        COUNTS[method] += 1
        COUNTS["queries"] += 1
        COUNTS["ms"] += round((perf_counter() - start) * 1000)
    return result


@performance.measure("privacy")
def protect_history(history):
    return [privacy.protect(text) for text in history]


@performance.measure("search")
def lookup(db, query):
    return support.search(db, query)


def resolve(db, history, keyword_only, stage):
    history = protect_history(history)
    stage("privacy")
    query = history[-1]
    matches = lookup(db, query)
    stage("search")
    followup = not matches and query.lower().strip(" .!?") in {
        "ei auttanut",
        "ei auta",
        "ei pelitä",
        "ei auttanu",
        "ei toimi vieläkää",
        "ei vieläkään toimi",
        "ei toimi",
        "tein jo",
        "kokeilin jo",
        "ei vieläkään",
        "ei toimi vieläkään",
        "kokeilin jo, ei auttanut",
        "mitä seuraavaksi",
        "ei toimi edelleen",
    }
    if (followup and len(history) > 1) or any(
        query.casefold().strip(" .!?") == prev.casefold().strip(" .!?")
        for prev in history[:-1]
    ):
        return dict(
            answer="Kirjaa tukipyyntöön, mitä kokeilit ja miten ongelma vaikuttaa työhön.",
            sources=[],
            handoff=True,
        )
    if not matches and len(history) == 1:
        question = finnish.clarify(query)
        if question:
            return question
    if matches:
        matches.sort(key=lambda hit: hit[0] not in ("KB-012", "KB-013"))
        return dict(
            answer="Kokeile alla olevaa ohjetta. Kerro, jos se ei auta."
            if len(matches) == 1
            else "Löysin useita ohjeita. Tarkista, mikä sopii tilanteeseesi.",
            sources=matches,
        )
    miss = dict(
        method="miss",
        answer="En löytänyt sopivaa ohjetta. Kerro laitteen tai sovelluksen nimi "
        "tai täydennä tukipyyntö.",
        sources=[],
    )
    if keyword_only is None:
        keyword_only = os.getenv("SUPPORT_KEYWORD_ONLY") == "1"
    if keyword_only:
        return miss
    if not LOCK.acquire(blocking=False):
        return dict(
            method="busy",
            answer="Paikallinen malli on varattu. Yritä hetken päästä uudelleen.",
            sources=[],
        )
    try:
        miss["method"] = "weak"
        rows = library.rows(db)
        use_graph = os.getenv("SUPPORT_STRANDS") == "1"

        @performance.measure("embed")
        def retrieve():
            if use_graph:
                stage("strands")
            stage("embed")
            ranked = rank(rows, query)
            if (
                not ranked
                or any(not math.isfinite(score) for score, _ in ranked)
                or ranked[0][0] < 0.50
                or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.10)
            ):
                return None
            return ranked[0][1]

        @performance.measure("review")
        def verify(candidate):
            stage("review")
            key, title, _, solution = candidate
            # Constrain the model to relevance assessment. Never render its free text.
            result = measured_model(
                "chat",
                model="qwen2.5:3b",
                stream=False,
                keep_alive=0,
                format={
                    "type": "object",
                    "properties": {"relevant": {"type": "boolean"}},
                    "required": ["relevant"],
                    "additionalProperties": False,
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
            return candidate, json.loads(result["message"]["content"])

        reviewed = routing.coordinate(retrieve, verify, strands=use_graph)
        if reviewed is None:
            return miss
        (key, title, _, solution), decision = reviewed
        if (
            isinstance(decision, dict)
            and set(decision) == {"relevant"}
            and decision["relevant"] is True
        ):
            return dict(
                method="semantic",
                answer="Tämä ohje saattaa auttaa. Vastaako se tilannettasi?",
                sources=[(key, title, solution)],
            )
        miss["method"] = "rejected"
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
            method="error",
            answer="Ollama ei vastannut oikein. Avainsanahaku toimii edelleen. "
            "Voit tehdä tukipyynnön suoraan.",
            sources=[],
        )
    finally:
        LOCK.release()


def process(db, path, data, owner=None, scope=None):
    if path in desk.ROUTES:
        return desk.process(db, path, data, owner)
    if path == "/assist":
        return agents.document(data)
    if path == "/stats":
        ratings = quality.summary(db)
        return dict(
            agents.statistics(db),
            clusters=agents.clusters(db),
            ratings=ratings,
            by_method=quality.by_method(db),
            review=[key for key, yes, no in ratings if no >= 3 and no > yes],
            usage=quality.usage(db),
        )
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
    return workflow.process(db, path, data, owner, scope)


ASSETS = {
    "/language.js": ("docs/language.js", "text/javascript"),
    "/transfer.js": ("transfer.js", "text/javascript"),
    "/catalog.js": ("docs/catalog.js", "text/javascript"),
    "/suggest.js": ("docs/suggest.js", "text/javascript"),
    "/desk.js": ("docs/desk.js", "text/javascript"),
    "/desk.css": ("docs/desk.css", "text/css"),
    "/": ("index.html", "text/html"),
    "/ui.js": ("ui.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
HEADERS = [
    ("Cache-Control", "no-store"),
    ("X-Frame-Options", "DENY"),
    (
        "Content-Security-Policy",
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    ),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
]


class Application:
    def __init__(self, origin=None):
        self.origin = origin or "http://" + HOST
        if self.origin != "http://" + HOST and not re.fullmatch(
            r"https://[a-z0-9.-]+(?::[0-9]{1,5})?", self.origin
        ):
            raise ValueError("Use HTTPS for remote access")
        self.secure = self.origin.startswith("https:")
        self.cookie = "__Host-support" if self.secure else "support_local"
        self.ballots = quality.Ballots()
        self.sessions = identity.Sessions()
        self.digest = os.getenv("SUPPORT_API_SHA256", "")
        if self.digest and not re.fullmatch("[a-f0-9]{64}", self.digest):
            raise ValueError("Invalid API token digest")
        self.entra = entra.configured(self.origin)

    def session_cookie(self, token):
        value = f"{self.cookie}={token}; HttpOnly; Path=/; SameSite=Strict"
        if self.secure:
            value += "; Secure"
        if not token:
            value += "; Max-Age=0"
        return ("Set-Cookie", value)

    def dispatch(self, env, path, data, db):
        if path == "/sso/start" and self.entra:
            url, binder = self.entra.start()
            return dict(url=url), [
                (
                    "Set-Cookie",
                    f"__Host-flow={binder}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=300",
                )
            ]
        if path == "/login":
            token, result = self.sessions.login(db, data)
            identity.event(db, result["username"], "login")
            return result, [self.session_cookie(token)]
        cookies = SimpleCookie(env.get("HTTP_COOKIE", ""))
        if self.cookie not in cookies:
            raise identity.Unauthorized()
        if path == "/sso/resume" and self.entra:
            token = cookies[self.cookie].value
            with self.sessions.lock:
                row = self.sessions.sessions.get(identity.token_id(token))
                if not row:
                    raise identity.Unauthorized()
                self.sessions.verify(db, token, row[4], "/mask")
                user = db.execute(
                    "SELECT role FROM accounts WHERE username=? AND external IS NOT NULL",
                    (row[0],),
                ).fetchone()
                if not user:
                    raise identity.Denied()
                return dict(
                    username=row[0], role=user[0], csrf=row[4], external=True
                ), []
        name, role, version = self.sessions.verify(
            db, cookies[self.cookie].value, env.get("HTTP_X_CSRF", ""), path
        )
        env["support.actor"] = name
        if path in guidepacks.ROUTES:
            try:
                result = guidepacks.process(db, path, data, env["HTTP_X_CSRF"])
            except OSError:
                raise ValueError() from None
            identity.event(db, name, "completed " + path)
            return result, []
        if path == "/report":
            report = workflow.listing(
                db, data, name if role == "requester" else None, report=True
            )
            identity.event(db, name, "report " + str(len(report["items"])))
            return report, []
        if path == "/library":
            return dict(
                library.process(db, path, data), transfer=guidepacks.options()
            ), []
        if path == "/incidents":
            return incidents.current(db), []
        if path == "/incident":
            notice = incidents.change(db, data)
            identity.event(
                db,
                name,
                "incident " + data["service"] + " " + (data["phase"] or "closed"),
            )
            return notice, []
        if path == "/configure":
            result = quality.configure(db, data)
            identity.event(db, name, "knowledge configuration")
            return result, []
        if path == "/feedback":
            return self.ballots.vote(db, env["HTTP_X_CSRF"], data), []
        if path == "/diagnostics":
            identity.event(db, name, "request /diagnostics")
            return diagnostics(), []
        if path == "/audit":
            return dict(
                events=db.execute(
                    "SELECT created_at,username,action FROM events ORDER BY id DESC LIMIT 100"
                ).fetchall()
            ), []
        if path in ("/mfa/start", "/mfa/confirm"):
            answer = self.sessions.setup(
                db, name, version, env["HTTP_X_CSRF"], path, data
            )
            identity.event(db, name, path)
            return answer, [self.session_cookie("")] if path == "/mfa/confirm" else []
        if path in (
            "/logout",
            "/ticket",
            "/tickets",
            "/asset",
            "/desk",
            "/case",
            "/stats",
            "/save",
            "/update",
            "/approve",
            "/withdraw",
            "/password",
            "/preview",
        ):
            identity.event(db, name, "request " + path)
        if path == "/logout":
            return {}, [self.session_cookie("")]
        if path == "/password":
            identity.replace_password(db, name, version, data.get("password"))
            return {}, [self.session_cookie("")]
        if role == "requester" and path == "/save":
            if (
                any(k in data for k in ("assigned", "device", "note"))
                or data.get("state", "Uusi") != "Uusi"
                or data.get("priority", "P3") != "P3"
                or data.get("resolution")
            ):
                raise identity.Denied()
        result = process(db, path, data, name, name if role == "requester" else None)
        if path == "/chat":
            try:
                quality.count_reply(db, result)
            except sqlite3.Error:
                pass  # A missed counter must not prevent assistance.
        if path == "/chat" and result["sources"]:
            result["receipts"] = self.ballots.issue(
                env["HTTP_X_CSRF"], result["sources"], result["method"]
            )
        return result, []

    def __call__(self, env, start):
        def reply(status, data=None, extra=(), mime="application/json"):
            start(
                status, HEADERS + [("Content-Type", mime + "; charset=utf-8"), *extra]
            )
            return [
                data if isinstance(data, bytes) else json.dumps(data or {}).encode()
            ]

        path = env["PATH_INFO"]
        if env.get("HTTP_HOST") != self.origin.split("//")[1]:
            return reply("403 Forbidden")
        if path.startswith(bridge.PREFIX):
            return bridge.endpoint(env, self.digest, reply)
        if env["REQUEST_METHOD"] == "GET" and path == "/features":
            return reply(
                "200 OK",
                dict(
                    entra=bool(self.entra),
                    brand=os.getenv("SUPPORT_NAME", "IT-tuki")[:48],
                    theme=os.getenv("SUPPORT_THEME", "blue"),
                ),
            )
        if env["REQUEST_METHOD"] == "GET" and path == "/entra/callback" and self.entra:
            headers = [
                (
                    "Set-Cookie",
                    "__Host-flow=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0",
                )
            ]
            try:
                binder = SimpleCookie(env.get("HTTP_COOKIE", ""))["__Host-flow"].value
                ref = self.entra.finish(env.get("QUERY_STRING", ""), binder)
                with closing(vault.connect()) as db:
                    token, result = self.sessions.external_login(db, ref)
                    identity.event(db, result["username"], "login entra")
                headers.extend([self.session_cookie(token), ("Location", "/#sso")])
            except Exception:
                # Never surface provider errors, codes or token payloads.
                headers.append(("Location", "/#sso-failed"))
            return reply("303 See Other", extra=headers)
        if env["REQUEST_METHOD"] == "GET" and path in ASSETS:
            name, mime = ASSETS[path]
            return reply(
                "200 OK", (Path(__file__).parent / name).read_bytes(), mime=mime
            )
        if (
            env["REQUEST_METHOD"] != "POST"
            or env.get("HTTP_ORIGIN") != self.origin
            or env.get("CONTENT_TYPE", "").split(";")[0] != "application/json"
        ):
            return reply("403 Forbidden")
        try:
            size = int(env.get("CONTENT_LENGTH") or "0")
            if not 0 < size <= 80000:
                raise ValueError()
            data = json.loads(env["wsgi.input"].read(size))
            if not isinstance(data, dict):
                raise ValueError()
            with closing(vault.connect()) as db:
                try:
                    result, extra = self.dispatch(env, path, data, db)
                except (
                    identity.Denied,
                    identity.Unauthorized,
                    identity.Limited,
                    Conflict,
                ) as exc:
                    route = (
                        path
                        if path
                        in identity.COMMON
                        | identity.STAFF
                        | identity.ADMIN
                        | {"/login"}
                        else "unknown"
                    )
                    identity.event(
                        db,
                        env.get("support.actor", "-"),
                        type(exc).__name__ + " " + route,
                    )
                    raise
                if path in (
                    "/save",
                    "/update",
                    "/password",
                    "/withdraw",
                    "/approve",
                    "/asset",
                ):
                    suffix = (
                        " #" + str(result["id"]) if path in ("/save", "/update") else ""
                    )
                    identity.event(
                        db, env["support.actor"], "completed " + path + suffix
                    )
            return reply("200 OK", result, extra)
        except identity.Limited:
            return reply("429 Too Many Requests")
        except identity.Unauthorized:
            return reply("401 Unauthorized")
        except identity.Denied:
            return reply("403 Forbidden")
        except Conflict:
            return reply("409 Conflict")
        except (CookieError, ValueError, TypeError, RecursionError):
            return reply("400 Bad Request")
        except sqlite3.Error:
            return reply("503 Service Unavailable")


if __name__ == "__main__":
    os.umask(0o077)
    with closing(vault.connect()) as connection:
        support.initialize(connection)
    application = Application(os.getenv("SUPPORT_ORIGIN"))
    backups.start()
    print(application.origin, flush=True)
    serve(
        application,
        host="0.0.0.0" if os.getenv("SUPPORT_CONTAINER") == "1" else "127.0.0.1",
        port=8765,
        threads=6,
        connection_limit=48,
        max_request_body_size=80000,
        max_request_header_size=16384,
        expose_tracebacks=False,
        channel_timeout=30,
    )
