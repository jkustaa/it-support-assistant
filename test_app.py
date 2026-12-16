import sqlite3
import unittest
from unittest.mock import patch

import app
import support


class WebTests(unittest.TestCase):
    def test_clusters(self):
        import agents

        for owner, issue in [
            ("a", "VPN"),
            ("a", "VPN"),
            ("b", "Etäyhteys"),
            ("c", "Teams VPN"),
            ("d", "Teams"),
        ]:
            self.db.execute(
                "INSERT INTO tickets (owner,issue,impact,attempted) VALUES (?,?,'','')",
                (owner, issue),
            )
        self.assertEqual(agents.clusters(self.db), [])
        self.db.execute(
            "INSERT INTO tickets (owner,issue,impact,attempted) VALUES ('c','vpn','','')"
        )
        self.assertEqual(
            agents.clusters(self.db),
            [dict(service="VPN", users=3, count=4, ids=[6, 3, 2, 1])],
        )
        self.db.execute(
            "UPDATE tickets SET created_at=datetime('now','-31 minutes') WHERE id=6"
        )
        self.assertFalse(agents.clusters(self.db))
        self.db.execute(
            "UPDATE tickets SET created_at=CURRENT_TIMESTAMP,state='Ratkaistu' WHERE id=6"
        )
        self.assertFalse(agents.clusters(self.db))

    def test_metrics_privacy(self):
        with patch("app.COUNTS", app.Counter()):
            for q in ["Tulostin ei toimi", "Kahvinkeitin"]:
                app.chat(self.db, [q], keyword_only=True)
            data = app.diagnostics()["counts"]
            self.assertEqual(data["queries"], 2)
            self.assertEqual(data["keyword"], 1)
            self.assertEqual(data["miss"], 1)
            self.assertNotIn("embed", data)
            self.assertNotIn("Kahvi", str(data))

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        support.initialize(self.db)
        app.INDEX.clear()

    @patch("app.ollama")
    def test_reviewed_language_and_no_writes(self, model):
        before = self.db.total_changes
        for query, key in [
            ("Muut ei kuule mua", "KB-003"),
            ("Tulostn ei toimi", "KB-001"),
            ("Kamerra pimeenä", "KB-007"),
            ("En pääse kirjautumaan", "KB-011"),
        ]:
            result = app.process(self.db, "/chat", dict(history=[query]))
            self.assertEqual(result["sources"][0][0], key)
            self.assertTrue(app.chat(self.db, [query, "Ei auttanu"])["handoff"])
        app.process(
            self.db, "/assist", dict(issue="kamera", history=["Kokeilin testipuhelua"])
        )
        model.assert_not_called()
        self.assertEqual(self.db.total_changes, before)

    @patch("app.ollama")
    def test_reject_extra_model_output(self, model):
        model.side_effect = [
            {"embeddings": [[1, 0]] + [[0, 1]] * 17},
            {"embeddings": [[0, 1]] * (len(support.ARTICLES) - 18) + [[1, 0]]},
            {"message": {"content": '{"relevant":true,"answer":"unapproved"}'}},
        ]
        result = app.chat(self.db, ["Asiakirjan siirto keskeytyy"])
        self.assertFalse(result["sources"])
        self.assertNotIn("unapproved", str(result))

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
            {"embeddings": [[1, 0], [0, 1]] + [[-1, 0]] * 16},
            {"embeddings": [[-1, 0]] * (len(support.ARTICLES) - 18) + [[0, 1]]},
            {"message": {"content": '{"relevant":true}'}},
        ]
        with patch("app.COUNTS", app.Counter()):
            result = app.chat(self.db, ["Esitys pimeni"])
            counts = app.diagnostics()["counts"]
            self.assertEqual(
                (counts["embed"], counts["chat"], counts["semantic"]), (2, 1, 1)
            )
        self.assertEqual(result["sources"][0][0], "KB-002")
        self.assertIn("Ulkoisen", model.call_args.kwargs["messages"][0]["content"])

    @patch("app.ollama")
    def test_ambiguous(self, model):
        model.side_effect = lambda route, **kw: {
            "embeddings": [[1, 0]] * len(kw["input"])
        }
        self.assertFalse(app.chat(self.db, ["Kahvi"])["sources"])
        self.assertEqual(model.call_count, 2)

    @patch("app.ollama")
    def test_generation_failure(self, model):
        model.side_effect = [
            {"embeddings": [[1, 0]] + [[0, 1]] * 17},
            {"embeddings": [[0, 1]] * (len(support.ARTICLES) - 18) + [[1, 0]]},
            TimeoutError(),
        ]
        result = app.chat(self.db, ["Asiakirjan siirto keskeytyy"])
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
