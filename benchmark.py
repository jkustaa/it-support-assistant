"""Reproducible offline, synthetic first-result and latency checks."""

from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from time import perf_counter_ns

import app
import support

ROOT = Path(__file__).parent


def cases():
    data = (ROOT / "checks/validation.tsv").read_bytes().replace(b"\r\n", b"\n")
    if (
        hashlib.sha256(data).hexdigest()
        != "8f32e2ac43bcce82d72bcd84e5467b89fdfa15307ee70eac6622dbd51f138c4c"
    ):
        raise ValueError("Unexpected validation set")
    return [line.split("\t") for line in data.decode().splitlines()]


def run():
    old = [
        line.split("\t")[1]
        for line in (ROOT / "arviointi.tsv").read_text().splitlines()
    ]
    validation = cases()
    correct = wrong = 0
    elapsed = []
    with closing(sqlite3.connect(":memory:")) as db:
        support.initialize(db)
        for expected, query in validation:
            hits = app.chat(db, [query], keyword_only=True)["sources"]
            best = hits[0][0] if hits else "-"
            correct += best == expected
            wrong += best != "-" and best != expected
        for _ in range(10):
            for query in old:
                start = perf_counter_ns()
                app.chat(db, [query], keyword_only=True)
                elapsed.append((perf_counter_ns() - start) / 1e6)
    elapsed.sort()
    p95 = elapsed[int(len(elapsed) * 0.95)]
    result = dict(
        total=len(validation),
        correct=correct,
        wrong=wrong,
        missed=len(validation) - correct - wrong,
        samples=len(elapsed),
        p50_ms=round(elapsed[len(elapsed) // 2], 3),
        p95_ms=round(p95, 3),
        passed=correct >= 30 and wrong == 0 and p95 < 10,
    )
    print(json.dumps(result))
    return result["passed"]


if __name__ == "__main__":
    raise SystemExit(not run())
