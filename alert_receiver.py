"""Opt-in loopback Alertmanager sink for one fixed lab target."""

import argparse
import hmac
import json
import os
import re
import stat
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from waitress import serve

import desk
import vault
import workflow

LABELS = dict(
    alertname="LabUnavailable", instance="api:8000", job="api", severity="critical"
)
ACTOR = "system:alertmanager"
PORT = 18765


def credential(path):
    if (
        path.is_symlink()
        or not path.is_file()
        or stat.S_IMODE(path.stat().st_mode) & 0o077
    ):
        raise PermissionError("Use a private token file")
    token = path.read_text().strip()
    if not re.fullmatch("[0-9a-f]{64}", token):
        raise ValueError("Invalid token format")
    return token


def timestamp(raw):
    if not isinstance(raw, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
        raw,
    ):
        raise ValueError()
    return datetime.fromisoformat(raw).astimezone(timezone.utc)


def parse(data):
    if (
        not isinstance(data, dict)
        or data.get("version") != "4"
        or data.get("receiver") != "support"
        or type(data.get("truncatedAlerts")) is not int
        or data["truncatedAlerts"] != 0
    ):
        raise ValueError()
    alerts = data.get("alerts")
    if not isinstance(alerts, list) or len(alerts) != 1:
        raise ValueError()
    a = alerts[0]
    if (
        not isinstance(a, dict)
        or a.get("labels") != LABELS
        or a.get("status") not in ("firing", "resolved")
        or data.get("status") != a["status"]
    ):
        raise ValueError()
    start = timestamp(a.get("startsAt"))
    end = timestamp(a.get("endsAt")) if a["status"] == "resolved" else None
    now = datetime.now(timezone.utc)
    if (end and end < start) or not now - timedelta(days=1) <= (
        end or start
    ) <= now + timedelta(minutes=2):
        raise ValueError()
    return start.isoformat(), end.isoformat() if end else None


def apply(db, start, end):
    # The label set is fixed, so the normalized start identifies this episode.
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS lab_alerts(
        started TEXT PRIMARY KEY, ticket INTEGER REFERENCES tickets(id) ON DELETE SET NULL, ended TEXT)""")
        db.execute(
            "DELETE FROM lab_alerts WHERE ticket IS NULL AND datetime(coalesce(ended,started))<datetime('now','-2 days')"
        )
        old = db.execute(
            "SELECT ticket,ended FROM lab_alerts WHERE started=?", (start,)
        ).fetchone()
        if old:
            key, closed = old
            if key is None and end and not closed:
                db.execute(
                    "UPDATE lab_alerts SET ended=? WHERE started=?", (end, start)
                )
            if closed or not end or key is None:
                return "duplicate"
        else:
            key = workflow.insert_ticket(
                db,
                None,
                (
                    "LabUnavailable · api:8000 · kriittinen",
                    "Prometheus / Alertmanager · severity=critical · "
                    + start
                    + " · API ei vastaa mittauskyselyyn tai lab_available = 0.",
                    "Tarkista /health, up ja lab_available. Automaattista korjausta ei tehty.",
                    "P1",
                    "Uusi",
                    "",
                    "Uusi",
                ),
            )
            db.execute("INSERT INTO lab_alerts VALUES(?,?,NULL)", (start, key))
            desk.record(db, key, ACTOR, "Hälytys vastaanotettu", start)
        if end:
            db.execute("UPDATE lab_alerts SET ended=? WHERE started=?", (end, start))
            note = (
                "Hälytys poistui "
                + end
                + ". Varmista palvelun toiminta ennen ratkaisua."
            )
            desk.record(db, key, ACTOR, "Hälytys poistui", note)
            db.execute(
                """UPDATE tickets SET revision=revision+1,
            attempted=CASE WHEN length(attempted)+length(?)+1<=2000 AND state!='Ratkaistu'
             THEN attempted||char(10)||? ELSE attempted END WHERE id=?""",
                (note, note, key),
            )
            return "resolved"
        return "created"


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError()
    return result


def listener(token):
    def handle(env, start):
        def reply(code):
            start(code, [("Cache-Control", "no-store"), ("Content-Length", "0")])
            return [b""]

        if (
            env["PATH_INFO"] != "/alerts"
            or env["REQUEST_METHOD"] != "POST"
            or env.get("QUERY_STRING")
        ):
            return reply("404 Not Found")
        if env.get("HTTP_ORIGIN") or not hmac.compare_digest(
            env.get("HTTP_AUTHORIZATION", "").encode(), ("Bearer " + token).encode()
        ):
            return reply("401 Unauthorized")
        try:
            n = int(env.get("CONTENT_LENGTH") or "0")
            if (
                not 0 < n <= 16384
                or env.get("CONTENT_TYPE", "").split(";")[0] != "application/json"
            ):
                raise ValueError()
            values = parse(
                json.loads(env["wsgi.input"].read(n).decode(), object_pairs_hook=unique)
            )
        except (ValueError, TypeError, OverflowError, RecursionError):
            return reply("400 Bad Request")
        try:
            with closing(vault.connect()) as db:
                action = apply(db, *values)
        except (OSError, vault.sql.Error, ValueError):
            return reply("503 Service Unavailable")
        print(action, flush=True)
        return reply("200 OK")

    return handle


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--token-file", type=Path, required=True)
    args = parser.parse_args()
    handler = listener(credential(args.token_file))
    with closing(vault.connect()) as db:
        db.execute("SELECT revision FROM tickets LIMIT 0")
    serve(
        handler,
        host="127.0.0.1",
        port=PORT,
        threads=2,
        connection_limit=16,
        max_request_body_size=16384,
        max_request_header_size=8192,
        channel_timeout=10,
        expose_tracebacks=False,
    )
