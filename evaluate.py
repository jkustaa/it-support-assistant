"""Small reproducible retrieval benchmark. Uses synthetic questions only."""

import argparse
import json
from pathlib import Path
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
    ("Muut ei kuule mua", "KB-003"),
    ("Tulostn ei toimi", "KB-001"),
    ("En pääse kirjautumaan", "KB-011"),
    ("Epäilyttävä viesti Outlookissa", "KB-013"),
    ("VPN ei yhdistä", "KB-005"),
    ("Kamerra ei näy", "KB-007"),
    ("Sähköpostini ei päivity", "KB-006"),
    ("Kahvinkeitin vuotaa", None),
    ("Mitä tänään on lounaaksi?", None),
    ("Paperille ei tule mitään", "KB-001"),
    ("Koneen tallennuskapasiteetti on käytetty loppuun", "KB-010"),
    ("En näe itseäni videopalaverissa", "KB-007"),
    ("Läppärin osoitin ei liiku", "KB-017"),
    ("Milloin bussi saapuu?", None),
]


# Separate transfer examples. Keep these out of the keyword tuning set.
TRANSFER = [
    ("Neukkarissa muut eivät kuule ääntäni", "KB-003"),
    ("Ruudulle tulee ilmoitus ettei levyllä ole tilaa", "KB-010"),
    ("Kotona en saa yhteyttä firman etäverkkoon", "KB-005"),
    ("Paljonko minulla on lomapäiviä jäljellä?", None),
]


def run(offline, cases=CASES, *, gate=False):
    correct = wrong = missed = errors = 0
    elapsed = 0
    with closing(sqlite3.connect(":memory:")) as db:
        support.initialize(db)
        for query, expected in cases:
            start = perf_counter()
            result = app.chat(db, [query], keyword_only=offline)
            duration = perf_counter() - start
            elapsed += duration
            found = result["sources"][0][0] if result["sources"] else None
            if result["method"] in ("error", "busy"):
                errors += 1
                status = "VIRHE"
            elif found == expected:
                correct += 1
                status = "OK"
            elif found:
                wrong += 1
                status = "VÄÄRÄ"
            else:
                missed += 1
                status = "PUUTTUU"
            if gate:
                continue
            print(
                f"{status} {duration:.3f}s {found or '–'} / {expected or '–'} · {query}",
                flush=True,
            )
    if gate:
        passed = len(cases) == 106 and correct >= 105 and wrong == 0 and errors == 0
        print(
            json.dumps(
                dict(
                    total=len(cases),
                    correct=correct,
                    wrong=wrong,
                    missed=missed,
                    errors=errors,
                    passed=passed,
                )
            )
        )
        return passed
    print(
        f"Oikein {correct}/{len(cases)}, väärä ohje {wrong}, puuttuva {missed}, palveluvirheitä {errors}, yhteensä {elapsed:.2f} s"
    )
    return correct == len(cases)


def check_strands():
    """Positive control for the actual local models. Bypass only keyword matching."""
    from unittest.mock import patch

    with closing(sqlite3.connect(":memory:")) as db:
        support.initialize(db)
        row = next(r for r in app.library.rows(db) if r[0] == "KB-001")
        with (
            patch.dict("os.environ", {"SUPPORT_STRANDS": "1"}),
            patch("support.search", return_value=[]),
        ):
            result = app.chat(db, [" ".join(row[1:])], keyword_only=False)
        passed = (
            result["method"] == "semantic"
            and result["steps"] == ["privacy", "search", "strands", "embed", "review"]
            and [r[0] for r in result["sources"]] == ["KB-001"]
        )
        print(
            json.dumps(
                dict(
                    passed=passed,
                    steps=result["steps"],
                    counts=app.diagnostics()["counts"],
                )
            )
        )
        return passed


def model_audit():
    """Exercise retrieval and relevance decisions independently of keyword lookup."""
    from unittest.mock import patch
    from collections import Counter
    import performance

    totals = Counter(correct=0, wrong=0, missed=0, errors=0)
    outcomes = Counter()
    with (
        closing(sqlite3.connect(":memory:")) as db,
        patch("support.search", return_value=[]),
        patch("finnish.clarify", return_value=None),
    ):
        support.initialize(db)
        for query, expected in TRANSFER:
            result = app.chat(db, [query], keyword_only=False)
            method = result["method"]
            outcomes[method] += 1
            actual = result["sources"][0][0] if result["sources"] else None
            if method in {"error", "busy"}:
                totals["errors"] += 1
            elif actual == expected:
                totals["correct"] += 1
            elif actual:
                totals["wrong"] += 1
            else:
                totals["missed"] += 1
    passed = totals["correct"] == len(TRANSFER)
    print(
        json.dumps(
            dict(
                total=len(TRANSFER),
                **totals,
                outcomes=outcomes,
                stages=performance.snapshot(),
                passed=passed,
            )
        )
    )
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Measure keyword lookup without model calls",
    )
    parser.add_argument(
        "--transfer", action="store_true", help="Run separate paraphrases"
    )
    parser.add_argument(
        "--audit", action="store_true", help="Run separate Finnish evaluation set"
    )
    parser.add_argument(
        "--gate",
        action="store_true",
        help="Run the fixed offline quality gate and emit JSON",
    )
    parser.add_argument(
        "--strands-check",
        action="store_true",
        help="Run both real local models on a synthetic positive control",
    )
    parser.add_argument(
        "--model-audit",
        action="store_true",
        help="Measure the real semantic path on fixed synthetic paraphrases",
    )
    args = parser.parse_args()
    if args.model_audit:
        if sum(vars(args).values()) != 1:
            parser.error("--model-audit must be used alone")
        raise SystemExit(not model_audit())
    if args.strands_check:
        if args.offline or args.gate or args.audit or args.transfer:
            parser.error("--strands-check must be used alone")
        raise SystemExit(not check_strands())
    if args.audit or args.gate:
        cases = [
            (q, None if k == "-" else k)
            for k, q in (
                s.split("\t")
                for s in Path(__file__)
                .with_name("arviointi.tsv")
                .read_text()
                .splitlines()
            )
        ]
        raise SystemExit(not run(args.offline or args.gate, cases, gate=args.gate))
    raise SystemExit(not run(args.offline, TRANSFER if args.transfer else CASES))
