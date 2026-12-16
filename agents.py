"""Bounded local tasks. No network, model calls or database writes."""

from collections import Counter
from datetime import datetime, timezone

from workflow import STATES, TARGETS, timing

from privacy import protect


def triage(text):
    text = text.casefold()
    for category, terms in [
        (
            "Tietoturva",
            ("kalastelu", "epäilyttävä", "phishing", "tietomurto", "haittaohjelma"),
        ),
        ("Verkkoyhteys", ("verkko", "vpn", "wifi", "wi-fi", "wlan")),
        ("Käyttöoikeus", ("tunnus", "kirjautu", "salasana", "oikeus")),
        ("Laite", ("näyttö", "kamera", "tulost", "mikrofoni", "hiiri")),
        ("Sovellus", ("sähköposti", "outlook", "teams", "selain")),
    ]:
        if any(term in text for term in terms):
            break
    else:
        category = "Muu"
    if any(
        w in text
        for w in ("koko yritys", "koko toimipiste", "kaikki käyttäjät", "tietomurto")
    ):
        return category, "P1", "Laaja vaikutus tai mahdollinen tietomurto"
    if category == "Tietoturva" or any(
        w in text for w in ("tiimi", "työ estyy", "ei voi työskennellä")
    ):
        return category, "P2", "Tietoturvahavainto tai työn este"
    if "kiireetön" in text:
        return category, "P4", "Kiireetön pyyntö"
    return category, "P3", "Oletus, tarkista työn vaikutus"


def document(data):
    fields = [
        protect(data.get(k, "")).strip()
        for k in ("issue", "impact", "attempted", "resolution")
    ]
    if not fields[0]:
        raise ValueError()
    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > 8:
        raise ValueError()
    for message in history:
        safe = protect(message).strip()
        for index, prefix in ((1, "vaikutus:"), (2, "kokeiltu:"), (2, "kokeilin ")):
            if not fields[index] and safe.casefold().startswith(prefix):
                fields[index] = safe[len(prefix) :].strip()
    category, priority, reason = triage(" ".join(fields[:2]))
    summary = "\n".join(
        f"{label} – {value or 'Ei kirjattu'}"
        for label, value in zip(("Ongelma", "Vaikutus", "Kokeiltu", "Ratkaisu"), fields)
    )
    return dict(
        fields=fields,
        category=category,
        priority=priority,
        reason=reason,
        summary=summary,
    )


def statistics(db):
    states = Counter(dict.fromkeys(STATES, 0))
    levels = Counter(dict.fromkeys(TARGETS, 0))
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    durations = []
    late = met = 0
    for created, level, state, closed in db.execute(
        "SELECT created_at,priority,state,resolved_at FROM tickets"
    ):
        states[state] += 1
        levels[level] += 1
        _, over = timing(created, level, closed, now)
        if closed:
            durations.append(
                (
                    datetime.fromisoformat(closed) - datetime.fromisoformat(created)
                ).total_seconds()
            )
            met += int(not over)
        else:
            late += int(over)
    n = len(durations)
    return dict(
        states=states,
        levels=levels,
        late=late,
        percent=round(100 * met / n, 1) if n else None,
        hours=round(sum(durations) / 3600 / n, 1) if n else None,
    )


def clusters(db):
    """Group recent open requests by service without retaining message text."""
    services = {
        "VPN": ("vpn", "etäyhte", "etayhte", "etäverk"),
        "Teams": ("teams",),
        "Sähköposti": ("outlook", "sähköpost", "sahkopost"),
        "Langaton verkko": ("wi-fi", "wifi", "wlan", "langaton verk"),
        "Tulostus": ("tulost", "printter"),
        "OneDrive": ("onedrive",),
    }
    groups = {service: [] for service in services}
    rows = db.execute("""
        SELECT id, owner, issue FROM
          (SELECT id, owner, issue, state, created_at FROM tickets ORDER BY id DESC LIMIT 500)
        WHERE datetime(created_at) BETWEEN datetime('now','-30 minutes') AND datetime('now')
          AND state != 'Ratkaistu' AND owner IS NOT NULL AND owner != ''
        ORDER BY id DESC
    """)
    for number, owner, issue in rows:
        text = issue.casefold()
        matches = [s for s, terms in services.items() if any(t in text for t in terms)]
        if len(matches) == 1:
            groups[matches[0]].append((number, owner))
    alerts = []
    for service, cases in groups.items():
        users = len({owner for _, owner in cases})
        if users >= 3:
            alerts.append(
                dict(
                    service=service,
                    users=users,
                    count=len(cases),
                    ids=[n for n, _ in cases[:5]],
                )
            )
    return sorted(alerts, key=lambda a: -a["users"])
