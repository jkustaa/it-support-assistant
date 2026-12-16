"""Optional single-tenant Microsoft identity platform authorization code flow."""

import base64
import hashlib
import json
import os
import re
import secrets
import time
from http.client import HTTPSConnection
from pathlib import Path
from threading import Lock
from urllib.parse import urlencode, parse_qs
from uuid import UUID

from identity import Unauthorized

HOST = "login.microsoftonline.com"


def configured(origin):
    values = [
        os.getenv("SUPPORT_ENTRA_" + key) for key in ("TENANT", "CLIENT", "SECRET_FILE")
    ]
    if not any(values) and not os.getenv("SUPPORT_ENTRA_REQUIRED_ROLE"):
        return None
    if not all(values) or not origin.startswith("https://"):
        raise ValueError("Entra requires HTTPS and complete settings")
    file = Path(values[2])
    if file.is_symlink() or file.stat().st_mode & 0o077:
        raise PermissionError("Use a private Entra secret file")
    return Entra(origin, *values[:2], file.read_text().strip())


class Entra:
    def __init__(self, origin, tenant, client, secret):
        import jwt

        self.tenant = str(UUID(tenant))
        self.client = str(UUID(client))
        self.required_role = os.getenv("SUPPORT_ENTRA_REQUIRED_ROLE", "")
        if self.required_role and not re.fullmatch(
            r"[a-zA-Z0-9_.-]{1,100}", self.required_role
        ):
            raise ValueError("Invalid Entra app role")
        self.secret = secret
        if not secret:
            raise ValueError()
        self.redirect = origin + "/entra/callback"
        self.issuer = f"https://{HOST}/{self.tenant}/v2.0"
        self.keys = jwt.PyJWKClient(
            f"https://{HOST}/{self.tenant}/discovery/v2.0/keys", timeout=8
        )
        self.lock = Lock()
        self.flows = {}

    def start(self):
        state, nonce, binder, verifier = (secrets.token_urlsafe(40) for _ in range(4))
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .decode()
            .rstrip("=")
        )
        with self.lock:
            now = time.monotonic()
            self.flows = {k: v for k, v in self.flows.items() if now - v[0] < 300}
            if len(self.flows) >= 64:
                raise Unauthorized()
            self.flows[state] = (now, binder, nonce, verifier)
        params = dict(
            response_type="code",
            response_mode="query",
            scope="openid profile",
            client_id=self.client,
            redirect_uri=self.redirect,
            state=state,
            nonce=nonce,
            code_challenge=challenge,
            code_challenge_method="S256",
        )
        return f"https://{HOST}/{self.tenant}/oauth2/v2.0/authorize?" + urlencode(
            params
        ), binder

    def exchange(self, code, verifier):
        conn = HTTPSConnection(HOST, timeout=10)
        try:
            payload = urlencode(
                dict(
                    client_id=self.client,
                    client_secret=self.secret,
                    code=code,
                    code_verifier=verifier,
                    redirect_uri=self.redirect,
                    grant_type="authorization_code",
                )
            )
            conn.request(
                "POST",
                f"/{self.tenant}/oauth2/v2.0/token",
                payload,
                {"Content-Type": "application/x-www-form-urlencoded"},
            )
            response = conn.getresponse()
            if response.status != 200:
                raise Unauthorized()
            return json.loads(response.read(65536))["id_token"]
        finally:
            conn.close()

    def finish(self, query, binder):
        import jwt

        values = parse_qs(query, max_num_fields=16)
        with self.lock:
            flow = self.flows.pop(values.get("state", [""])[0], None)
        if (
            not flow
            or time.monotonic() - flow[0] > 300
            or flow[1] != binder
            or "code" not in values
        ):
            raise Unauthorized()
        token = self.exchange(values["code"][0], flow[3])
        key = self.keys.get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=self.client,
            issuer=self.issuer,
            options={
                "require": ["exp", "iat", "nbf", "sub", "nonce", "tid", "oid"],
                "strict_aud": True,
            },
        )
        if claims["nonce"] != flow[2] or claims["tid"] != self.tenant:
            raise Unauthorized()
        roles = claims.get("roles")
        if self.required_role and (
            not isinstance(roles, list) or self.required_role not in roles
        ):
            raise Unauthorized()
        return self.tenant + ":" + str(UUID(claims["oid"]))
