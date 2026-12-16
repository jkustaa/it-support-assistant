"""Offline v0.5 checks. Never contact an identity or cloud provider."""

import os
import secrets
import time
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
from urllib.parse import urlparse, parse_qs
from uuid import uuid4

import pyotp
import backups
import entra
import identity
import kms
import support
import vault


class Offline(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "SUPPORT_BACKUPS": str(self.root / "copies"),
                    "SUPPORT_KMS_ARN": "",
                    "SUPPORT_KMS_BLOB": "",
                },
            )
        )
        self.enterContext(patch.object(vault, "KEY", self.root / "key"))
        self.enterContext(patch.object(vault, "DATABASE", self.root / "desk.db"))
        vault.create_key()
        self.db = self.enterContext(closing(vault.connect(create=True)))
        support.initialize(self.db)
        self.password = secrets.token_urlsafe(24)
        identity.create(self.db, "user", "requester", self.password)
        self.sessions = identity.Sessions()

    def test_backup(self):
        source = backups.snapshot(auto=True)
        self.assertIsNone(backups.snapshot(auto=True))
        self.assertEqual(source.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(b"SQLite format", source.read_bytes())
        target = self.root / "restored.db"
        backups.restore(source, target)
        with closing(vault.connect(target)) as db:
            self.assertEqual(
                db.execute("SELECT username FROM accounts").fetchone()[0], "user"
            )
        for path in (target, vault.DATABASE):
            with self.assertRaises(FileExistsError):
                backups.restore(source, path)

    def test_corruption(self):
        file = backups.snapshot()
        file.write_bytes(file.read_bytes()[:120])
        with self.assertRaises((vault.sql.DatabaseError, ValueError)):
            backups.check_restore(file)

    def test_retention(self):
        manual = backups.snapshot()
        for i in range(8):
            f = manual.parent / f"auto-2000010{i + 1}T000000Z.db"
            f.write_bytes(manual.read_bytes())
            os.utime(f, (10, 10))
        backups.snapshot(True)
        self.assertTrue(manual.exists())
        self.assertEqual(len(backups.automatic_files()), 7)

    def test_kms(self):
        arn = "arn:aws:kms:eu-north-1:111122223333:key/example"
        file = self.root / "wrapped.kms"
        with patch("kms.client") as client:
            service = client.return_value
            service.encrypt.return_value = {"CiphertextBlob": b"wrapped"}
            service.decrypt.return_value = {"Plaintext": vault.local_key()}
            kms.wrap(vault.local_key(), arn, file)
            self.assertEqual(file.read_bytes(), b"wrapped")
            with patch.dict(
                os.environ, SUPPORT_KMS_ARN=arn, SUPPORT_KMS_BLOB=str(file)
            ):
                with patch("vault.local_key", side_effect=AssertionError):
                    for _ in range(2):
                        with closing(vault.connect()) as db:
                            self.assertTrue(
                                db.execute("SELECT 1 FROM accounts").fetchone()
                            )
            self.assertEqual(service.decrypt.call_count, 2)
            service.decrypt.assert_called_with(
                KeyId=arn, CiphertextBlob=b"wrapped", EncryptionContext=kms.CONTEXT
            )
        kms.unwrap.cache_clear()

    def test_local_default(self):
        with patch("kms.client", side_effect=AssertionError):
            vault.raw_key()
            with patch.dict(os.environ, SUPPORT_KMS_ARN="missing"):
                with self.assertRaises(ValueError):
                    vault.raw_key()

    def test_totp(self):
        credentials = dict(username="user", password=self.password)
        _, session = self.sessions.login(self.db, credentials)
        csrf = session["csrf"]

        def setup(path, data):
            return self.sessions.setup(self.db, "user", 1, csrf, "/mfa/" + path, data)

        with self.assertRaises(ValueError):
            setup("start", dict(password="bad"))
        seed = setup("start", credentials)["seed"]
        otp = pyotp.TOTP(seed)
        start = 1800000000
        with patch("time.time", return_value=start):
            setup("confirm", dict(otp=otp.at(start)))
            with self.assertRaises(identity.Unauthorized):
                self.sessions.login(self.db, credentials)
            with self.assertRaises(identity.Unauthorized):
                self.sessions.login(self.db, dict(credentials, otp=otp.at(start)))
        with patch("time.time", return_value=start + 30):
            data = dict(credentials, otp=otp.at(start + 30))
            self.assertTrue(self.sessions.login(self.db, data)[1]["mfa"])
            with self.assertRaises(identity.Unauthorized):
                self.sessions.login(self.db, data)

    def test_mfa_expiry(self):
        pending = self.sessions.setup(
            self.db, "user", 1, "session", "/mfa/start", dict(password=self.password)
        )
        with (
            patch("identity.time.monotonic", return_value=10**14),
            self.assertRaises(ValueError),
        ):
            self.sessions.setup(
                self.db,
                "user",
                1,
                "session",
                "/mfa/confirm",
                dict(otp=pyotp.TOTP(pending["seed"]).now()),
            )

    def test_mapping(self):
        tenant, oid = str(uuid4()), str(uuid4())
        identity.create_entra(self.db, "cloud", "support", tenant, oid)
        with self.assertRaises(identity.Unauthorized):
            self.sessions.external_login(self.db, f"{uuid4()}:{oid}")
        with self.assertRaises(identity.Unauthorized):
            self.sessions.login(self.db, dict(username="cloud", password=self.password))
        token, result = self.sessions.external_login(self.db, f"{tenant}:{oid}")
        self.assertEqual(result["role"], "support")
        with self.assertRaises(identity.Denied):
            self.sessions.verify(self.db, token, result["csrf"], "/password")

    def test_entra_https(self):
        with patch.dict(os.environ, SUPPORT_ENTRA_TENANT="bad"):
            with self.assertRaises(ValueError):
                entra.configured("http://127.0.0.1:8765")

    def test_signed_flow(self):
        try:
            import jwt
            from cryptography.hazmat.primitives.asymmetric import rsa
        except ImportError:
            self.skipTest("Install entra extra for signature checks")
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        client = entra.Entra(
            "https://example.invalid", str(uuid4()), str(uuid4()), "dummy"
        )
        client.keys = Mock()
        client.keys.get_signing_key_from_jwt.return_value.key = key.public_key()
        oid = str(uuid4())

        def flow(**overrides):
            url, binder = client.start()
            params = parse_qs(urlparse(url).query)
            self.assertEqual(params["code_challenge_method"], ["S256"])
            now = int(time.time())
            claims = dict(
                aud=client.client,
                iss=client.issuer,
                tid=client.tenant,
                oid=oid,
                nonce=params["nonce"][0],
                sub="demo",
                iat=now,
                nbf=now,
                exp=now + 90,
            )
            token = jwt.encode(claims | overrides, key, algorithm="RS256")
            client.exchange = Mock(return_value=token)
            return "code=test&state=" + params["state"][0], binder

        args = flow()
        self.assertEqual(client.finish(*args), client.tenant + ":" + oid)
        with self.assertRaises(identity.Unauthorized):
            client.finish(*args)
        client.required_role = "Support.Access"
        for roles in (None, "Support.Access", ["Support.Admin"], []):
            with self.assertRaises(identity.Unauthorized):
                client.finish(*flow(roles=roles))
        self.assertEqual(
            client.finish(*flow(roles=["Support.Access"])), client.tenant + ":" + oid
        )
        client.required_role = ""
        for changes in (
            dict(tid=str(uuid4())),
            dict(nonce="wrong"),
            dict(aud="wrong"),
            dict(exp=1),
        ):
            with self.assertRaises((jwt.InvalidTokenError, identity.Unauthorized)):
                client.finish(*flow(**changes))
        with self.assertRaises(identity.Unauthorized):
            client.finish(flow()[0], "wrong")

    def test_sso_http_roundtrip(self):
        import app
        import json
        from io import BytesIO

        tenant, oid = str(uuid4()), str(uuid4())
        identity.create_entra(self.db, "external", "support", tenant, oid)
        with patch("entra.configured", return_value=Mock()) as provider:
            application = app.Application("https://desk.example.invalid")
        provider.return_value.finish.return_value = tenant + ":" + oid

        def request(path, cookie, method="POST"):
            reply = {}

            def start(status, headers):
                reply.update(status=status, headers=headers)

            env = dict(
                PATH_INFO=path,
                HTTP_HOST="desk.example.invalid",
                HTTP_ORIGIN=application.origin,
                CONTENT_TYPE="application/json",
                CONTENT_LENGTH="2",
                REQUEST_METHOD=method,
                HTTP_COOKIE=cookie,
                QUERY_STRING="code=demo&state=unit",
            )
            env["wsgi.input"] = BytesIO(b"{}")
            response = application(env, start)
            return reply, json.loads(response[0])

        reply, _ = request("/entra/callback", "__Host-flow=demo", "GET")
        self.assertIn(("Location", "/#sso"), reply["headers"])
        cookie = next(
            value.split(";")[0]
            for field, value in reply["headers"]
            if field == "Set-Cookie" and value.startswith("__Host-support=")
        )
        reply, user = request("/sso/resume", cookie)
        self.assertTrue(user["external"])
        self.assertEqual(user["role"], "support")
        self.assertEqual(user["username"], "external")
        provider.return_value.finish.side_effect = identity.Unauthorized()
        failed, _ = request("/entra/callback", "__Host-flow=demo", "GET")
        self.assertIn(("Location", "/#sso-failed"), failed["headers"])

    def test_upgrade_v04(self):
        self.db.execute("DROP TABLE accounts")
        self.db.execute("""CREATE TABLE accounts(username TEXT PRIMARY KEY,digest TEXT NOT NULL,role TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,generation INTEGER NOT NULL DEFAULT 1,reset INTEGER NOT NULL DEFAULT 0)""")
        identity.create(self.db, "legacy", "support", self.password)
        identity.initialize(self.db)
        identity.initialize(self.db)
        _, session = self.sessions.login(
            self.db, dict(username="legacy", password=self.password)
        )
        self.assertEqual(session["role"], "support")
        self.assertFalse(session["mfa"])
