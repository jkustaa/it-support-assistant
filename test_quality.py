"""Regression cases for expiration, opt-in feedback and safe retention."""

from contextlib import closing
import sqlite3
import unittest
from unittest.mock import patch
import quality
import app
import support
from workflow import Conflict


class QualityTests(unittest.TestCase):
    def test_review_suggestions_do_not_edit_guides(self):
        self.db.executemany(
            "INSERT INTO ratings VALUES(date('now'),?,?,?)",
            [("KB-001", 2, 3), ("KB-002", 3, 3), ("KB-003", 0, 2)],
        )
        before = self.db.total_changes
        self.assertEqual(app.process(self.db, "/stats", {})["review"], ["KB-001"])
        self.assertEqual(self.db.total_changes, before)

    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))
        self.db.execute("PRAGMA foreign_keys=ON")
        support.initialize(self.db)
        self.ticket = dict(
            confirmed=True, issue="Demo", impact="Test", attempted="None"
        )

    @patch.dict("os.environ", {"SUPPORT_KEYWORD_ONLY": "1"})
    @patch("app.ollama")
    def test_keyword_only(self, model):
        self.assertFalse(app.chat(self.db, ["Hissi ei liiku"])["sources"])
        self.assertTrue(app.chat(self.db, ["printteri"])["sources"])
        model.assert_not_called()

    def test_usage_categories(self):
        for result in [
            dict(sources=[]),
            dict(sources=[], handoff=True),
            dict(sources=[("KB-003", "test", "test")]),
        ]:
            quality.count_reply(self.db, result)
        self.assertEqual(quality.usage(self.db), (1, 1, 1))
        self.db.execute("UPDATE usage_counts SET day=date('now','-90 days')")
        self.assertEqual(quality.usage(self.db), (0, 0, 0))

    def test_receipt_scope(self):
        ballots = quality.Ballots()
        token = ballots.issue("first", [("KB-003", "title", "body")])["KB-003"]
        vote = dict(receipt=token, helpful=True)
        with self.assertRaises(Conflict):
            ballots.vote(self.db, "second", vote)
        with self.assertRaises(ValueError):
            ballots.vote(self.db, "first", dict(vote, comment="not allowed"))
        ballots.vote(self.db, "first", vote)
        with self.assertRaises(Conflict):
            ballots.vote(self.db, "first", vote)
        self.assertEqual(quality.summary(self.db), [("KB-003", 1, 0)])
        self.assertNotIn(
            "first", str(self.db.execute("SELECT * FROM ratings").fetchall())
        )
        self.db.execute("UPDATE ratings SET day=date('now','-90 days')")
        quality.after_backup(self.db, None)
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM ratings").fetchone()[0], 0
        )

    def test_expired_receipt(self):
        ballots = quality.Ballots()
        with patch("quality.monotonic", return_value=0):
            token = ballots.issue("session", [("KB-001", "", "")])["KB-001"]
        with patch("quality.monotonic", return_value=901), self.assertRaises(Conflict):
            ballots.vote(self.db, "session", dict(receipt=token, helpful=False))

    def test_expiry_and_vocabulary(self):
        app.process(
            self.db, "/save", dict(self.ticket, state="Ratkaistu", resolution="Done")
        )
        key = app.process(
            self.db,
            "/approve",
            dict(
                id=1,
                revision=1,
                title="Demo",
                keywords="jonotesti",
                solution="Tarkista",
                confirmed=True,
            ),
        )["id"]
        change = dict(article=key, confirmed=True)
        quality.configure(self.db, dict(change, word="jonovika"))
        self.assertEqual(support.search(self.db, "jonovika")[0][0], key)
        quality.configure(self.db, dict(change, days=0))
        self.assertFalse(support.search(self.db, "jonovika jonotesti"))
        self.assertNotIn(key, str(app.library.rows(self.db)))
        quality.configure(self.db, dict(change, days=30))
        self.assertTrue(support.search(self.db, "jonovika"))
        app.process(self.db, "/withdraw", dict(card=key, confirmed=True))
        self.assertFalse(app.process(self.db, "/library", {})["vocabulary"])

    def test_alias_validation(self):
        for word in ("a", "two words", "test123", "test@invalid", "x'"):
            with self.assertRaises(ValueError):
                quality.configure(
                    self.db, dict(article="KB-001", word=word, confirmed=True)
                )
        with self.assertRaises(Conflict):
            quality.configure(
                self.db, dict(article="KB-001", word="kamera", confirmed=True)
            )

    def test_retention_and_stale_ids(self):
        for _ in range(3):
            app.process(
                self.db,
                "/save",
                dict(self.ticket, state="Ratkaistu", resolution="Done"),
            )
        self.db.execute("UPDATE tickets SET resolved_at=datetime('now','-100 days')")
        self.db.execute("UPDATE tickets SET state='Uusi' WHERE id=1")
        self.db.execute(
            "UPDATE ticket_events SET created=datetime('now','-100 days') WHERE ticket!=2"
        )
        self.db.commit()
        self.assertEqual(quality.retention(self.db, 90), 1)
        self.assertEqual(quality.after_backup(self.db, None), 0)
        self.assertEqual(quality.after_backup(self.db, "90"), 1)
        self.assertEqual(
            self.db.execute("SELECT id FROM tickets ORDER BY id").fetchall(),
            [(1,), (2,)],
        )
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM ticket_events WHERE ticket=3"
            ).fetchone()[0],
            0,
        )
        self.assertEqual(app.process(self.db, "/save", self.ticket)["id"], 4)
        for days in (0, -1, True, 29, 3651):
            with self.assertRaises(ValueError):
                quality.retention(self.db, days, True)
