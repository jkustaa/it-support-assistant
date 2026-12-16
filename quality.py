"""Opt-in article ratings and controlled maintenance of the local store."""

from threading import Lock
from hashlib import sha256
from time import monotonic
from secrets import token_urlsafe
import re
from workflow import Conflict


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS usage_counts(
      day TEXT PRIMARY KEY,hit INTEGER NOT NULL,miss INTEGER NOT NULL,handoff INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS method_ratings(
       day TEXT NOT NULL, method TEXT NOT NULL, yes INTEGER NOT NULL,no INTEGER NOT NULL,
       PRIMARY KEY(day,method))""")
    db.execute("""CREATE TABLE IF NOT EXISTS ratings(
       day TEXT NOT NULL,article TEXT NOT NULL,yes INTEGER NOT NULL,no INTEGER NOT NULL,
       PRIMARY KEY(day,article))""")
    db.execute("""CREATE TABLE IF NOT EXISTS vocabulary(
       word TEXT PRIMARY KEY,article TEXT NOT NULL)""")
    db.execute("CREATE TABLE IF NOT EXISTS retired (highest INTEGER NOT NULL)")
    db.execute("INSERT INTO retired SELECT 0 WHERE NOT EXISTS(SELECT 1 FROM retired)")
    if "expires" not in {r[1] for r in db.execute("PRAGMA table_info(cards)")}:
        db.execute("ALTER TABLE cards ADD COLUMN expires TEXT")
        db.execute("UPDATE cards SET expires=date('now','+180 days')")


class Ballots:
    """Short-lived receipts, tied to the authenticated session, never written to disk."""

    def __init__(self):
        self.items = {}
        self.lock = Lock()

    def issue(self, session, sources, method="keyword"):
        now = monotonic()
        result = {}
        with self.lock:
            while self.items and (
                len(self.items) > 2000 or next(iter(self.items.values()))[0] <= now
            ):
                del self.items[next(iter(self.items))]
            for key, _, _ in sources[:10]:
                token = token_urlsafe(24)
                self.items[token] = (
                    now + 900,
                    sha256(session.encode()).digest(),
                    key,
                    method,
                )
                result[key] = token
        return result

    def vote(self, db, session, data):
        if (
            set(data) != {"receipt", "helpful"}
            or type(data["helpful"]) is not bool
            or not isinstance(data["receipt"], str)
        ):
            raise ValueError()
        token = data["receipt"]
        with self.lock:
            item = self.items.get(token)
            if (
                not item
                or item[1] != sha256(session.encode()).digest()
                or item[0] <= monotonic()
            ):
                raise Conflict()
            del self.items[token]
        helpful = int(data["helpful"])
        with db:
            db.execute(
                """INSERT INTO ratings VALUES(date('now'),?,?,?)
               ON CONFLICT(day,article) DO UPDATE SET yes=yes+excluded.yes,no=no+excluded.no""",
                (item[2], helpful, 1 - helpful),
            )
            db.execute(
                """INSERT INTO method_ratings VALUES(date('now'),?,?,?)
               ON CONFLICT(day,method) DO UPDATE SET yes=yes+excluded.yes,no=no+excluded.no""",
                (item[3], helpful, 1 - helpful),
            )
        return {}


def by_method(db):
    return db.execute("""SELECT method,SUM(yes),SUM(no) FROM method_ratings
       WHERE day>=date('now','-89 days') GROUP BY method ORDER BY method""").fetchall()


def count_reply(db, result):
    hit = int(bool(result["sources"]))
    handoff = int(bool(result.get("handoff")))
    with db:
        db.execute(
            """INSERT INTO usage_counts VALUES(date('now'),?,?,?)
         ON CONFLICT(day) DO UPDATE SET hit=hit+excluded.hit,miss=miss+excluded.miss,handoff=handoff+excluded.handoff""",
            (hit, 1 - hit - handoff, handoff),
        )


def usage(db):
    return db.execute("""SELECT coalesce(sum(hit),0),coalesce(sum(miss),0),coalesce(sum(handoff),0)
       FROM usage_counts WHERE day>=date('now','-89 days')""").fetchone()


def summary(db):
    return db.execute("""SELECT article,SUM(yes),SUM(no) FROM ratings
       WHERE day>=date('now','-89 days') GROUP BY article ORDER BY SUM(no) DESC,article""").fetchall()


def configure(db, data):
    if data.get("confirmed") is not True:
        raise ValueError()
    key = data.get("article")
    word = data.get("word")
    with db:
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        if "days" in data:
            days = data["days"]
            if type(days) is not int or days not in (0, 30, 90, 180, 365):
                raise ValueError()
            if not db.execute(
                "UPDATE cards SET expires=date('now',?) WHERE id=?",
                (f"+{days} days", key),
            ).rowcount:
                raise Conflict()
        else:
            if not isinstance(word, str) or not re.fullmatch("[a-zåäö]{4,32}", word):
                raise ValueError()
            if data.get("remove") is True:
                if not db.execute(
                    "DELETE FROM vocabulary WHERE word=? AND article=?", (word, key)
                ).rowcount:
                    raise Conflict()
            else:
                import support

                if word in support.ALIASES or support.search(db, word):
                    raise Conflict()
                if not db.execute(
                    """SELECT id FROM articles WHERE id=? UNION ALL
                   SELECT id FROM cards WHERE id=? AND expires>date('now')""",
                    (key, key),
                ).fetchone():
                    raise Conflict()
                if not db.execute(
                    "INSERT OR IGNORE INTO vocabulary VALUES(?,?)", (word, key)
                ).rowcount:
                    raise Conflict()
    return {}


def retention(db, days, apply=False):
    """Only retire closed tickets after both resolution and last activity age out."""
    if type(days) is not int or not 30 <= days <= 3650:
        raise ValueError()
    with db:
        if apply and not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        cutoff = db.execute("SELECT datetime('now',?)", (f"-{days} days",)).fetchone()[
            0
        ]
        rows = db.execute(
            """SELECT id FROM tickets WHERE state='Ratkaistu'
          AND datetime(resolved_at)<? AND NOT EXISTS (
          SELECT 1 FROM ticket_events WHERE ticket=tickets.id AND created>=?)""",
            (cutoff, cutoff),
        ).fetchall()
        if apply and rows:
            db.execute("UPDATE retired SET highest=max(highest,?)", (max(rows)[0],))
            db.executemany("DELETE FROM ticket_events WHERE ticket=?", rows)
            db.executemany("DELETE FROM tickets WHERE id=?", rows)
        return len(rows)


def after_backup(db, setting):
    with db:
        db.execute("DELETE FROM usage_counts WHERE day<date('now','-89 days')")
        db.execute("DELETE FROM method_ratings WHERE day<date('now','-89 days')")
        db.execute("DELETE FROM ratings WHERE day<date('now','-89 days')")
    if setting:
        return retention(db, int(setting), apply=True)
    return 0
