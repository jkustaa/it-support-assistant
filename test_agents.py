import os
import sqlite3
import unittest
from unittest.mock import patch
from email.message import Message

import privacy
import app
import importer
import support
from workflow import Conflict


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        support.initialize(self.db)
        self.ticket = dict(
            issue="Jono ei etene",
            impact="Koko yritys",
            attempted="Ei vielä",
            confirmed=True,
        )
        self.card = dict(
            title="Jonon tila",
            keywords="jonotesti",
            solution="Tarkista jonon tila.",
            confirmed=True,
        )
        importer.PREVIEWS.clear()
        self.addCleanup(importer.PREVIEWS.clear)

    def call(self, path, **data):
        return app.process(self.db, path, data)

    def test_mask(self):
        for text in [
            "demo@example.invalid",
            "Testi Henkilö",
            "salasana: esimerkki",
            "192.0.2.12",
            "+358 40 123 4567",
            "https://example.invalid/x",
            "010101A123X",
            "Bearer demo",
        ]:
            with self.subTest(text=text):
                self.assertEqual(privacy.protect(text), privacy.MASK)
        self.assertEqual(privacy.protect("salasana ei toimi"), "salasana ei toimi")

    @patch("app.ollama", side_effect=OSError)
    def test_mask_before_model(self, model):
        app.INDEX.clear()
        self.addCleanup(app.INDEX.clear)
        model.side_effect = [{"embeddings": [[0, 1]] * 18}, OSError()]
        self.call("/chat", history=["virhe demo@example.invalid"])
        self.assertNotIn("demo@example.invalid", str(model.call_args_list))
        self.assertEqual(model.call_args.kwargs["input"][-1], "virhe [peitetty]")

    def test_draft_no_write(self):
        draft = self.call("/assist", **self.ticket)
        self.assertEqual(draft["priority"], "P1")
        self.assertIn("Ei vielä", draft["summary"])
        self.assertEqual(self.call("/tickets")["items"], [])

    def test_history(self):
        data = self.call(
            "/assist", issue="VPN", history=["Vaikutus: tiimi", "Kokeilin uudelleen"]
        )
        self.assertEqual(data["fields"][1:3], ["tiimi", "uudelleen"])
        self.assertEqual(data["priority"], "P2")

    def test_stats(self):
        self.assertIsNone(self.call("/stats")["percent"])
        self.call("/save", **self.ticket, state="Ratkaistu", resolution="OK")
        result = self.call("/stats")
        self.assertEqual(result["percent"], 100)
        self.assertEqual(result["states"]["Ratkaistu"], 1)
        self.assertEqual(result["levels"]["P3"], 1)
        self.assertNotIn("Jono", str(result))

    def test_explicit_reuse(self):
        self.call(
            "/save",
            **self.ticket,
            state="Ratkaistu",
            resolution="Testi demo@example.invalid",
        )
        self.assertNotIn("@", str(self.call("/ticket", id=1)))
        self.assertNotIn("@", str(self.call("/candidate", id=1)))
        self.assertFalse(support.search(self.db, "jonotesti"))
        for bad in [
            dict(confirmed=False),
            dict(solution="x@example.invalid"),
            dict(title="[peitetty]"),
        ]:
            with self.assertRaises(ValueError):
                self.call("/approve", id=1, revision=1, **(self.card | bad))
        with self.assertRaises(Conflict):
            self.call("/approve", id=1, revision=2, **self.card)
        key = self.call("/approve", id=1, revision=1, **self.card)["id"]
        self.assertEqual(
            self.call("/chat", history=["jonotesti"])["sources"][0][0], key
        )
        self.call("/withdraw", card=key, confirmed=True)
        self.assertFalse(support.search(self.db, "jonotesti"))
        self.assertEqual(self.call("/ticket", id=1)["revision"], 1)

    @patch("app.ollama")
    def test_semantic_review_boundary(self, model):
        app.INDEX.clear()
        self.addCleanup(app.INDEX.clear)
        self.call(
            "/save", **self.ticket, state="Ratkaistu", resolution="private ticket data"
        )
        key = self.call("/approve", id=1, revision=1, **self.card)["id"]
        model.side_effect = [
            {"embeddings": [[0, 1]] * 18},
            {"embeddings": [[0, 1]] * (len(support.ARTICLES) - 18) + [[1, 0], [1, 0]]},
            {"message": {"content": '{"relevant":true}'}},
        ]
        result = self.call("/chat", history=["Paperi jumissa"])
        self.assertEqual(result["sources"][0][0], key)
        self.assertNotIn("private ticket data", str(model.call_args_list))
        self.assertIn("Tarkista jonon tila", str(model.call_args_list))

    def test_unresolved(self):
        self.call("/save", **self.ticket)
        with self.assertRaises(Conflict):
            self.call("/candidate", id=1)

    @patch.dict(os.environ, SUPPORT_WEB="0")
    @patch("importer.PublicConnection")
    def test_offline(self, conn):
        self.assertFalse(self.call("/library")["catalog"])
        with self.assertRaises(ValueError):
            self.call("/preview", code="101588")
        conn.assert_not_called()

    @patch.dict(os.environ, SUPPORT_WEB="1")
    @patch("importer.PublicConnection")
    def test_preview(self, conn):
        with self.assertRaises(ValueError):
            self.call("/preview", code="unknown")
        conn.assert_not_called()
        response = conn.return_value.getresponse.return_value
        response.status = 200
        response.headers = Message()
        response.headers["Content-Type"] = "text/html"
        response.read.return_value = b"<h1>Test</h1><p>" + b"x" * 100 + b"</p>"
        result = self.call("/preview", code="101588", issue="private")
        self.assertNotIn("private", str(conn.mock_calls))
        self.assertFalse(self.call("/library")["cards"])
        with self.assertRaises(ValueError):
            self.call("/approve", code="101588", digest="wrong", **self.card)
        self.call("/approve", code="101588", digest=result["digest"], **self.card)
        self.assertIn("support.apple.com", str(self.call("/library")["cards"]))
        with (
            patch("importer.time.monotonic", return_value=10**12),
            self.assertRaises(ValueError),
        ):
            self.call("/approve", code="101588", digest=result["digest"], **self.card)
        response.status = 302
        with self.assertRaises(ValueError):
            self.call("/preview", code="101588")
        response.status = 200
        response.read.return_value = b"x" * (importer.LIMIT + 1)
        with self.assertRaises(ValueError):
            self.call("/preview", code="101588")

    @patch(
        "importer.socket.getaddrinfo", return_value=[(0, 0, 0, "", ("127.0.0.1", 443))]
    )
    @patch("importer.socket.create_connection")
    def test_private_address(self, connect, resolve):
        with self.assertRaises(OSError):
            importer.PublicConnection(importer.HOST).connect()
        connect.assert_not_called()
