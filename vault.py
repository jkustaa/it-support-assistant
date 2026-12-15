"""SQLCipher storage. A missing key never triggers automatic reinitialization."""

import os
import secrets
import stat
from contextlib import closing
from pathlib import Path

import sqlcipher3 as sql

ROOT = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("SUPPORT_DB", ROOT / "support.db"))
KEY = Path(os.environ.get("SUPPORT_KEY_FILE", ROOT / ".private" / "database.key"))


def create_key():
    if os.getenv("SUPPORT_KMS_ARN") or os.getenv("SUPPORT_KMS_BLOB"):
        raise ValueError("Initialize locally before enabling KMS")
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with KEY.open("xb") as file:
        os.fchmod(file.fileno(), 0o600)
        file.write(secrets.token_bytes(32))


def raw_key():
    arn = os.getenv("SUPPORT_KMS_ARN")
    blob = os.getenv("SUPPORT_KMS_BLOB")
    if arn or blob:
        if not arn or not blob:
            raise ValueError("Incomplete KMS configuration")
        from kms import unwrap

        key = unwrap(arn, blob)
    else:
        key = local_key()
    if len(key) != 32:
        raise ValueError("Invalid key size")
    return "x'" + key.hex() + "'"


def local_key():
    if KEY.is_symlink() or stat.S_IMODE(KEY.stat().st_mode) & 0o077:
        raise PermissionError("Key file must be private")
    key = KEY.read_bytes()
    if len(key) != 32:
        raise ValueError("Expected 32 byte database key")
    return key


def connect(path=None, *, create=False):
    path = DATABASE if path is None else path
    if path.is_symlink() or (not create and not path.is_file()):
        raise FileNotFoundError("Run manage.py init or migrate first")
    key = raw_key()
    db = sql.connect(str(path), timeout=5)
    try:
        db.set_key(key.encode("ascii"))
        if not db.execute("PRAGMA cipher_version").fetchone():
            raise RuntimeError("SQLCipher required")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("SELECT count(*) FROM sqlite_master").fetchone()
        return db
    except Exception:
        db.close()
        raise


def migrate():
    """Offline upgrade for a trusted, stopped 0.3 instance on local storage."""
    if DATABASE.is_symlink() or not DATABASE.is_file():
        raise ValueError("Missing legacy file")
    with DATABASE.open("rb") as file:
        if file.read(16) != b"SQLite format 3\x00":
            raise ValueError("Not a legacy SQLite file")
    if any(Path(str(DATABASE) + ext).exists() for ext in ("-wal", "-shm", "-journal")):
        raise ValueError("Stop all writers and check SQLite side files first")
    tmp = DATABASE.with_name(DATABASE.name + ".encrypted")
    if tmp.exists() or tmp.is_symlink():
        raise ValueError("Staging file already exists")
    if not KEY.exists():
        create_key()
    with closing(sql.connect(str(DATABASE))) as old:
        old.execute("PRAGMA temp_store=MEMORY")
        old.execute("PRAGMA trusted_schema=OFF")
        old.execute("ATTACH DATABASE ? AS encrypted KEY ?", (str(tmp), raw_key()))
        old.execute("SELECT sqlcipher_export('encrypted')").fetchone()
        old.execute("DETACH DATABASE encrypted")
        with closing(connect(tmp)) as new:
            if new.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Integrity check failed")
            tables = {
                r[0]
                for r in old.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if not {"articles", "tickets"} <= tables or tables - {
                "articles",
                "tickets",
                "cards",
            }:
                raise ValueError("Unexpected legacy schema")
            for name in tables:
                query = f"SELECT * FROM {name} ORDER BY id"
                if any(
                    a != b
                    for a, b in zip(old.execute(query), new.execute(query), strict=True)
                ):
                    raise ValueError("Export mismatch")
    tmp.chmod(0o600)
    os.replace(tmp, DATABASE)
