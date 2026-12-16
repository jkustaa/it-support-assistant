"""Encrypted SQLite snapshots with bounded retention and isolated restore checks."""

from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import tempfile
import threading
import time

import vault

LOCK = threading.Lock()


def folder():
    return Path(os.getenv("SUPPORT_BACKUPS", vault.DATABASE.parent / ".backups"))


def verify(file):
    with closing(vault.connect(file)) as db:
        if db.execute("PRAGMA cipher_integrity_check").fetchall() or db.execute(
            "PRAGMA integrity_check"
        ).fetchall() != [("ok",)]:
            raise ValueError("Invalid snapshot")
        for table in ("accounts", "tickets", "articles", "events", "cards"):
            db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone()


def restore(source, destination):
    """Never replace a live database or an existing file."""
    if (
        destination.exists()
        or destination.is_symlink()
        or destination.resolve() == vault.DATABASE.resolve()
    ):
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "restore.db"
        shutil.copyfile(source, stage)
        stage.chmod(0o600)
        verify(stage)
        os.link(stage, destination)


def check_restore(source):
    with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
        restore(source, Path(tmp) / "check.db")


def automatic_files():
    return sorted(folder().glob("auto-????????T??????Z.db"))


def snapshot(auto=False):
    with LOCK:
        root = folder()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or root.stat().st_mode & 0o077:
            raise PermissionError("Use a private backup directory")
        files = automatic_files()
        if auto and files and time.time() - files[-1].stat().st_mtime < 86400:
            return None
        name = ("auto-" if auto else "manual-") + datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%SZ.db"
        )
        target = root / name
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage = Path(tmp) / "snapshot.db"
            with closing(vault.connect()) as db:
                if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                    raise RuntimeError("Backup requires rollback journal mode")
                db.execute("BEGIN IMMEDIATE")
                with vault.DATABASE.open("rb") as src, stage.open("xb") as dst:
                    shutil.copyfileobj(src, dst, 256 * 1024)
                    dst.flush()
                    os.fsync(dst.fileno())
                db.rollback()
            stage.chmod(0o600)
            check_restore(stage)
            os.link(stage, target)
        if auto:
            for file in automatic_files()[:-7]:
                file.unlink()
        return target


def scheduled():
    import identity
    import quality

    while True:
        stage = "backup"
        try:
            if snapshot(True):
                with closing(vault.connect()) as db:
                    identity.event(db, "system", "backup verified")
                    stage = "retention"
                    count = quality.after_backup(
                        db, os.getenv("SUPPORT_RETENTION_DAYS")
                    )
                    if count:
                        identity.event(db, "system", "retired tickets " + str(count))
        except Exception:
            print(stage + " failed. Check settings, storage and key.", flush=True)
            try:
                with closing(vault.connect()) as db:
                    identity.event(db, "system", stage + " failed")
            except Exception:
                pass
        time.sleep(3600)


def start():
    threading.Thread(target=scheduled, daemon=True, name="backup").start()
