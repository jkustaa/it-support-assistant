import sqlite3
import unittest
from datetime import datetime
from unittest.mock import patch

import app
import support
from workflow import sla


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        support.initialize(self.db)
        self.data = dict(
            issue="Verkko",
            impact="Yksi",
            attempted="Uudelleenkäynnistys",
            confirmed=True,
            priority="P2",
            state="Työn alla",
        )
        app.process(self.db, "/save", self.data)

    def update(self, revision, **changes):
        return app.process(
            self.db, "/update", dict(self.data, id=1, revision=revision, **changes)
        )

    def test_global_summary(self):
        self.db.execute("UPDATE tickets SET created_at='2001-01-01 00:00:00'")
        app.process(
            self.db, "/save", dict(self.data, state="Ratkaistu", resolution="OK")
        )
        result = app.process(self.db, "/tickets", dict(state="Ratkaistu"))
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(
            result["totals"], dict(active=1, overdue=1, resolved=1, ontime=1)
        )

    def test_calendar_boundary(self):
        start = "2026-01-01 20:00:00"
        now = datetime(2026, 1, 2)
        self.assertIn("Määräaika", sla(start, "P1", None, now))
        self.assertIn("Ylittynyt", sla(start, "P1", None, now.replace(second=1)))
        self.assertIn("Ajallaan", sla(start, "P1", "2026-01-02 00:00:00", now))
        self.assertIn("Myöhässä", sla(start, "P1", "2026-01-02 00:00:01", now))

    def test_reprioritize_waiting(self):
        self.db.execute("UPDATE tickets SET created_at='2025-01-01 01:00:00'")
        self.update(1, state="Odottaa", priority="P4")
        item = app.process(self.db, "/tickets", {"priority": "P4"})["items"][0]
        self.assertIn("06.01.2025 01:00", item[-1])
        self.assertEqual(item[4], "Odottaa")

    def test_resolve_and_reopen(self):
        self.update(1, state="Ratkaistu", resolution="Näytön kaapeli vaihdettu")
        filters = dict(state="Ratkaistu", query="NÄYTÖN")
        item = app.process(self.db, "/tickets", filters)["items"][0]
        self.assertTrue(item[5])
        self.assertEqual(item[6], "Näytön kaapeli vaihdettu")
        self.assertFalse(
            app.process(self.db, "/tickets", dict(filters, priority="P1"))["items"]
        )
        self.update(2, state="Työn alla")
        self.assertFalse(app.process(self.db, "/tickets", filters)["items"])
        self.assertIsNone(app.process(self.db, "/tickets", {})["items"][0][5])

    def test_validation(self):
        for changes in [
            dict(state="Ratkaistu", resolution=" "),
            dict(state="x"),
            dict(priority="P0"),
            dict(resolution="X"),
            dict(state="Ratkaistu", resolution="x" * 2001),
        ]:
            with self.assertRaises(ValueError):
                self.update(1, **changes)
        self.assertEqual(app.process(self.db, "/ticket", dict(id=1))["revision"], 1)

    def test_edited_solution_freezes_time(self):
        self.update(1, state="Ratkaistu", resolution="OK")
        self.db.execute("UPDATE tickets SET resolved_at='2026-01-01 01:00:00'")
        self.update(2, state="Ratkaistu", resolution="Korjattu")
        self.assertEqual(
            app.process(self.db, "/tickets", {})["items"][0][5], "2026-01-01 01:00:00"
        )

    @patch("app.ollama")
    def test_repeat_handoff(self, model):
        answer = app.chat(self.db, ["Tulostin", "tulostin!"])
        self.assertTrue(answer["handoff"])
        self.assertFalse(answer["sources"])
        model.assert_not_called()
