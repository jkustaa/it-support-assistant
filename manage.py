"""Privileged local administration. Never put passwords in command arguments."""

import argparse
import getpass
import os
import secrets
from contextlib import closing

import identity
import support
import vault


def read_password():
    first = getpass.getpass("Salasana (15–128 merkkiä): ")
    if first != getpass.getpass("Toista salasana: "):
        raise SystemExit("Salasanat eivät täsmää.")
    return first


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    for action in (
        "init",
        "migrate",
        "create",
        "reset",
        "disable",
        "enable",
        "list",
        "events",
    ):
        cmd = commands.add_parser(action)
        if action in ("init", "migrate"):
            cmd.add_argument(
                "--bootstrap",
                action="store_true",
                help="Generate a temporary local admin password",
            )
        if action in ("create", "reset", "disable", "enable"):
            cmd.add_argument("name")
        if action == "create":
            cmd.add_argument("role", choices=identity.ROLES)
    args = parser.parse_args()
    action = args.action
    if action in ("init", "migrate"):
        if action == "init" and vault.DATABASE.exists():
            raise SystemExit("Tietokanta on jo olemassa.")
        secret = secrets.token_urlsafe(24) if args.bootstrap else read_password()
        identity.password(secret)
        if args.bootstrap:
            vault.KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with (vault.KEY.parent / "initial.secret").open("x") as file:
                file.write(secret)
        if action == "migrate":
            vault.migrate()
        elif not vault.KEY.exists():
            vault.create_key()
        with closing(vault.connect(create=action == "init")) as db:
            support.initialize(db)
            identity.create(db, "admin", "admin", secret, args.bootstrap)
        print("Valmis. Ensimmäinen käyttäjä on admin.")
        return
    with closing(vault.connect()) as db, db:
        if action == "events":
            for row in db.execute(
                "SELECT created_at,username,action FROM events ORDER BY id DESC LIMIT 100"
            ):
                print(*row)
        elif action == "list":
            for row in db.execute(
                "SELECT username,role,enabled FROM accounts ORDER BY username"
            ):
                print(*row)
        elif action == "create":
            identity.create(db, args.name, args.role, read_password(), True)
        elif action == "reset":
            if not db.execute(
                "UPDATE accounts SET digest=?,generation=generation+1,reset=1 WHERE username=?",
                (identity.password(read_password()), args.name),
            ).rowcount:
                raise SystemExit("Tuntematon käyttäjä.")
        else:
            if not db.execute(
                "UPDATE accounts SET enabled=?,generation=generation+1 WHERE username=?",
                (int(action == "enable"), args.name),
            ).rowcount:
                raise SystemExit("Tuntematon käyttäjä.")


if __name__ == "__main__":
    main()
