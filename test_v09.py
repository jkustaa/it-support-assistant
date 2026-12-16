"""Language rules and service notices using in-memory fixtures."""

import hashlib
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
from contextlib import closing
import app
import incidents
import privacy
import support


class FinnishTests(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))
        support.initialize(self.db)

    def test_fixed_sample(self):
        data = (
            Path(__file__)
            .with_name("arviointi.tsv")
            .read_bytes()
            .replace(b"\r\n", b"\n")
        )
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "f2417f04966dc28d1c277537740f6af71adbf46aff7280c07d2f1de120cf197c",
        )
        self.assertEqual(len(set(data.splitlines())), 106)

    def test_keyword_regression(self):
        rows = Path(__file__).with_name("arviointi.tsv").read_text().splitlines()
        correct = 0
        for line in rows:
            expected, query = line.split("\t")
            hits = app.chat(self.db, [query], keyword_only=True)["sources"]
            if hits:
                self.assertEqual(hits[0][0], expected, query)
            correct += int(bool(hits) or expected == "-")
        self.assertGreaterEqual(correct, 105)

    @patch("app.ollama")
    def test_clarify_once(self, model):
        first = app.chat(self.db, ["Ääni puuttuu"])
        self.assertEqual(first["choices"], ["Mikrofoni", "Kuulokkeet"])
        self.assertNotIn(
            "choices",
            app.chat(self.db, ["Ääni puuttuu", "Kuva puuttuu"], keyword_only=True),
        )
        self.assertEqual(
            app.chat(self.db, ["Ääni puuttuu", "Kuulokkeet"])["sources"][0][0], "KB-008"
        )
        model.assert_not_called()

    def test_known_product_and_redaction(self):
        self.assertEqual(
            privacy.protect("Windows Update Testi Henkilö"), "Windows Update [peitetty]"
        )
        self.assertEqual(privacy.protect("token: Windows Update"), "[peitetty]")

    def test_new_topics(self):
        for i, term in enumerate(
            [
                "Teams",
                "Microsoft 365",
                "Windows Update",
                "Entra",
                "Intune",
                "SharePoint",
            ],
            19,
        ):
            self.assertEqual(
                app.chat(self.db, [term], keyword_only=True)["sources"][0][0],
                f"KB-{i:03}",
            )

    def test_typos(self):
        for word, key in [
            ("tulostni", "KB-001"),
            ("SharePiont", "KB-024"),
            ("Outlookista", "KB-006"),
        ]:
            self.assertEqual(support.search(self.db, word)[0][0], key)
        self.assertFalse(support.search(self.db, "mfa2 xyz"))

    def test_expiry(self):
        form = dict(
            confirmed=True, service="Teams", phase="Seurannassa", hours=4, revision=0
        )
        incidents.change(self.db, form)
        self.db.execute("UPDATE incidents SET until_at=datetime('now','-1 second')")
        self.assertFalse(incidents.current(self.db)["items"])
        self.assertEqual(incidents.change(self.db, form)["items"][0][3], 2)
