"""Release safeguards. No real accounts, secrets or network required."""

import importlib.util
import os
import unittest
from unittest.mock import patch
from collections import Counter
import app
import retrieval
import support


class RetrievalTests(unittest.TestCase):
    def test_overlap_breaks_tie_but_cannot_rescue_weak_signal(self):
        rows = support.ARTICLES[:2]
        scores = retrieval.ranked(
            rows, {row: [0.6, 0.8] for row in rows}, [1, 0], {"monitori"}
        )
        self.assertEqual(scores[0][1][0], "KB-002")
        self.assertGreaterEqual(scores[0][0] - scores[1][0], 0.1)
        self.assertEqual(
            retrieval.ranked(rows, {row: [0, 1] for row in rows}, [1, 0], {"monitori"})[
                0
            ][0],
            0,
        )

    @patch("app.ollama")
    def test_warmup_and_invalidation(self, model):
        with (
            patch.object(app, "COUNTS", Counter()),
            patch.object(app, "INDEX", {}),
            patch.dict(
                os.environ, {"SUPPORT_PRECOMPUTE": "1", "SUPPORT_KEYWORD_ONLY": "1"}
            ),
        ):
            app.precompute()
            model.assert_not_called()
            os.environ["SUPPORT_KEYWORD_ONLY"] = "0"
            model.side_effect = lambda route, **kw: {
                "embeddings": [[1, 0]] * len(kw["input"])
            }
            app.precompute()
            self.assertEqual(len(app.INDEX), 24)
            self.assertEqual(model.call_count, 2)
            app.rank(support.ARTICLES[1:], "private synthetic phrase")
            self.assertEqual(
                model.call_args.kwargs["input"], ["private synthetic phrase"]
            )
            self.assertNotIn(support.ARTICLES[0], app.INDEX)
            self.assertNotIn("private synthetic phrase", str(app.INDEX))

    def test_bad_vectors_not_cached(self):
        for vector in [[], [True], [float("nan")], [0, 0], [1, 1]]:
            cache = {}
            with self.assertRaises(ValueError):
                retrieval.index_rows(
                    support.ARTICLES[:1],
                    cache,
                    lambda *a, **k: dict(embeddings=[vector]),
                )
            self.assertFalse(cache)

    @unittest.skipUnless(
        importlib.util.find_spec("nacl") and importlib.util.find_spec("cryptography"),
        "cross-library check in Linux suite",
    )
    def test_ed25519_compatibility(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from nacl.signing import SigningKey

        old = Ed25519PrivateKey.generate()
        new = SigningKey(old.private_bytes_raw())
        self.assertEqual(bytes(new.verify_key), old.public_key().public_bytes_raw())
        data = b"synthetic interop check"
        old.public_key().verify(new.sign(data).signature, data)
        self.assertEqual(new.verify_key.verify(data, old.sign(data)), data)
