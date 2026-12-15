"""Reproducible small smoke test with real local models and synthetic data."""

import sqlite3
from contextlib import closing
from time import perf_counter

import app
import support

CASES = [
    ("Tulostin ei tulosta", "KB-001"),
    ("Ulkoisen näytön kuva puuttuu", "KB-002"),
    ("Langattomaan verkkoon yhdistäminen epäonnistuu", "KB-004"),
    ("Kokouksessa muut eivät kuule minua", "KB-003"),
    ("Sähköpostini ei päivity", "KB-006"),
    ("Kahvinkeitin vuotaa", None),
]

if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as db:
        support.initialize(db)
        failures = 0
        for query, expected in CASES:
            start = perf_counter()
            result = app.chat(db, [query])
            found = result["sources"][0][0] if result["sources"] else None
            ok = found == expected and "Ollama" not in result["answer"]
            failures += not ok
            print(
                f"{'OK' if ok else 'FAIL'} {perf_counter() - start:.3f}s {found} {query}",
                flush=True,
            )
        raise SystemExit(bool(failures))
