"""One current notice per service. No ticket content or free-text broadcast."""

from workflow import Conflict

SERVICES = (
    "VPN",
    "Wi-Fi",
    "Teams",
    "Outlook",
    "SharePoint",
    "OneDrive",
    "Microsoft 365",
    "Microsoft Entra",
    "Intune",
    "Tulostus",
)
STATES = ("Tutkitaan", "Korjaus käynnissä", "Seurannassa")


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS incidents(
       service TEXT PRIMARY KEY,phase TEXT NOT NULL,until_at TEXT NOT NULL,revision INTEGER NOT NULL)""")


def current(db):
    rows = db.execute("""SELECT service,phase,until_at,revision FROM incidents
       WHERE until_at>CURRENT_TIMESTAMP AND phase!='' ORDER BY service""").fetchall()
    return dict(items=rows)


def change(db, data):
    if (
        set(data) != {"confirmed", "service", "phase", "hours", "revision"}
        or data["confirmed"] is not True
    ):
        raise ValueError()
    service, phase, hours, revision = (
        data[k] for k in ("service", "phase", "hours", "revision")
    )
    if (
        service not in SERVICES
        or phase not in (*STATES, "")
        or type(hours) is not int
        or hours not in (1, 4, 8)
        or type(revision) is not int
        or not 0 <= revision < 2**63 - 1
    ):
        raise ValueError()
    with db:
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT revision,phase!='' AND until_at>CURRENT_TIMESTAMP FROM incidents WHERE service=?",
            (service,),
        ).fetchone()
        active = row and row[1]
        if revision != (row[0] if active else 0) or (not active and not phase):
            raise Conflict()
        db.execute(
            """INSERT INTO incidents VALUES(?,?,datetime('now',?),1)
           ON CONFLICT(service) DO UPDATE SET phase=excluded.phase,until_at=excluded.until_at,revision=revision+1""",
            (service, phase, f"+{hours} hours"),
        )
    return current(db)
