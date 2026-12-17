"""Frozen first-turn comparison. Only public articles and synthetic inputs."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import app
import finnish
import library
import retrieval
import support

ROOT = Path(__file__).parent
OUTPUT = ROOT / "docs/results.js"
METHODS = ("keyword", "vector", "hybrid")


def cases():
    data = (ROOT / "checks/holdout.tsv").read_bytes().replace(b"\r\n", b"\n")
    if (
        hashlib.sha256(data).hexdigest()
        != "1d10807ee8f41065532f8097ba021cbc82533b5b240e3310c53b0ae6169e53d6"
    ):
        raise ValueError("Unexpected corpus")
    return [line.split("\t") for line in data.decode().splitlines()]


def outcome(expected, actual):
    if actual == "!":
        return "error"
    if actual == expected:
        return "correct"
    if actual == "-":
        return "unnecessary"
    if actual == "?":
        return "clarify"
    return "wrong"


def vector(rows, query):
    if finnish.clarify(query):
        return "?"
    v = retrieval.index_rows(rows, app.INDEX, app.measured_model, query)
    hits = retrieval.ranked(rows, app.INDEX, v, set())
    if hits[0][0] < 0.50 or hits[0][0] - hits[1][0] < 0.10:
        return "-"
    return hits[0][1][0]


def run(db, method, q):
    if method == "vector":
        return vector(library.rows(db), app.protect_history([q])[0])
    result = app.chat(db, [q], keyword_only=method == "keyword")
    if result["method"] in {"error", "busy"}:
        return "!"
    if result.get("choices"):
        return "?"
    return result["sources"][0][0] if result["sources"] else "-"


def main():
    os.environ.update(SUPPORT_CONTAINER="0", SUPPORT_STRANDS="0")
    records = [dict(expected=e, query=q) for e, q in cases()]
    with closing(sqlite3.connect(":memory:")) as db:
        support.initialize(db)
        if "--live" in sys.argv:
            for method in METHODS:
                if method == "vector":
                    retrieval.index_rows(
                        library.rows(db), app.INDEX, app.measured_model
                    )
                for i, row in enumerate(records):
                    start = time.perf_counter()
                    result = run(db, method, row["query"])
                    row[method] = [
                        result,
                        round((time.perf_counter() - start) * 1000, 3),
                    ]
                    print(method, i + 1, result, flush=True)
            data = (
                "const results = "
                + json.dumps(records, ensure_ascii=False, indent=2)
                + ";\n"
            )
            if "--write" in sys.argv:
                OUTPUT.write_text(data)
        else:
            saved = json.loads(
                OUTPUT.read_text()
                .removeprefix("const results = ")
                .strip()
                .removesuffix(";")
            )
            codes = {r[0] for r in library.rows(db)} | {"?", "-", "!"}
            for row, entry in zip(records, saved, strict=True):
                if (
                    any(entry[k] != v for k, v in row.items())
                    or run(db, "keyword", row["query"]) != entry["keyword"][0]
                ):
                    raise ValueError("Replay mismatch")
                for method in METHODS:
                    code, ms = entry[method]
                    if code not in codes or not 0 <= ms < 600000:
                        raise ValueError("Invalid measurement")
            records = saved
    from collections import Counter
    from statistics import median

    for m in METHODS:
        print(
            m,
            Counter(outcome(r["expected"], r[m][0]) for r in records),
            median(r[m][1] for r in records),
        )
        print(
            "expected handoffs", sum(r["expected"] == r[m][0] == "-" for r in records)
        )


if __name__ == "__main__":
    main()
