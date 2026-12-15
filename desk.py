"""Staff-only workspace queries and ticket history in the encrypted database."""

import re
from privacy import protect
from workflow import Conflict, number

ASSET_STATES = ("Käytössä", "Huollossa", "Varalla", "Poistettu")
ROUTES = {"/desk", "/case", "/asset"}


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS devices(
        tag TEXT PRIMARY KEY, model TEXT NOT NULL, location TEXT NOT NULL,
        status TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1)""")
    db.execute("""CREATE TABLE IF NOT EXISTS ticket_events(
        id INTEGER PRIMARY KEY, ticket INTEGER NOT NULL REFERENCES tickets(id),
        created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, actor TEXT NOT NULL,
        action TEXT NOT NULL, note TEXT NOT NULL)""")
    db.execute("CREATE INDEX IF NOT EXISTS by_ticket ON ticket_events(ticket,id)")
    cols = {r[1] for r in db.execute("PRAGMA table_info(tickets)")}
    if "assigned" not in cols:
        db.execute("ALTER TABLE tickets ADD COLUMN assigned TEXT NOT NULL DEFAULT ''")
    if "device" not in cols:
        db.execute("ALTER TABLE tickets ADD COLUMN device TEXT NOT NULL DEFAULT ''")


def clean(value, limit, required=False):
    if (
        not isinstance(value, str)
        or len(value) > limit
        or (required and not value.strip())
    ):
        raise ValueError()
    return protect(value.strip())


def record(db, key, actor, action, note=""):
    db.execute(
        "INSERT INTO ticket_events(ticket,actor,action,note) VALUES(?,?,?,?)",
        (key, actor or "järjestelmä", action, note),
    )


def update(db, key, actor, data, revision, priority, state):
    # The caller owns the transaction, including the optimistic revision check.
    old = db.execute(
        "SELECT assigned,device,priority,state FROM tickets WHERE id=? AND revision=?",
        (key, revision),
    ).fetchone()
    if not old:
        raise Conflict()
    assigned = data.get("assigned", old[0])
    device = data.get("device", old[1])
    if not isinstance(assigned, str) or not isinstance(device, str):
        raise ValueError()
    if (
        assigned
        and assigned != old[0]
        and not db.execute(
            "SELECT 1 FROM accounts WHERE enabled=1 AND role IN ('admin','support') AND username=?",
            (assigned,),
        ).fetchone()
    ):
        raise ValueError()
    if (
        device
        and device != old[1]
        and not db.execute(
            "SELECT 1 FROM devices WHERE tag=? AND status!='Poistettu'", (device,)
        ).fetchone()
    ):
        raise ValueError()
    note = clean(data.get("note", ""), 1200)
    changes = []
    for label, before, after in zip(
        ("Vastuu", "Laite", "Prioriteetti", "Tila"),
        old,
        (assigned, device, priority, state),
    ):
        if before != after:
            changes.append(f"{label} {before or '–'} → {after or '–'}")
    db.execute(
        "UPDATE tickets SET assigned=?,device=? WHERE id=?", (assigned, device, key)
    )
    record(
        db,
        key,
        actor,
        " · ".join(changes)
        or ("Sisäinen muistiinpano" if note else "Tietoja muokattu"),
        note,
    )


def rows(db, sql, params=()):
    cursor = db.execute(sql, params)
    keys = [col[0] for col in cursor.description]
    return [dict(zip(keys, row)) for row in cursor]


def process(db, path, data, actor):
    if path == "/desk":
        tickets = rows(
            db,
            """SELECT id,created_at,substr(issue,1,120) AS issue,priority,state,
                       resolved_at,assigned,device FROM tickets ORDER BY id DESC""",
        )
        return dict(
            tickets=tickets,
            devices=rows(db, "SELECT * FROM devices ORDER BY tag"),
            staff=[
                r[0]
                for r in db.execute(
                    "SELECT username FROM accounts WHERE enabled=1 AND role IN ('admin','support') ORDER BY username"
                )
            ],
            me=actor,
        )
    if path == "/case":
        key = number(data.get("id"))
        ticket = rows(
            db,
            """SELECT id,created_at,issue,impact,attempted,priority,state,resolution,
                         resolved_at,assigned,device,revision FROM tickets WHERE id=?""",
            (key,),
        )
        if not ticket:
            raise Conflict()
        return dict(
            **ticket[0],
            events=rows(
                db,
                "SELECT created,actor,action,note FROM ticket_events WHERE ticket=? ORDER BY id DESC",
                (key,),
            ),
        )
    if path != "/asset" or data.get("confirmed") is not True:
        raise ValueError()
    tag = data.get("tag")
    if not isinstance(tag, str) or not re.fullmatch("[A-Z0-9][A-Z0-9-]{1,23}", tag):
        raise ValueError()
    model = clean(data.get("model"), 100, True)
    location = clean(data.get("location"), 80, True)
    status = data.get("status")
    if status not in ASSET_STATES:
        raise ValueError()
    with db:
        if "revision" in data:
            changed = db.execute(
                "UPDATE devices SET model=?,location=?,status=?,revision=revision+1 WHERE tag=? AND revision=?",
                (model, location, status, tag, number(data["revision"])),
            )
        else:
            changed = db.execute(
                "INSERT OR IGNORE INTO devices(model,location,status,tag) VALUES(?,?,?,?)",
                (model, location, status, tag),
            )
        if not changed.rowcount:
            raise Conflict()
    return dict(tag=tag)
