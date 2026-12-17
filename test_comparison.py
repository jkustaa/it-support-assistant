"""Public measurement integrity and first-result regression tests."""

import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import app
import compare
import support


class Comparison(unittest.TestCase):
    def test_artifacts(self):
        old = {
            line.split("\t")[-1].casefold()
            for name in ("arviointi.tsv", "checks/validation.tsv")
            for line in Path(name).read_text().splitlines()
        }
        cases = compare.cases()
        questions = {q.casefold() for _, q in cases}
        self.assertEqual(len(questions), 40)
        self.assertFalse(questions & old)
        for file, totals in [("baseline", [34, 20, 34]), ("results", [37, 20, 37])]:
            text = Path("docs", file + ".js").read_text()
            rows = json.loads(
                text.removeprefix("const " + file + " = ").strip().removesuffix(";")
            )
            self.assertEqual([[r["expected"], r["query"]] for r in rows], cases)
            self.assertEqual(
                [sum(r[k][0] == r["expected"] for r in rows) for k in compare.METHODS],
                totals,
            )
            self.assertFalse(any(r[k][0] == "!" for r in rows for k in compare.METHODS))

    @patch("app.ollama", side_effect=AssertionError)
    def test_conflicting_terms(self, model):
        with closing(sqlite3.connect(":memory:")) as db:
            support.initialize(db)
            for query, expected in [
                ("Teamsissa kamera pimeni", "KB-007"),
                ("Teams ja mikrofoni mykkänä", "KB-003"),
                ("SharePoint-kansioon pääsy puuttuu", "KB-024"),
                ("Outlook kalasteluviesti", "KB-013"),
            ]:
                self.assertEqual(
                    app.chat(db, [query], keyword_only=True)["sources"][0][0], expected
                )
        model.assert_not_called()

    def test_errors_never_count_as_handoffs(self):
        self.assertEqual(compare.outcome("-", "!"), "error")
        self.assertEqual(compare.outcome("KB-003", "-"), "unnecessary")
        self.assertEqual(compare.outcome("-", "KB-003"), "wrong")
