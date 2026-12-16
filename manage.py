"""Privileged local administration. Never put passwords in command arguments."""

import argparse
import getpass
import os
import secrets
from contextlib import closing

import identity
import support
import vault
import backups
from pathlib import Path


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
    commands.add_parser("retention-preview").add_argument("days", type=int)
    commands.add_parser("backup")
    check = commands.add_parser("check")
    check.add_argument("source", type=Path)
    restore = commands.add_parser("restore")
    restore.add_argument("source", type=Path)
    restore.add_argument("destination", type=Path)
    wrap = commands.add_parser("wrap-key")
    wrap.add_argument("arn")
    wrap.add_argument("destination", type=Path)
    commands.add_parser("reset-mfa").add_argument("name")
    entra = commands.add_parser("entra")
    entra.add_argument("name")
    entra.add_argument("role", choices=identity.ROLES)
    entra.add_argument("tenant")
    entra.add_argument("oid")
    commands.add_parser("signing-key")
    commands.add_parser("import-guides").add_argument("file", type=Path)
    args = parser.parse_args()
    action = args.action
    if action == "retention-preview":
        from quality import retention

        with closing(vault.connect()) as db:
            print("Poistettavia ratkaistuja pyyntöjä:", retention(db, args.days))
        return
    if action == "signing-key":
        import guidepacks

        try:
            print(
                "Julkinen avain:",
                guidepacks.signer().public_key().public_bytes_raw().hex()
                if guidepacks.signing_path().exists()
                else guidepacks.create_signer(),
            )
        except ImportError:
            raise SystemExit("Asenna ensin sharing-lisäosa.")
        return
    if action == "import-guides":
        import guidepacks
        from workflow import Conflict

        try:
            rows = guidepacks.read_local(args.file)
            for r in rows:
                print("\n", r["title"], "\n", r["keywords"], "\n", r["solution"])
            if (
                input(
                    "Tarkistitko lähteen ja sisällön? Lisää kaikille käyttäjille kirjoittamalla HYVÄKSY: "
                )
                != "HYVÄKSY"
            ):
                print("Tuonti peruttu.")
                return
            with closing(vault.connect()) as db:
                count = guidepacks.commit(db, rows, "Oma dokumentaatio")
                identity.event(db, "system", "local guides " + str(count))
                print("Lisättyjä ohjeita:", count)
        except (ValueError, OSError, Conflict):
            raise SystemExit(
                "Tarkista tiedosto, otsikoiden yksilöllisyys ja arkaluonteiset tiedot."
            )
        return
    if action == "backup":
        print(backups.snapshot())
        return
    if action == "check":
        backups.check_restore(args.source)
        print("Palautustesti onnistui.")
        return
    if action == "restore":
        backups.restore(args.source, args.destination)
        print("Palautettu erilliseen tiedostoon.")
        return
    if action == "wrap-key":
        import kms

        kms.wrap(vault.local_key(), args.arn, args.destination)
        return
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
        identity.initialize(db)
        if action == "entra":
            identity.create_entra(db, args.name, args.role, args.tenant, args.oid)
        elif action == "reset-mfa":
            if not db.execute(
                "UPDATE accounts SET totp=NULL,last_step=-1,generation=generation+1 WHERE username=? AND external IS NULL",
                (args.name,),
            ).rowcount:
                raise SystemExit("Tuntematon paikallinen käyttäjä.")
        elif action == "events":
            for row in db.execute(
                "SELECT created_at,username,action FROM events ORDER BY id DESC LIMIT 100"
            ):
                print(*row)
        elif action == "list":
            for row in db.execute(
                "SELECT username,role,enabled,totp IS NOT NULL,external IS NOT NULL FROM accounts ORDER BY username"
            ):
                print(*row)
        elif action == "create":
            identity.create(db, args.name, args.role, read_password(), True)
        elif action == "reset":
            if not db.execute(
                "UPDATE accounts SET digest=?,generation=generation+1,reset=1 WHERE username=? AND external IS NULL",
                (identity.password(read_password()), args.name),
            ).rowcount:
                raise SystemExit("Tuntematon käyttäjä.")
        else:
            if not db.execute(
                "UPDATE accounts SET enabled=?,generation=generation+1 WHERE username=?",
                (int(action == "enable"), args.name),
            ).rowcount:
                raise SystemExit("Tuntematon käyttäjä.")
        if action not in ("list", "events"):
            identity.event(db, args.name, "manage " + action)


if __name__ == "__main__":
    main()
