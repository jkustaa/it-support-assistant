"""Contract tests with temporary data and a real stdio client."""

import hashlib
from pathlib import Path
import io
import json
import os
import sqlite3
import sys
import unittest
from unittest.mock import patch
from importlib.util import find_spec

import app
import quality
import support
import performance


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.token = "x" * 48
        with patch.dict(
            os.environ,
            SUPPORT_API_SHA256=hashlib.sha256(self.token.encode()).hexdigest(),
        ):
            self.application = app.Application()

    def request(self, path, body=None, status=200, token=None):
        data = json.dumps(body).encode()
        response = []
        env = dict(
            PATH_INFO="/api/v1/" + path,
            HTTP_HOST=app.HOST,
            REQUEST_METHOD="GET" if body is None else "POST",
            CONTENT_TYPE="application/json",
            CONTENT_LENGTH=len(data),
            HTTP_AUTHORIZATION="Bearer " + (self.token if token is None else token),
        )
        env["wsgi.input"] = io.BytesIO(data)
        with patch("vault.connect", side_effect=AssertionError):
            result = self.application(env, lambda s, h: response.append(s))
        self.assertEqual(int(response[0].split()[0]), status)
        return json.loads(result[0])

    def test_english_intake(self):
        item = app.agents.document(
            dict(
                issue="Printer will not print",
                history=["Impact: cannot work", "I tried a test page"],
            )
        )
        self.assertEqual(item["priority"], "P2")
        self.assertEqual(item["category"], "Laite")
        self.assertEqual(item["fields"][2], "a test page")

    def test_api(self):
        self.assertEqual(len(self.request("guides")), 24)
        self.assertEqual(self.request("guides/KB-001")["id"], "KB-001")
        spec = self.request("openapi.json")
        self.assertEqual(
            spec, json.loads(Path(__file__).with_name("openapi.json").read_text())
        )
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertEqual(len(spec["paths"]), 3)
        for target in ("jira", "servicenow"):
            preview = self.request(
                "simulations", dict(target=target, guide_id="KB-005")
            )
            self.assertTrue(preview["simulation"])
            self.assertFalse(preview["sent"])
            self.assertIn("[DEMO]", str(preview["payload"]))

    def test_limits(self):
        self.request("guides", token="", status=401)
        self.request("guides", token="y" * 48, status=401)
        for path in [
            "tickets",
            "guides/../keys",
            "guides/C-001",
            "audit",
            "diagnostics",
        ]:
            self.request(path, status=404)
        for body in [
            dict(target="jira", guide_id="KB-001", ticket=7),
            dict(target="other", guide_id="KB-001"),
            dict(target="jira", guide_id="x" * 600),
            dict(target="jira", guide_id=["KB-001"]),
        ]:
            self.request("simulations", body, status=400)
        self.application.digest = ""
        self.request("guides", status=404)

    def test_ratings(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        support.initialize(db)
        ballots = quality.Ballots()
        for method in ("semantic", "keyword"):
            t = ballots.issue("s", [("KB-001", "", "")], method)["KB-001"]
            ballots.vote(db, "s", dict(receipt=t, helpful=method == "semantic"))
        self.assertEqual(quality.by_method(db), [("keyword", 0, 1), ("semantic", 1, 0)])

    def test_metrics(self):
        with (
            patch.object(performance, "_totals", {}),
            patch("app.ollama", side_effect=TimeoutError()),
        ):
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            support.initialize(db)
            app.chat(db, ["Esitys pimeni"], keyword_only=False)
            diag = app.diagnostics()["stages"]
            self.assertEqual(diag["embed"]["errors"], 1)
            self.assertEqual(diag["embed"]["models"], 1)
            self.assertEqual(diag["search"]["models"], 0)
            self.assertNotIn("Esitys", str(diag))

    def test_english(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        support.initialize(db)
        for q, key in [
            ("My printer stopped printing", "KB-001"),
            ("My microphone is not working", "KB-003"),
            ("Suspicious email", "KB-013"),
        ]:
            result = app.chat(db, [q], keyword_only=True)
            self.assertEqual(result["sources"][0][0], key)


@unittest.skipUnless(find_spec("mcp"), "MCP extra")
class Protocol(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        from mcp import Client, StdioServerParameters

        async with Client(
            StdioServerParameters(command=sys.executable, args=["bridge.py"]),
            read_timeout_seconds=15,
        ) as client:
            self.assertEqual(
                {t.name for t in (await client.list_tools()).tools},
                {"list_guides", "read_guide", "simulate"},
            )
            for target in ["jira", "servicenow"]:
                result = await client.call_tool(
                    "simulate", dict(target=target, guide_id="KB-005")
                )
                self.assertFalse(json.loads(result.content[0].text)["sent"])
            result = await client.call_tool("read_guide", dict(guide_id="private"))
            self.assertTrue(result.is_error)
