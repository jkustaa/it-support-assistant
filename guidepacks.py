"""Approved knowledge only. Local authoring and opt-in signed transport."""

from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import time
import unicodedata

import privacy
import identity
import vault
from workflow import Conflict

ROUTES = {"/pack-export", "/pack-review", "/pack-accept"}
KEY = secrets.token_bytes(32)
LIMIT = 20
VERSION = "ITKB1"


def canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def signing_path():
    return vault.KEY.parent / "guide-signing.key"


def create_signer():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    path = signing_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    private = Ed25519PrivateKey.generate()
    with path.open("xb") as file:
        os.fchmod(file.fileno(), 0o600)
        file.write(private.private_bytes_raw())
    return private.public_key().public_bytes_raw().hex()


def signer():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    path = signing_path()
    if (
        path.is_symlink()
        or not path.is_file()
        or stat.S_IMODE(path.stat().st_mode) & 0o077
    ):
        raise ValueError()
    return Ed25519PrivateKey.from_private_bytes(path.read_bytes())


def trusted():
    return {
        k.strip()
        for k in os.getenv("SUPPORT_TRUSTED_SIGNERS", "").split(",")
        if re.fullmatch("[0-9a-f]{64}", k.strip())
    }


def options():
    try:
        import cryptography.hazmat.primitives.asymmetric.ed25519  # noqa: F401
    except ImportError:
        return dict(send=False, receive=False)
    return dict(
        send=os.getenv("SUPPORT_EXPORT_GUIDES") == "1" and signing_path().is_file(),
        receive=bool(trusted()),
    )


def check_text(s, limit):
    if (
        not isinstance(s, str)
        or not s.strip()
        or len(s) > limit
        or any(unicodedata.category(c).startswith("C") and c != "\n" for c in s)
        or any(c in s for c in ("<", ">", "@", privacy.MASK))
        or privacy.protect(s) != s
    ):
        raise ValueError()
    return s.strip()


def today():
    return datetime.now(timezone.utc).date()


def validate(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= LIMIT:
        raise ValueError()
    titles = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != {
            "title",
            "keywords",
            "solution",
            "expires",
        }:
            raise ValueError()
        for k, n in (("title", 100), ("keywords", 120), ("solution", 600)):
            if check_text(r[k], n) != r[k]:
                raise ValueError()
        if (
            "\n" in r["title"]
            or not re.fullmatch(r"[\w -]+", r["keywords"])
            or not re.search(r"[^\W\d_]{3}", r["keywords"])
        ):
            raise ValueError()
        if not isinstance(r["expires"], str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", r["expires"]
        ):
            raise ValueError()
        if (
            not today()
            < today().fromisoformat(r["expires"])
            <= today() + timedelta(days=365)
        ):
            raise ValueError()
        title = r["title"].casefold()
        if title in titles:
            raise ValueError()
        titles.add(title)
    if len(canonical(rows)) > 48000:
        raise ValueError()
    return rows


def read_local(path: Path):
    if (
        path.suffix.lower() not in (".md", ".txt")
        or path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > 48000
    ):
        raise ValueError()
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text.startswith("# "):
        raise ValueError()
    rows = []
    for block in re.split(r"(?m)^# ", text)[1:]:
        title, keywords, body = block.split("\n", 2)
        if not keywords.startswith("Hakusanat:"):
            raise ValueError()
        rows.append(
            dict(
                title=title.strip(),
                keywords=keywords[10:].strip().casefold(),
                solution=body.strip(),
                expires=str(today() + timedelta(days=180)),
            )
        )
    return validate(rows)


def commit(db, rows, source):
    validate(rows)
    with db:
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        titles = {
            r[0].strip().casefold()
            for r in db.execute(
                "SELECT title FROM cards UNION ALL SELECT title FROM articles"
            )
        }
        if any(r["title"].casefold() in titles for r in rows):
            raise Conflict()
        db.executemany(
            """INSERT INTO cards(id,title,keywords,solution,expires,source)
         VALUES(?,?,?,?,?,?)""",
            [
                (
                    "OH-" + secrets.token_hex(5),
                    r["title"],
                    r["keywords"].casefold(),
                    r["solution"],
                    r["expires"],
                    source,
                )
                for r in rows
            ],
        )
    return len(rows)


def export(db, ids):
    if (
        not isinstance(ids, list)
        or not 1 <= len(ids) <= LIMIT
        or not all(isinstance(s, str) for s in ids)
        or len(set(ids)) != len(ids)
    ):
        raise ValueError()
    rows = []
    for key in ids:
        row = db.execute(
            "SELECT title,keywords,solution,expires FROM cards WHERE id=? AND expires>date('now')",
            (key,),
        ).fetchone()
        if not row:
            raise Conflict()
        rows.append(dict(zip(("title", "keywords", "solution", "expires"), row)))
    private = signer()
    payload = dict(
        version=VERSION,
        articles=validate(rows),
        sender=private.public_key().public_bytes_raw().hex(),
    )
    return dict(payload=payload, signature=private.sign(canonical(payload)).hex())


def verified(package):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if not isinstance(package, dict) or set(package) != {"payload", "signature"}:
        raise ValueError()
    payload = package["payload"]
    if (
        not isinstance(payload, dict)
        or set(payload) != {"version", "sender", "articles"}
        or payload["version"] != VERSION
        or payload["sender"] not in trusted()
    ):
        raise ValueError()
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(payload["sender"])).verify(
            bytes.fromhex(package["signature"]), canonical(payload)
        )
    except InvalidSignature:
        raise ValueError() from None
    return validate(payload["articles"]), payload["sender"]


def process(db, path, data, csrf):
    config = options()
    if path == "/pack-export":
        if not config["send"]:
            raise identity.Denied()
        if data.get("confirmed") is not True:
            raise ValueError()
        return export(db, data.get("ids"))
    if not config["receive"]:
        raise identity.Denied()
    rows, sender = verified(data.get("package"))
    now = int(time.time())

    def receipt(stamp):
        return hmac.digest(
            KEY, canonical([csrf, data["package"], stamp]), hashlib.sha256
        ).hex()

    if path == "/pack-review":
        return dict(sender=sender, rows=rows, stamp=now, receipt=receipt(now))
    if path != "/pack-accept" or data.get("confirmed") is not True:
        raise ValueError()
    stamp = data.get("stamp")
    if (
        type(stamp) is not int
        or not 0 <= now - stamp < 600
        or not hmac.compare_digest(receipt(stamp), data.get("receipt", ""))
    ):
        raise Conflict()
    indexes = data.get("selection")
    if (
        not isinstance(indexes, list)
        or not indexes
        or not all(type(i) is int and 0 <= i < len(rows) for i in indexes)
    ):
        raise ValueError()
    return dict(
        count=commit(
            db, [rows[i] for i in indexes], "Tarkistettu paketti · " + sender[:12]
        )
    )
