"""Private, synthetic stores only."""

import os
import importlib.util
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
from unittest.mock import patch
import unittest
import support
import guidepacks as packs
import vault
import identity
from workflow import Conflict


class PackTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(vault, "KEY", self.home / "db.key"))
        self.enterContext(
            patch.dict(
                os.environ, {"SUPPORT_EXPORT_GUIDES": "", "SUPPORT_TRUSTED_SIGNERS": ""}
            )
        )
        self.db = self.store()
        self.rows = packs.read_local(Path("esimerkkiohjeet.md"))

    def store(self):
        db = self.enterContext(closing(sqlite3.connect(":memory:")))
        support.initialize(db)
        return db

    def test_closed_default(self):
        for path in packs.ROUTES:
            with self.assertRaises(identity.Denied):
                packs.process(self.db, path, {}, "session")

    def test_validation(self):
        for change in (
            dict(title=""),
            dict(solution="token: test"),
            dict(keywords="k"),
            dict(solution="<b>"),
            dict(expires="2020-01-01"),
            dict(solution="x" * 601),
            dict(owner="demo"),
        ):
            with self.assertRaises(ValueError):
                packs.validate([self.rows[0] | change])
        with self.assertRaises(ValueError):
            packs.validate(self.rows * 11)

    def test_atomic_local(self):
        packs.commit(self.db, self.rows[:1], "Manual")
        with self.assertRaises(Conflict):
            packs.commit(self.db, list(reversed(self.rows)), "Manual")
        self.assertFalse(support.search(self.db, "kulkukortti"))
        self.assertTrue(support.search(self.db, "kuvanjako"))

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "sharing extra")
    def test_signed_transfer(self):
        public = packs.create_signer()
        os.environ.update(SUPPORT_EXPORT_GUIDES="1", SUPPORT_TRUSTED_SIGNERS=public)
        packs.commit(self.db, self.rows, "Secret provenance")
        ids = [r[0] for r in self.db.execute("SELECT id FROM cards ORDER BY rowid")]
        package = packs.process(
            self.db, "/pack-export", dict(ids=ids, confirmed=True), "a"
        )
        self.assertNotIn("Secret provenance", str(package))
        self.assertNotIn(ids[0], str(package))
        db = self.store()
        review = packs.process(db, "/pack-review", dict(package=package), "b")
        self.assertFalse(support.search(db, "kuvanjako"))
        approval = dict(
            package=package,
            receipt=review["receipt"],
            stamp=review["stamp"],
            selection=[0],
            confirmed=True,
        )
        with self.assertRaises(Conflict):
            packs.process(db, "/pack-accept", approval, "other")
        with (
            patch("guidepacks.time.time", return_value=review["stamp"] + 600),
            self.assertRaises(Conflict),
        ):
            packs.process(db, "/pack-accept", approval, "b")
        with self.assertRaises(ValueError):
            packs.process(db, "/pack-accept", approval | {"confirmed": False}, "b")
        with (
            patch.dict(os.environ, {"SUPPORT_TRUSTED_SIGNERS": "a" * 64}),
            self.assertRaises(ValueError),
        ):
            packs.process(db, "/pack-accept", approval, "b")
        packs.process(db, "/pack-accept", approval, "b")
        self.assertTrue(support.search(db, "kuvanjako"))
        self.assertFalse(support.search(db, "kulkukortti"))
        with self.assertRaises(Conflict):
            packs.process(db, "/pack-accept", approval, "b")
        package["payload"]["articles"][0]["solution"] = "Modified"
        with self.assertRaises(ValueError):
            packs.process(db, "/pack-review", dict(package=package), "b")
