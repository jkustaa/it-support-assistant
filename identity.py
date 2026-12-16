"""Local accounts, revocable in-memory sessions and server-side authorization."""

import hashlib
import pyotp
from uuid import UUID
import re
import secrets
import time
from threading import RLock, BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

ROLES = ("requester", "support", "admin")
HASHER = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
DUMMY = HASHER.hash(secrets.token_urlsafe(32))
WORK = BoundedSemaphore(2)
COMMON = {
    "/incidents",
    "/feedback",
    "/logout",
    "/mfa/start",
    "/mfa/confirm",
    "/password",
    "/assist",
    "/mask",
    "/chat",
    "/tickets",
    "/report",
    "/ticket",
    "/save",
}
STAFF = {"/incident", "/stats", "/update", "/desk", "/case", "/asset"}
ADMIN = {
    "/pack-review",
    "/pack-accept",
    "/pack-export",
    "/configure",
    "/diagnostics",
    "/audit",
    "/approve",
    "/withdraw",
    "/preview",
    "/candidate",
    "/library",
}


class Denied(Exception):
    pass


class Unauthorized(Exception):
    pass


class Limited(Exception):
    pass


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        username TEXT NOT NULL, action TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS accounts(
        username TEXT PRIMARY KEY, digest TEXT NOT NULL, role TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1, generation INTEGER NOT NULL DEFAULT 1,
        reset INTEGER NOT NULL DEFAULT 0)""")

    columns = {r[1] for r in db.execute("PRAGMA table_info(accounts)")}
    for name, kind in (
        ("totp", "TEXT"),
        ("last_step", "INTEGER NOT NULL DEFAULT -1"),
        ("external", "TEXT"),
    ):
        if name not in columns:
            db.execute(f"ALTER TABLE accounts ADD COLUMN {name} {kind}")
    db.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS external_account ON accounts(external)"
    )


def create_entra(db, name, role, tenant, oid):
    ref = f"{UUID(tenant)}:{UUID(oid)}"
    if not re.fullmatch(r"[a-z0-9._-]{3,48}", name) or role not in ROLES:
        raise ValueError()
    with db:
        db.execute(
            "INSERT INTO accounts(username,digest,role,external) VALUES(?,?,?,?)",
            (name, DUMMY, role, ref),
        )


def otp_step(seed, code):
    if not isinstance(code, str) or not re.fullmatch("[0-9]{6}", code):
        raise Unauthorized()
    current = int(time.time()) // 30
    for step in (current, current - 1):
        if pyotp.TOTP(seed).verify(code, for_time=step * 30):
            return step
    raise Unauthorized()


def password(value):
    if not isinstance(value, str) or not 15 <= len(value) <= 128 or not value.strip():
        raise ValueError("Use 15–128 characters")
    return HASHER.hash(value)


def create(db, name, role, secret, reset=False):
    if not re.fullmatch(r"[a-z0-9._-]{3,48}", name) or role not in ROLES:
        raise ValueError("Invalid account or role")
    with db:
        db.execute(
            "INSERT INTO accounts(username,digest,role,reset) VALUES(?,?,?,?)",
            (name, password(secret), role, int(reset)),
        )


def token_id(token):
    return hashlib.sha256(token.encode()).digest()


class Sessions:
    def __init__(self):
        self.lock = RLock()
        self.sessions = {}
        self.enrolling = {}
        self.attempts = {}

    def throttle(self, name):
        with self.lock:
            now = time.monotonic()
            self.attempts = {
                k: [t for t in v if t > now - 60]
                for k, v in self.attempts.items()
                if v and v[-1] > now - 60
            }
            if (
                len(self.attempts.get(name, [])) >= 5
                or sum(map(len, self.attempts.values())) >= 40
            ):
                raise Limited()
            self.attempts.setdefault(name, []).append(now)

    def login(self, db, data):
        name = data.get("username")
        secret = data.get("password")
        if (
            not isinstance(name, str)
            or not isinstance(secret, str)
            or len(name) > 48
            or len(secret) > 128
        ):
            raise Unauthorized()
        self.throttle(name)
        row = db.execute(
            "SELECT digest,enabled,generation,role,reset,totp FROM accounts WHERE username=? AND external IS NULL",
            (name,),
        ).fetchone()
        with WORK:
            try:
                HASHER.verify(row[0] if row else DUMMY, secret)
            except VerificationError:
                raise Unauthorized() from None
        if not row or not row[1]:
            raise Unauthorized()
        if row[5]:
            step = otp_step(row[5], data.get("otp"))
            with db:
                if not db.execute(
                    "UPDATE accounts SET last_step=? WHERE username=? AND generation=? AND last_step<?",
                    (step, name, row[2], step),
                ).rowcount:
                    raise Unauthorized()
        return self.issue(name, row)

    def external_login(self, db, ref):
        row = db.execute(
            "SELECT username,enabled,generation,role,reset,totp FROM accounts WHERE external=? AND enabled=1",
            (ref,),
        ).fetchone()
        if not row:
            raise Unauthorized()
        return self.issue(row[0], row, True)

    def issue(self, name, row, external=False):
        now = time.monotonic()
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_hex(32)
        with self.lock:
            self.attempts.pop(name, None)
            self.enrolling.pop(name, None)
            self.sessions = {
                k: v
                for k, v in self.sessions.items()
                if v[0] != name and v[2] > now - 900 and v[3] > now - 28800
            }
            self.sessions[token_id(token)] = (name, row[2], now, now, csrf)
        return token, dict(
            username=name,
            role=row[3],
            reset=bool(row[4]),
            csrf=csrf,
            external=external,
            mfa=bool(row[5]),
        )

    def setup(self, db, name, version, csrf, path, data):
        if path == "/mfa/start":
            self.throttle(name)
            row = db.execute(
                "SELECT digest FROM accounts WHERE username=? AND generation=? AND totp IS NULL AND external IS NULL",
                (name, version),
            ).fetchone()
            proof = data.get("password")
            if not row or not isinstance(proof, str) or len(proof) > 128:
                raise Denied()
            with WORK:
                try:
                    HASHER.verify(row[0], proof)
                except VerificationError:
                    raise ValueError() from None
            seed = pyotp.random_base32()
            with self.lock:
                self.enrolling[name] = (csrf, seed, time.monotonic())
            return dict(seed=seed)
        with self.lock:
            pending = self.enrolling.pop(name, None)
        if not pending or pending[0] != csrf or time.monotonic() - pending[2] > 300:
            raise ValueError()
        try:
            step = otp_step(pending[1], data.get("otp"))
        except Unauthorized:
            raise ValueError() from None
        with db:
            if not db.execute(
                "UPDATE accounts SET totp=?,last_step=?,generation=generation+1 WHERE username=? AND generation=? AND totp IS NULL AND external IS NULL",
                (pending[1], step, name, version),
            ).rowcount:
                raise Denied()
        return {}

    def verify(self, db, token, csrf, path):
        key = token_id(token)
        with self.lock:
            now = time.monotonic()
            session = self.sessions.get(key)
            if not session:
                raise Unauthorized()
            name, version, last, start, expected = session
            if not secrets.compare_digest(expected.encode(), csrf.encode()):
                raise Denied()
            row = db.execute(
                "SELECT role,reset,external FROM accounts WHERE username=? AND generation=? AND enabled=1",
                (name, version),
            ).fetchone()
            if now - last >= 900 or now - start >= 28800 or not row:
                del self.sessions[key]
                raise Unauthorized()
            role, reset, external = row
            if external and path in ("/password", "/mfa/start", "/mfa/confirm"):
                raise Denied()
            if role not in ROLES or (reset and path not in ("/password", "/logout")):
                raise Denied()
            if not (
                path in COMMON
                or role in ("support", "admin")
                and path in STAFF
                or role == "admin"
                and path in ADMIN
            ):
                raise Denied()
            if path != "/incidents":
                self.sessions[key] = (name, version, now, start, expected)
            if path == "/logout":
                del self.sessions[key]
                self.enrolling.pop(name, None)
            return name, role, version


def replace_password(db, name, version, value):
    with WORK, db:
        row = db.execute(
            "SELECT digest FROM accounts WHERE username=? AND generation=? AND enabled=1",
            (name, version),
        ).fetchone()
        if not row:
            raise Unauthorized()
        digest = password(value)
        try:
            if HASHER.verify(row[0], value):
                raise ValueError()
        except VerificationError:
            pass
        if not db.execute(
            "UPDATE accounts SET digest=?,reset=0,generation=generation+1 WHERE username=? AND generation=? AND enabled=1",
            (digest, name, version),
        ).rowcount:
            raise Unauthorized()


def event(db, name, action):
    # Log the authorized request, not the result or any user-supplied payload.
    with db:
        db.execute("INSERT INTO events(username,action) VALUES(?,?)", (name, action))
        db.execute("DELETE FROM events WHERE id <= (SELECT max(id) FROM events)-5000")
