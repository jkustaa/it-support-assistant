import json
import sqlite3
import threading
import tempfile
from pathlib import Path
from http.client import HTTPConnection
import unittest
from unittest.mock import patch

import app
import support


class WebTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        support.initialize(self.db)
        app.INDEX.clear()

    def test_confirmation(self):
        data = dict(issue="Testi", impact="Yksi", attempted="Ei vielä")
        for value in (False, None, "true", 1):
            with self.assertRaises(ValueError):
                app.process(self.db, "/save", dict(data, confirmed=value))
        self.assertEqual(
            app.process(self.db, "/save", dict(data, confirmed=True)), {"id": 1}
        )
        self.assertEqual(
            self.db.execute("SELECT issue,impact,attempted FROM tickets").fetchall(),
            [tuple(data.values())],
        )

    def test_validation(self):
        for history in ([], [" "], ["x" * 601], [1], ["x"] * 9):
            with self.assertRaises(ValueError):
                app.process(self.db, "/chat", dict(history=history))
        with self.assertRaises(ValueError):
            app.process(
                self.db,
                "/save",
                dict(confirmed=True, issue=" ", impact="a", attempted="b"),
            )

    @patch("app.ollama", side_effect=OSError)
    def test_offline_followup(self, model):
        result = app.chat(self.db, ["Mikrofoni", "Ei auttanut"])
        self.assertTrue(result["handoff"])
        self.assertFalse(result["sources"])
        model.assert_not_called()

    @patch("app.ollama")
    def test_vectors(self, model):
        model.side_effect = [
            {"embeddings": [[1, 0], [0, 1]] + [[-1, 0]] * 16 + [[0, 1]]},
            {"message": {"content": '{"relevant":true}'}},
        ]
        result = app.chat(self.db, ["Kuva katosi"])
        self.assertEqual(result["sources"][0][0], "KB-002")
        self.assertIn("Ulkoisen", model.call_args.kwargs["messages"][0]["content"])

    @patch("app.ollama")
    def test_ambiguous(self, model):
        model.return_value = {"embeddings": [[1, 0]] * 19}
        self.assertFalse(app.chat(self.db, ["Kahvi"])["sources"])
        model.assert_called_once()

    @patch("app.ollama")
    def test_generation_failure(self, model):
        model.side_effect = [
            {"embeddings": [[1, 0]] + [[0, 1]] * 17 + [[1, 0]]},
            TimeoutError(),
        ]
        result = app.chat(self.db, ["Paperille ei tule mitään"])
        self.assertIn("Ollama", result["answer"])
        self.assertFalse(result["sources"])

    @patch("app.ollama")
    def test_keyword_coverage(self, model):
        cases = [
            "printteri",
            "monitori",
            "mikki",
            "WLAN",
            "VPN",
            "Outlook",
            "webkamera",
            "kuulokkeet",
            "hidas",
            "levytila",
            "salasana",
            "MFA",
            "phishing",
            "verkkolevy",
            "OneDrive",
            "selain",
            "hiiri",
            "näppäimistö",
        ]
        for n, term in enumerate(cases, 1):
            with self.subTest(term=term):
                result = app.chat(self.db, [term + " ei toimi"])
                self.assertEqual(result["sources"][0][0], f"KB-{n:03}")
        model.assert_not_called()

    def test_migration(self):
        self.db.execute("DROP TABLE tickets")
        self.db.execute(
            "CREATE TABLE tickets(id INTEGER PRIMARY KEY, created_at, issue, impact, attempted)"
        )
        self.db.execute("INSERT INTO tickets VALUES(7,'date','a','b','c')")
        support.initialize(self.db)
        support.initialize(self.db)
        self.assertEqual(
            app.process(self.db, "/ticket", {"id": 7}),
            dict(fields=("a", "b", "c", "P3", "Uusi", ""), revision=1),
        )

    def test_update_conflict(self):
        data = dict(issue="Testi", impact="Yksi", attempted="Ei", confirmed=True)
        app.process(self.db, "/save", data)
        data.update(id=1, revision=1, issue="<test>")
        with self.assertRaises(ValueError):
            app.process(self.db, "/update", dict(data, confirmed=False))
        app.process(self.db, "/update", data)
        with self.assertRaises(app.Conflict):
            app.process(self.db, "/update", dict(data, issue="Lost"))
        self.assertEqual(
            app.process(self.db, "/ticket", {"id": 1}),
            dict(fields=("<test>", "Yksi", "Ei", "P3", "Uusi", ""), revision=2),
        )

    def test_pagination(self):
        for i in range(21):
            app.process(
                self.db,
                "/save",
                dict(issue=str(i), impact="a", attempted="b", confirmed=True),
            )
        first = app.process(self.db, "/tickets", {})
        self.assertTrue(first["more"])
        last = app.process(self.db, "/tickets", dict(before=first["items"][-1][0]))
        self.assertEqual([row[0] for row in last["items"]], [1])
        self.assertFalse(last["more"])


class HttpTests(unittest.TestCase):
    def test_boundary(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(support, "DATABASE", Path(folder) / "test.db"),
            app.Server(("127.0.0.1", 0), app.Handler) as server,
        ):
            server.access_key = b"test"
            db = sqlite3.connect(support.DATABASE)
            support.initialize(db)
            db.close()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                headers = {
                    "Host": app.HOST,
                    "Origin": "http://" + app.HOST,
                    "Content-Type": "application/json",
                    "Authorization": "Bearer test",
                }
                for override, status in [
                    ({"Host": "other"}, 403),
                    ({"Origin": "null"}, 403),
                    ({"Content-Type": "text/plain"}, 403),
                    ({"Authorization": "Bearer wrong"}, 401),
                    ({"Authorization": ""}, 401),
                    ({}, 200),
                ]:
                    client = HTTPConnection(*server.server_address, timeout=3)
                    client.request("POST", "/tickets", "{}", headers | override)
                    response = client.getresponse()
                    self.assertEqual(response.status, status)
                    self.assertEqual(response.getheader("Cache-Control"), "no-store")
                    if status == 200:
                        self.assertEqual(json.load(response)["items"], [])
                    client.close()
            finally:
                server.shutdown()
                thread.join()
