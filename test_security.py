"""Authenticated integration tests against disposable encrypted databases."""

import json
import os
import pyotp
import secrets
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from waitress import create_server
import app
import identity
import support
import vault


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    k: ""
                    for k in (
                        "SUPPORT_KMS_ARN",
                        "SUPPORT_KMS_BLOB",
                        "SUPPORT_ENTRA_TENANT",
                        "SUPPORT_ENTRA_CLIENT",
                        "SUPPORT_ENTRA_SECRET_FILE",
                    )
                },
            )
        )
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for key, file in [("DATABASE", "test.db"), ("KEY", "key")]:
            self.enterContext(patch.object(vault, key, self.root / file))

    def test_conversion(self):
        with closing(sqlite3.connect(vault.DATABASE)) as db:
            support.initialize(db)
            db.execute("DROP TABLE accounts")
            db.execute("DROP TABLE events")
            app.process(
                db,
                "/save",
                dict(
                    issue="Legacy case", impact="Test", attempted="None", confirmed=True
                ),
            )
            db.execute("DROP TABLE ticket_events")
            db.execute("DROP TABLE devices")
            for table in (
                "method_ratings",
                "ratings",
                "vocabulary",
                "retired",
                "usage_counts",
                "incidents",
            ):
                db.execute("DROP TABLE " + table)
        vault.migrate()
        content = vault.DATABASE.read_bytes()
        self.assertNotIn(b"Legacy case", content)
        self.assertFalse(content.startswith(b"SQLite format 3"))
        with closing(vault.connect()) as db:
            self.assertEqual(
                app.process(db, "/ticket", {"id": 1})["fields"][0], "Legacy case"
            )
            self.assertFalse(app.process(db, "/tickets", {}, scope="alice")["items"])
        with (
            closing(sqlite3.connect(vault.DATABASE)) as db,
            self.assertRaises(sqlite3.DatabaseError),
        ):
            db.execute("SELECT count(*) FROM tickets")
        with patch.object(vault, "KEY", self.root / "wrong"):
            vault.create_key()
            with self.assertRaises(vault.sql.DatabaseError):
                vault.connect()
        with self.assertRaises(ValueError):
            vault.migrate()
        self.assertEqual(content, vault.DATABASE.read_bytes())

    def test_permissions(self):
        vault.create_key()
        vault.KEY.chmod(0o644)
        with self.assertRaises(PermissionError):
            vault.connect(create=True)

    def test_no_default(self):
        with self.assertRaises(FileNotFoundError):
            vault.connect()
        self.assertFalse(vault.DATABASE.exists())


