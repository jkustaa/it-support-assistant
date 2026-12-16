"""Contract tests with real orchestration, synthetic articles and stubbed model calls."""

import importlib.util
import sqlite3
import unittest
from unittest.mock import patch
import app
import support
import routing


@patch.dict("os.environ", {"SUPPORT_STRANDS": "1"})
class GraphTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        support.initialize(self.db)
        self.enterContext(patch.object(app, "INDEX", {}))

    @patch("app.ollama")
    def test_skip(self, model):
        with patch("routing.coordinate") as coordinate:
            for question in ("Tulostin ei toimi", "Kahvinkeitin"):
                result = app.chat(self.db, [question], keyword_only=True)
                self.assertEqual(result["steps"], ["privacy", "search"])
            coordinate.assert_not_called()
            model.assert_not_called()

    def test_missing_dependency(self):
        with patch.dict("sys.modules", {"strands.multiagent": None}):
            result = app.chat(self.db, ["Kahvinkeitin"], keyword_only=False)
            self.assertEqual(result["method"], "error")
            self.assertFalse(result["sources"])

    @unittest.skipUnless(importlib.util.find_spec("strands"), "optional graph")
    def test_strands_parity(self):
        for response, expected in [
            ('{"relevant":true}', "semantic"),
            ('{"relevant":false}', "rejected"),
            ('{"relevant":true,"text":"extra"}', "rejected"),
            ("invalid", "error"),
        ]:
            for mode in ("0", "1"):
                with (
                    patch.dict("os.environ", {"SUPPORT_STRANDS": mode}),
                    patch("app.ollama") as model,
                ):
                    app.INDEX.clear()
                    model.side_effect = [
                        {"embeddings": [[1, 0]] + [[0, 1]] * 17},
                        {
                            "embeddings": [[0, 1]] * (len(support.ARTICLES) - 18)
                            + [[1, 0]]
                        },
                        {"message": {"content": response}},
                    ]
                    result = app.chat(self.db, ["Esitys pimeni"], keyword_only=False)
                    self.assertEqual(result["method"], expected)
                    self.assertEqual("strands" in result["steps"], mode == "1")
                    self.assertEqual(result["steps"][-2:], ["embed", "review"])
                    self.assertEqual(bool(result["sources"]), expected == "semantic")
                    self.assertNotIn("extra", str(result))
                    self.assertEqual(model.call_count, 3)

    @unittest.skipUnless(importlib.util.find_spec("strands"), "optional graph")
    def test_stop(self):
        with patch("app.ollama") as model:
            model.side_effect = lambda route, **kw: {
                "embeddings": [[1, 0]] * len(kw["input"])
            }
            result = app.chat(self.db, ["Esitys pimeni"], keyword_only=False)
            self.assertEqual(result["method"], "weak")
            self.assertNotIn("review", result["steps"])
            self.assertEqual(model.call_count, 2)
            model.side_effect = TimeoutError()
            result = app.chat(self.db, ["Esitys pimeni"], keyword_only=False)
            self.assertEqual(result["method"], "error")
            self.assertFalse(result["sources"])
            self.assertFalse(app.LOCK.locked())

    def test_direct_mode(self):
        self.assertIsNone(routing.coordinate(lambda: None, self.fail, strands=False))
