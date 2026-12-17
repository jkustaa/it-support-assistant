"""Ticket lifecycle and calendar-hour resolution targets in UTC."""

from privacy import protect
from datetime import datetime, timedelta, timezone

TARGETS = {"P1": 4, "P2": 12, "P3": 48, "P4": 120}
STATES = ("Uusi", "Työn alla", "Odottaa", "Ratkaistu")
EMPTY = ("", "", "", "P3", "Uusi", "")


class Conflict(Exception):
    pass


def number(value):
    if type(value) is not int or not 1 <= value < 2**63:
        raise ValueError()
    return value


def migrate(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(tickets)")}
    for name, declaration in (
        ("owner", "TEXT"),
        ("revision", "INTEGER NOT NULL DEFAULT 1"),
        ("priority", "TEXT NOT NULL DEFAULT 'P3'"),
        ("state", "TEXT NOT NULL DEFAULT 'Uusi'"),
        ("resolution", "TEXT NOT NULL DEFAULT ''"),
        ("resolved_at", "TEXT"),
    ):
        if name not in columns:
            db.execute(f"ALTER TABLE tickets ADD COLUMN {name} {declaration}")


def timing(created, priority, resolved, now):
    deadline = datetime.fromisoformat(created) + timedelta(hours=TARGETS[priority])
    end = datetime.fromisoformat(resolved) if resolved else now
    return deadline, end > deadline


def sla(created, priority, resolved, now):
    deadline, late = timing(created, priority, resolved, now)
    if resolved:
        label = "Myöhässä" if late else "Ajallaan"
    else:
        label = "Ylittynyt" if late else "Määräaika"
    return f"{label} · {deadline:%d.%m.%Y %H:%M} UTC"


def listing(db, data, scope=None, *, report=False):
    limit = 200 if report else 20
    before = number(data.get("before", 2**63 - 1))
    state = data.get("state", "")
    priority = data.get("priority", "")
    query = data.get("query", "")
    if (
        state not in ("", *STATES)
        or priority not in ("", *TARGETS)
        or not isinstance(query, str)
        or len(query) > 100
    ):
        raise ValueError()
    db.create_function("fold", 1, str.casefold)
    rows = db.execute(
        """
        SELECT id,created_at,substr(issue,1,?),priority,state,resolved_at,
               substr(resolution,1,?)
        FROM tickets WHERE id < ? AND (? IS NULL OR owner=?) AND (?='' OR state=?) AND (?='' OR priority=?)
        AND (?='' OR instr(fold(issue),?) OR instr(fold(resolution),?))
        ORDER BY id DESC LIMIT ?""",
        (
            2000 if report else 100,
            2000 if report else 160,
            before,
            scope,
            scope,
            state,
            state,
            priority,
            priority,
            query,
            query.casefold(),
            query.casefold(),
            limit + 1,
        ),
    ).fetchall()
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    items = [(*row, sla(row[1], row[3], row[5], now)) for row in rows[:limit]]
    if report:
        return dict(items=items, more=len(rows) > limit)
    totals = dict(active=0, overdue=0, resolved=0, ontime=0)
    for created, level, closed in db.execute(
        "SELECT created_at,priority,resolved_at FROM tickets WHERE ? IS NULL OR owner=?",
        (scope, scope),
    ):
        _, late = timing(created, level, closed, now)
        if closed:
            totals["resolved"] += 1
            totals["ontime"] += int(not late)
        else:
            totals["active"] += 1
            totals["overdue"] += int(late)
    return dict(items=items, more=len(rows) > 20, totals=totals)


def process(db, path, data, owner=None, scope=None):
    import desk

    if path == "/tickets":
        return listing(db, data, scope)
    if path == "/ticket":
        row = db.execute(
            "SELECT issue,impact,attempted,priority,state,resolution,revision FROM tickets WHERE id=? AND (? IS NULL OR owner=?)",
            (number(data.get("id")), scope, scope),
        ).fetchone()
        if not row:
            raise Conflict()
        return dict(fields=row[:6], revision=row[6])
    if path not in ("/save", "/update") or data.get("confirmed") is not True:
        raise ValueError()
    fields = [data.get(k) for k in ("issue", "impact", "attempted")]
    priority = data.get("priority", "P3")
    state = data.get("state", "Uusi")
    solution = data.get("resolution", "")
    if not all(isinstance(s, str) and s.strip() and len(s) <= 2000 for s in fields):
        raise ValueError()
    if (
        priority not in tuple(TARGETS)
        or state not in STATES
        or not isinstance(solution, str)
        or len(solution) > 2000
    ):
        raise ValueError()
    if (state == "Ratkaistu") != bool(solution.strip()):
        raise ValueError()
    values = (
        *(protect(s.strip()) for s in fields),
        priority,
        state,
        protect(solution.strip()),
        state,
    )
    with db:
        if path == "/save":
            return dict(id=insert_ticket(db, owner, values))
        key = number(data.get("id"))
        revision = number(data.get("revision"))
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        desk.update(db, key, owner, data, revision, priority, state)
        changed = db.execute(
            """
            UPDATE tickets SET issue=?,impact=?,attempted=?,priority=?,state=?,resolution=?,
            resolved_at=CASE WHEN ?='Ratkaistu' THEN COALESCE(resolved_at,CURRENT_TIMESTAMP) END,
            revision=revision+1 WHERE id=? AND revision=?""",
            (*values, key, revision),
        )
        if not changed.rowcount:
            raise Conflict()
        return dict(id=key)


def insert_ticket(db, owner, values):
    """Insert a validated ticket and initial event in the caller’s transaction."""
    import desk

    key = db.execute(
        """
        INSERT INTO tickets(id,owner,issue,impact,attempted,priority,state,resolution,resolved_at)
        VALUES((SELECT max(highest,coalesce((SELECT max(id) FROM tickets),0))+1 FROM retired),?,?,?,?,?,?,?,CASE WHEN ?='Ratkaistu' THEN CURRENT_TIMESTAMP END)""",
        (owner, *values),
    ).lastrowid
    desk.record(db, key, owner, "Pyyntö luotu")
    return key