class HttpTests(unittest.TestCase):
    setUp = VaultTests.setUp

    def start(self):
        vault.create_key()
        self.password = secrets.token_urlsafe(24)
        with closing(vault.connect(create=True)) as db:
            support.initialize(db)
            for name, role in (
                ("alice", "requester"),
                ("bob", "requester"),
                ("support", "support"),
                ("admin", "admin"),
            ):
                identity.create(db, name, role, self.password, reset=name == "admin")
        self.app = app.Application()
        self.server = create_server(self.app, host="127.0.0.1", port=0, threads=2)
        stop = threading.Event()

        def run():
            while not stop.is_set():
                self.server.asyncore.loop(timeout=0.05, map=self.server._map, count=1)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        self.addCleanup(self.server.asyncore.close_all, self.server._map)
        self.addCleanup(self.server.task_dispatcher.shutdown)
        self.addCleanup(thread.join, 2)
        self.addCleanup(stop.set)
        self.headers = {
            "Host": app.HOST,
            "Origin": "http://" + app.HOST,
            "Content-Type": "application/json",
        }

    def request(self, path, data=None, status=200, **headers):
        with closing(
            HTTPConnection("127.0.0.1", self.server.effective_port, timeout=5)
        ) as client:
            client.request("POST", path, json.dumps(data or {}), self.headers | headers)
            response = client.getresponse()
            self.assertEqual(response.status, status, path)
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            result = json.load(response)
            if path == "/login" and status == 200:
                cookie = response.getheader("Set-Cookie")
                self.assertIn("HttpOnly", cookie)
                self.assertIn("SameSite=Strict", cookie)
                self.headers.update(
                    {"Cookie": cookie.split(";")[0], "X-CSRF": result["csrf"]}
                )
            return result

    def login(self, name):
        return self.request("/login", dict(username=name, password=self.password))

    def test_boundary(self):
        self.start()
        for override in [
            {"Host": "other"},
            {"Origin": "null"},
            {"Content-Type": "text/plain"},
        ]:
            self.request("/tickets", status=403, **override)
        self.request("/tickets", status=401)
        self.login("alice")
        self.request("/tickets", status=403, **{"X-CSRF": ""})
        self.request("/logout")
        self.request("/tickets", status=401)
        self.assertIn(
            "Secure",
            app.Application("https://support.example.test").session_cookie("x")[1],
        )
        with self.assertRaises(ValueError):
            app.Application("http://support.example.test")

    def test_ownership(self):
        self.start()
        self.login("alice")
        form = dict(
            issue="O'Brien; test",
            impact="Demo",
            attempted="Ei",
            confirmed=True,
            owner="bob",
            role="admin",
        )
        self.request("/save", form)
        self.request("/save", dict(form, priority="P1"), 403)
        self.assertEqual(
            self.request("/ticket", dict(id=1))["fields"][0], form["issue"]
        )
        self.assertEqual(
            len(self.request("/tickets", dict(query="O'Brien;"))["items"]), 1
        )
        self.request("/ticket", dict(id="1"), 400)
        self.login("bob")
        self.assertFalse(self.request("/tickets", dict(owner="alice"))["items"])
        self.assertEqual(self.request("/tickets")["totals"]["active"], 0)
        self.request("/ticket", dict(id=1), 409)
        for path in (
            "/stats",
            "/library",
            "/candidate",
            "/preview",
            "/approve",
            "/withdraw",
            "/update",
        ):
            self.request(path, form, 403)
        self.login("support")
        self.request("/update", dict(form, id=1, revision=1, priority="P1"))
        self.assertEqual(self.request("/stats")["levels"]["P1"], 1)
        self.request("/approve", form, 403)
        self.request("/library", status=403)

    def test_feedback_and_admin_terms(self):
        self.start()
        self.login("alice")
        term = dict(article="KB-001", word="printterii", confirmed=True)
        self.request("/configure", term, 403)
        result = self.request("/chat", dict(history=["tulostin"]))
        vote = dict(receipt=result["receipts"]["KB-001"], helpful=False)
        self.request("/feedback", vote)
        self.request("/feedback", vote, 409)
        self.login("support")
        self.request("/configure", term, 403)
        self.assertEqual(self.request("/stats")["usage"], [1, 0, 0])
        self.assertEqual(self.request("/stats")["ratings"], [["KB-001", 0, 1]])

    def test_staff_workspace(self):
        self.start()
        self.login("alice")
        form = dict(issue="VPN", impact="Test", attempted="Restart", confirmed=True)
        for key in ("assigned", "device", "note"):
            self.request("/save", dict(form, **{key: "support"}), 403)
        self.request("/save", form)
        for path in ("/desk", "/case", "/asset"):
            self.request(path, dict(id=1, role="admin"), 403)
        self.login("support")
        device = dict(
            tag="LT-01",
            model="Laptop",
            location="Office",
            status="Käytössä",
            confirmed=True,
        )
        self.request("/asset", dict(device, confirmed=False), 400)
        self.request("/asset", device)
        self.request("/asset", device, 409)
        self.request("/asset", dict(device, revision=1, status="Huollossa"))
        self.request("/asset", dict(device, revision=1), 409)
        view = self.request("/desk")
        self.assertEqual(view["devices"][0]["status"], "Huollossa")
        self.assertNotIn("alice", view["staff"])
        edit = dict(
            form,
            id=1,
            revision=1,
            assigned="support",
            device="LT-01",
            note="INTERNAL",
            state="Työn alla",
        )
        self.request("/update", dict(edit, assigned="alice"), 400)
        self.request("/update", dict(edit, device="UNKNOWN"), 400)
        self.request("/update", edit)
        self.request("/update", edit, 409)
        case = self.request("/case", dict(id=1))
        self.assertEqual((case["assigned"], case["device"]), ("support", "LT-01"))
        self.assertEqual(len(case["events"]), 2)
        self.assertEqual(case["events"][0]["note"], "INTERNAL")
        self.login("alice")
        for path in ("/ticket", "/tickets"):
            self.assertNotIn("INTERNAL", str(self.request(path, dict(id=1))))

    def test_reset(self):
        self.start()
        self.assertTrue(self.login("admin")["reset"])
        self.request("/stats", status=403)
        self.request("/password", dict(password=self.password), 400)
        self.password = secrets.token_urlsafe(28)
        self.request("/password", dict(password=self.password))
        self.request("/stats", status=401)
        self.login("admin")
        self.request("/library")
        with closing(vault.connect()) as db, db:
            db.execute("UPDATE accounts SET enabled=0 WHERE username='admin'")
        self.request("/library", status=401)

    def test_audit_minimization(self):
        self.start()
        self.login("alice")
        self.request("/tickets", dict(query="Secret example"))
        with closing(vault.connect()) as db:
            events = db.execute(
                "SELECT username,action FROM events ORDER BY id"
            ).fetchall()
        self.assertEqual(events, [("alice", "login"), ("alice", "request /tickets")])

    def test_two_factor_http(self):
        self.start()
        self.login("alice")
        self.request("/audit", status=403)
        seed = self.request("/mfa/start", dict(password=self.password))["seed"]
        with patch("identity.time.time", return_value=1800000000):
            self.request("/mfa/confirm", dict(otp=pyotp.TOTP(seed).at(1800000000)))
        self.request("/tickets", status=401)
        self.request("/login", dict(username="alice", password=self.password), 401)
        with patch("identity.time.time", return_value=1800000030):
            self.request(
                "/login",
                dict(
                    username="alice",
                    password=self.password,
                    otp=pyotp.TOTP(seed).at(1800000030),
                ),
            )
        self.request("/tickets")
        with closing(vault.connect()) as db:
            events = str(db.execute("SELECT action FROM events").fetchall())
        self.assertNotIn(seed, events)
        self.assertIn("Denied /audit", events)

    def test_admin_events(self):
        self.start()
        self.login("admin")
        self.password = secrets.token_urlsafe(27)
        self.request("/password", dict(password=self.password))
        self.login("admin")
        self.assertIn("completed /password", str(self.request("/audit")))

    def test_report_and_pack_roles(self):
        self.start()
        self.login("alice")
        self.request(
            "/save",
            dict(issue="Printer", impact="Test", attempted="None", confirmed=True),
        )
        self.assertEqual(len(self.request("/report")["items"]), 1)
        self.login("bob")
        self.assertFalse(self.request("/report", dict(owner="alice"))["items"])
        for role in ("alice", "support"):
            self.login(role)
            for path in (
                "/diagnostics",
                "/pack-review",
                "/pack-export",
                "/pack-accept",
            ):
                self.request(path, dict(role="admin", confirmed=True), 403)
        self.assertEqual(len(self.request("/report")["items"]), 1)
        self.assertFalse(self.request("/report", dict(priority="P1"))["items"])

    def test_incident_roles_and_revision(self):
        self.start()
        self.login("alice")
        form = dict(
            service="VPN", phase="Tutkitaan", hours=1, revision=0, confirmed=True
        )
        self.request("/incident", form, 403)
        self.assertEqual(self.request("/incidents")["items"], [])
        self.login("support")
        for bad in [
            dict(service="Other"),
            dict(hours=True),
            dict(confirmed=False),
            dict(note="Private"),
            dict(phase="Unknown"),
        ]:
            self.request("/incident", form | bad, 400)
        self.request("/incident", form)
        self.request("/incident", form, 409)
        self.login("alice")
        visible = self.request("/incidents")["items"]
        self.assertEqual(visible[0][:2], ["VPN", "Tutkitaan"])
        self.assertNotIn("support", str(visible))
        self.login("support")
        self.request("/incident", dict(form, phase="", revision=1))
        self.assertFalse(self.request("/incidents")["items"])
        self.request("/incident", form)
        self.request("/incident", dict(form, phase="", revision=1), 409)

    def test_notice_does_not_extend_session(self):
        self.start()
        self.login("alice")
        before = self.app.sessions.sessions.copy()
        self.request("/incidents")
        self.assertEqual(before, self.app.sessions.sessions)

    def test_expiry(self):
        self.start()
        self.login("alice")
        with self.app.sessions.lock:
            for k, (name, v, last, start, csrf) in self.app.sessions.sessions.items():
                self.app.sessions.sessions[k] = (name, v, last - 901, start, csrf)
        self.request("/tickets", status=401)

    def test_attempt_limit(self):
        self.start()
        for _ in range(5):
            self.request("/login", dict(username="absent", password="invalid"), 401)
        self.request("/login", dict(username="absent", password="invalid"), 429)
