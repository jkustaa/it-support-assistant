"""Local support intake and article lookup using fictional examples."""

import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from knowledge import EXTRA

DATABASE = Path(__file__).with_name("support.db")
ARTICLES = [
    (
        "KB-001",
        "Tulostus ei käynnisty",
        "tulostin tulosta tulostus printteri",
        "Tarkista valittu tulostin ja tulostusjonon tila. Kokeile testisivua.",
    ),
    (
        "KB-002",
        "Ulkoisen näytön kuva puuttuu",
        "näyttö näytössä monitori kuvasignaali",
        "Tarkista näytön virta, kuvalähde ja kaapelin kiinnitys.",
    ),
    (
        "KB-003",
        "Mikrofoni ei välitä ääntä",
        "mikrofoni mikrofonini mikki mikrofonia",
        "Tarkista mykistys ja kokoussovelluksen valitsema mikrofoni. Kokeile testipuhelua.",
    ),
]


ARTICLES.extend((f"KB-{n:03}", *entry) for n, entry in enumerate(EXTRA, 4))


def connect():
    os.umask(0o077)
    db = sqlite3.connect(DATABASE)
    DATABASE.chmod(0o600)
    return db


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS articles (
            id TEXT PRIMARY KEY, title TEXT, keywords TEXT, solution TEXT
        );
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            issue TEXT NOT NULL, impact TEXT NOT NULL, attempted TEXT NOT NULL
        );
    """)
    columns = {row[1] for row in db.execute("PRAGMA table_info(tickets)")}
    with db:
        if "revision" not in columns:
            db.execute(
                "ALTER TABLE tickets ADD COLUMN revision INTEGER NOT NULL DEFAULT 1"
            )
        db.executemany("INSERT OR IGNORE INTO articles VALUES (?, ?, ?, ?)", ARTICLES)


def search(db, issue):
    words = set(re.findall(r"\w+", issue.casefold()))
    aliases = {
        "näytön": "näyttö",
        "monitorista": "monitori",
        "ruutu": "näyttö",
        "tulostettua": "tulostus",
        "tulostimella": "tulostin",
        "mikrofonin": "mikrofoni",
        "langattomaan": "wlan",
        "langattoman": "wlan",
        "wifin": "wifi",
        "sähköpostiin": "sähköposti",
        "kameran": "kamera",
    }
    words.update(aliases[w] for w in list(words) if w in aliases)
    if "wi-fi" in issue.casefold():
        words.add("wifi")
    if "eivät kuule minua" in issue.casefold():
        words.add("mikrofoni")
    rows = db.execute("SELECT id, title, keywords, solution FROM articles ORDER BY id")
    return [
        (key, title, solution)
        for key, title, keys, solution in rows
        if words.intersection(keys.split())
        or title.casefold() == issue.casefold().strip(" .!?")
    ]


def ask(prompt):
    while True:
        answer = input(prompt + " ").strip()
        if answer:
            return answer
        print("Kirjoita lyhyt vastaus.")


def intake(db):
    print("IT-tuki | Käytä vain kuvitteellisia tietoja. Älä kirjoita salasanoja.")
    issue = ask("Mikä ei toimi?")
    impact = ask("Ketä ongelma koskee ja mitä se estää?")
    attempted = ask("Mitä olet jo kokeillut?")
    print(
        f"\nTukipyyntöluonnos\nOngelma: {issue}\nVaikutus: {impact}\nKokeiltu: {attempted}"
    )
    hits = search(db, issue)
    if not hits:
        print("Sopivaa ohjetta ei löytynyt. Tukihenkilön kannattaa tarkistaa tilanne.")
    for key, title, solution in hits:
        print(f"\nMahdollinen ohje · {key} · {title}\n{solution}")
    if input(
        "\nTallennetaanko luonnos paikallisesti? [k/E] "
    ).strip().casefold() not in {"k", "kyllä"}:
        print("Luonnosta ei tallennettu.")
        return
    with db:
        number = db.execute(
            "INSERT INTO tickets (issue, impact, attempted) VALUES (?, ?, ?)",
            (issue, impact, attempted),
        ).lastrowid
    print(f"Luonnos #{number} tallennettiin. Pyyntöä ei lähetetty.")


if __name__ == "__main__":
    with closing(connect()) as connection:
        initialize(connection)
        intake(connection)
