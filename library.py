"""Human-reviewed retrieval cards kept separate from private tickets."""

import os
import re
import secrets
import privacy
import quality
import importer
from workflow import number, Conflict


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS cards(
        id TEXT PRIMARY KEY, title TEXT NOT NULL, keywords TEXT NOT NULL,
        solution TEXT NOT NULL, source TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)""")

    quality.initialize(db)


def rows(db):
    return db.execute("""SELECT id,title,keywords,solution FROM articles
        UNION ALL SELECT id,title,keywords,solution FROM cards WHERE expires>date('now') ORDER BY id""").fetchall()


def process(db, path, data):
    if path == "/library":
        return dict(
            vocabulary=db.execute(
                "SELECT word,article FROM vocabulary ORDER BY word"
            ).fetchall(),
            articles=db.execute(
                "SELECT id,title FROM articles UNION ALL SELECT id,title FROM cards WHERE expires>date('now') ORDER BY id"
            ).fetchall(),
            catalog=importer.CATALOG if os.getenv("SUPPORT_WEB") == "1" else {},
            cards=db.execute(
                "SELECT id,title,source,created,solution,expires,expires<=date('now'),keywords FROM cards ORDER BY created DESC"
            ).fetchall(),
        )
    if path == "/preview":
        return importer.preview(data.get("code"))
    if path == "/candidate":
        row = db.execute(
            "SELECT issue,resolution,revision FROM tickets WHERE id=? AND state='Ratkaistu'",
            (number(data.get("id")),),
        ).fetchone()
        if not row:
            raise Conflict()
        return dict(
            title=privacy.protect(row[0])[:100],
            solution=privacy.protect(row[1])[:600],
            revision=row[2],
        )
    if data.get("confirmed") is not True:
        raise ValueError()
    if path == "/withdraw":
        with db:
            if not db.execute(
                "DELETE FROM cards WHERE id=?", (data.get("card"),)
            ).rowcount:
                raise Conflict()
            db.execute("DELETE FROM vocabulary WHERE article=?", (data.get("card"),))
        return {}
    if path != "/approve":
        raise ValueError()
    title, keywords, solution = (data.get(k) for k in ("title", "keywords", "solution"))
    for value, limit in zip((title, keywords, solution), (100, 120, 600)):
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > limit
            or privacy.protect(value) != value
            or privacy.MASK in value
        ):
            raise ValueError()
    if not re.fullmatch(r"[\w äöåÄÖÅ-]+", keywords):
        raise ValueError()
    if "code" in data:
        source = importer.verified(data["code"], data.get("digest"))
    else:
        ticket_id = number(data.get("id"))
        revision = number(data.get("revision"))
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT revision FROM tickets WHERE id=? AND state='Ratkaistu'",
            (ticket_id,),
        ).fetchone()
        if not row or row[0] != revision:
            db.rollback()
            raise Conflict()
        source = "Paikallinen ratkaisu"
    key = "OH-" + secrets.token_hex(5)
    with db:
        db.execute(
            "INSERT INTO cards(id,title,keywords,solution,source,expires) VALUES(?,?,?,?,?,date('now','+180 days'))",
            (key, title.strip(), keywords.casefold(), solution.strip(), source),
        )
    return dict(id=key)
