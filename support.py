"""Local support intake and article lookup using fictional examples."""

import os
import finnish
import incidents
import identity
import vault
from contextlib import closing


import desk
import library
from privacy import protect
from knowledge import EXTRA
from workflow import migrate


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
    with db:
        identity.initialize(db)
        migrate(db)
        desk.initialize(db)
        incidents.initialize(db)
        library.initialize(db)
        db.executemany("INSERT OR IGNORE INTO articles VALUES (?, ?, ?, ?)", ARTICLES)


ALIASES = {
    "kakkosnäyttö": "näyttö",
    "lisänäyttö": "näyttö",
    "työposti": "sähköposti",
    "jäätyilee": "jumittaa",
    "jäätyy": "jumittaa",
    "jumittuu": "jumittaa",
    "vahvistuspyyntöjä": "vahvistuspyyntö",
    "oikeudet": "käyttöoikeudet",
    "printer": "tulostin",
    "printing": "tulostus",
    "monitor": "näyttö",
    "display": "näyttö",
    "microphone": "mikrofoni",
    "mic": "mikrofoni",
    "wireless": "wifi",
    "email": "sähköposti",
    "camera": "kamera",
    "webcam": "kamera",
    "headphones": "kuulokkeet",
    "speakers": "kaiuttimet",
    "slow": "hidas",
    "storage": "levytila",
    "login": "kirjautuminen",
    "password": "salasana",
    "suspicious": "epäilyttävä",
    "folder": "kansioon",
    "sync": "synkronointi",
    "syncing": "synkronointi",
    "browser": "selain",
    "website": "verkkosivu",
    "mouse": "hiiri",
    "keyboard": "näppäimistö",
    "activation": "aktivointi",
    "licence": "lisenssi",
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
    "tulostn": "tulostin",
    "tulostimesta": "tulostin",
    "printterillä": "printteri",
    "mikrofni": "mikrofoni",
    "mikrofooni": "mikrofoni",
    "mikin": "mikki",
    "mikkiä": "mikki",
    "kameraa": "kamera",
    "kaamera": "kamera",
    "kamerra": "kamera",
    "webbikamera": "kamera",
    "näytöstä": "näyttö",
    "naytto": "näyttö",
    "näyttöni": "näyttö",
    "wifii": "wifi",
    "wifissä": "wifi",
    "langatonta": "wlan",
    "sähköpostini": "sähköposti",
    "sähköpostiini": "sähköposti",
    "sähköpostitili": "sähköposti",
    "sahkoposti": "sähköposti",
    "outlookki": "outlook",
    "jumii": "jumittaa",
    "kuulokkeissa": "kuulokkeet",
    "vpnää": "vpn",
}
PHRASES = {
    "puhe ei kuulu": "mikrofoni",
    "puheeni ei kuulu": "mikrofoni",
    "ääneni ei kuulu": "mikrofoni",
    "kalasteluviesti": "kalastelu",
    "c-asema": "levytila",
    "levy on täynnä": "levytila",
    "vpn-tunneli": "vpn",
    "hyväksymään kirjautum": "vahvistuspyyntö",
    "vierasta kirjautum": "vahvistuspyyntö",
    "odottamaton kirjautum": "vahvistuspyyntö",
    "tuntematon kirjautum": "vahvistuspyyntö",
    "disk space": "levytila",
    "sign in": "kirjautuminen",
    "wi-fi": "wifi",
    "cannot hear me": "mikrofoni",
    "remote connection": "vpn",
    "verification request": "mfa",
    "company portal": "intune",
    "microsoft 365": "m365",
    "ehdollinen käyttö": "entra",
    "conditional access": "entra",
    "windows update": "windowsupdate",
    "en kuule": "kuulokkeet",
    "eivät kuule": "mikrofoni",
    "ei kuule mun": "mikrofoni",
    "levyllä ole tilaa": "levytila",
    "levy täynnä": "levytila",
    "etäverkko": "vpn",
    "tili lukossa": "lukittu",
    "tunnus lukossa": "lukittu",
    "tallennuskapasiteetti on käytetty": "levytila",
    "en näe itseäni videopalaverissa": "kamera",
    "paperille ei tule": "tulostus",
    "paperille ei ilmesty": "tulostus",
    "ei kuule mua": "mikrofoni",
    "ei kuule minua": "mikrofoni",
    "eivät kuule minua": "mikrofoni",
    "en pääse kirjautumaan": "kirjautuminen",
    "en pääse sisään": "kirjautuminen",
    "en saa tulostettua": "tulostus",
    "ei kuulu mun ääni": "mikrofoni",
}


FORMS = finnish.variants(ARTICLES)


def search(db, issue):
    words = finnish.terms(issue, ALIASES, PHRASES, FORMS)
    extra = {
        article
        for word, article in db.execute("SELECT word,article FROM vocabulary")
        if word in words
    }
    rows = library.rows(db)
    # Prefer product names and inflected keywords over loose synonyms.
    direct = finnish.terms(issue, {}, {}, FORMS)
    rows.sort(key=lambda row: not bool(direct.intersection(row[2].split())))
    # A specific symptom outranks an application name or generic permission word.
    excluded = set()
    if words.intersection({"mikrofoni", "kuulokkeet", "kamera"}):
        excluded.add("KB-019")
    if "sharepoint" in words:
        excluded.add("KB-014")
    return [
        (key, title, solution)
        for key, title, keys, solution in rows
        if key not in excluded
        if key in extra
        or words.intersection(keys.split())
        or title.casefold() == issue.casefold().strip(" .!?")
    ]


def ask(prompt):
    while True:
        answer = input(prompt + " ").strip()
        if answer:
            return protect(answer)
        print("Kirjoita lyhyt vastaus.")


def intake(db, owner=None):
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
            "INSERT INTO tickets (id,issue, impact, attempted, owner) VALUES ((SELECT max(highest,coalesce((SELECT max(id) FROM tickets),0))+1 FROM retired),?, ?, ?, ?)",
            (issue, impact, attempted, owner),
        ).lastrowid
        desk.record(db, number, owner, "Pyyntö luotu")
    print(f"Luonnos #{number} tallennettiin. Pyyntöä ei lähetetty.")


if __name__ == "__main__":
    import getpass

    os.umask(0o077)
    with closing(vault.connect()) as connection:
        user = input("Käyttäjätunnus: ").strip()
        try:
            _, account = identity.Sessions().login(
                connection,
                dict(
                    username=user,
                    password=getpass.getpass("Salasana: "),
                    otp=getpass.getpass("Tunnistuskoodi (jos käytössä): "),
                ),
            )
        except identity.Unauthorized:
            raise SystemExit("Kirjautuminen epäonnistui.")
        if account["reset"]:
            raise SystemExit("Vaihda salasana selaimessa.")
        intake(connection, user)
