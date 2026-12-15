import sqlite3
import unittest
from unittest.mock import patch

from support import initialize, intake, search


class SupportTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        initialize(self.db)

    def test_repeat_setup_and_multiple_hits(self):
        initialize(self.db)
        hits = search(self.db, "NÄYTTÖ ja mikrofoni!")
        self.assertEqual([row[0] for row in hits], ["KB-002", "KB-003"])

    def test_unknown_issue(self):
        self.assertEqual(search(self.db, "Kalenteri ei avaudu"), [])

    @patch("builtins.print")
    def test_discard_by_default(self, output):
        with patch(
            "builtins.input", side_effect=["Tulostin jumissa", "Yksi", "Testisivu", ""]
        ):
            intake(self.db)
        self.assertIsNone(self.db.execute("SELECT id FROM tickets").fetchone())
        self.assertIn("KB-001", str(output.call_args_list))

    @patch("builtins.print")
    def test_save_only_after_confirmation(self, output):
        fields = ["Tulostin 'A'", "Yksi käyttäjä", "Tarkistin jonon"]
        with patch("builtins.input", side_effect=[" ", *fields, "Kyllä"]):
            intake(self.db)
        rows = self.db.execute(
            "SELECT issue, impact, attempted FROM tickets"
        ).fetchall()
        self.assertEqual(rows, [tuple(fields)])
