import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import alert_receiver as hook
import support
import vault
import workflow


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.multiple(vault, KEY=root / "key", DATABASE=root / "db"))
        self.enterContext(
            patch.dict(os.environ, SUPPORT_KMS_ARN="", SUPPORT_KMS_BLOB="")
        )
        vault.create_key()
        self.db = self.enterContext(closing(vault.connect(create=True)))
        support.initialize(self.db)
        self.now = datetime.now(timezone.utc)
        self.start = (self.now - timedelta(minutes=1)).isoformat()

    def send(self, status="firing", **change):
        alert = dict(
            labels=hook.LABELS,
            status=status,
            startsAt=self.start,
            endsAt=self.now.isoformat(),
            annotations={"summary": "UNTRUSTED"},
        )
        alert.update(change)
        return self.post(
            json.dumps(
                dict(
                    status=status,
                    alerts=[alert],
                    version="4",
                    receiver="support",
                    truncatedAlerts=0,
                )
            ).encode()
        )

    def post(self, body, **change):
        env = dict(
            PATH_INFO="/alerts",
            REQUEST_METHOD="POST",
            HTTP_AUTHORIZATION="Bearer test",
            CONTENT_LENGTH=str(len(body)),
            CONTENT_TYPE="application/json",
        )
        env.update(change)
        env["wsgi.input"] = BytesIO(body)
        codes = []
        result = hook.listener("test")(
            env, lambda status, headers: codes.append(int(status[:3]))
        )
        self.assertEqual(result, [b""])
        return codes[0]

    def test_denied(self):
        for params, code in [
            ({"HTTP_AUTHORIZATION": ""}, 401),
            ({"HTTP_ORIGIN": "null"}, 401),
            ({"REQUEST_METHOD": "GET"}, 404),
            ({"PATH_INFO": "/tickets"}, 404),
            ({"CONTENT_LENGTH": "16385"}, 400),
        ]:
            self.assertEqual(self.post(b"{}", **params), code)
        with self.assertRaises(ValueError):
            hook.unique([("status", "a"), ("status", "b")])
        self.assertEqual(self.send("close"), 400)
        for kwargs in [
            dict(labels=dict(hook.LABELS, job="other")),
            dict(startsAt=None),
            dict(startsAt=(self.now - timedelta(days=2)).isoformat()),
        ]:
            self.assertEqual(self.send(**kwargs), 400)
        self.assertEqual(self.send("resolved", endsAt="2000-01-01T00:00:00Z"), 400)
        self.assertFalse(self.db.execute("SELECT id FROM tickets").fetchall())

    def test_retry_and_human_confirmation(self):
        with patch.object(vault, "connect", side_effect=vault.sql.OperationalError()):
            self.assertEqual(self.send(), 503)
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(lambda _: self.send(), range(4))), [200] * 4)
        self.assertEqual(workflow.listing(self.db, {}, scope="alice")["items"], [])
        self.assertEqual(self.send("resolved"), 200)
        self.assertEqual(self.send("resolved"), 200)
        self.assertEqual(
            self.db.execute(
                "SELECT priority,state,revision,resolved_at FROM tickets"
            ).fetchall(),
            [("P1", "Uusi", 2, None)],
        )
        row = workflow.process(self.db, "/ticket", dict(id=1))
        self.assertNotIn("UNTRUSTED", str(row))
        self.assertIn(self.start, str(row))
        self.assertIn("Hälytys poistui", str(row))
        data = dict(
            id=1,
            revision=2,
            priority="P1",
            issue="API",
            impact="503",
            attempted="health",
            state="Ratkaistu",
            resolution="HTTP 200",
        )
        with self.assertRaises(ValueError):
            workflow.process(self.db, "/update", data)
        workflow.process(self.db, "/update", dict(data, confirmed=True))
        self.assertEqual(self.send(), 200)
        self.assertEqual(
            self.db.execute("SELECT state,revision FROM tickets").fetchall(),
            [("Ratkaistu", 3)],
        )

    def test_reordered_and_distinct(self):
        self.assertEqual(self.send("resolved"), 200)
        self.assertEqual(self.send(startsAt=self.start.replace("+00:00", "Z")), 200)
        self.assertEqual(self.send(startsAt=self.now.isoformat()), 200)
        self.assertEqual(
            self.db.execute("SELECT revision FROM tickets ORDER BY id").fetchall(),
            [(2,), (1,)],
        )
