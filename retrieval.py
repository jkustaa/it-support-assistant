"""Small in-process index. Call only while holding the model lock."""

import math
import re

BATCH = 18


def vectors(request, texts, keep):
    values = request(
        "embed", model="qwen3-embedding:0.6b", input=texts, keep_alive=keep
    )["embeddings"]
    if not isinstance(values, list) or len(values) != len(texts):
        raise ValueError("Invalid embedding count")
    for vector in values:
        if (
            not isinstance(vector, list)
            or not vector
            or len(vector) > 8192
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in vector)
        ):
            raise ValueError("Invalid embedding")
        norm = math.hypot(*vector)
        if not 0.98 <= norm <= 1.02:
            raise ValueError("Expected unit vectors")
    if len({len(v) for v in values}) != 1:
        raise ValueError("Vector dimension mismatch")
    return values


def index_rows(rows, cache, request, query=None):
    """Batch missing guides, optionally embedding one query in the final batch."""
    for old in cache.keys() - set(rows):
        del cache[old]
    missing = [row for row in rows if row not in cache]
    for offset in range(0, len(missing) + 1, BATCH):
        batch = missing[offset : offset + BATCH]
        last = offset + BATCH >= len(missing)
        inputs = [" ".join(row[1:]) for row in batch]
        if last and query is not None:
            inputs.append(query)
        if not inputs:
            return None
        values = vectors(request, inputs, 0 if last else "15s")
        question = values.pop() if last and query is not None else None
        if cache and len(next(iter(cache.values()))) != len((values or [question])[0]):
            cache.clear()
            raise ValueError("Embedding model changed")
        cache.update(zip(batch, values, strict=True))
        if last:
            return question


def ranked(rows, cache, query_vector, terms):
    """Reward rare title/keyword overlap only for already viable vector matches."""
    scores = []
    frequencies = {}
    for row in rows:
        words = set(re.findall(r"\w+", row[1].casefold())) | set(row[2].split())
        shared = {
            word
            for word in words & terms
            if len(word) >= 4
            and word
            not in {"toimi", "toimii", "näytä", "yhteys", "puuttuu", "käytössä"}
        }
        for word in shared:
            frequencies[word] = frequencies.get(word, 0) + 1
        scores.append((math.sumprod(cache[row], query_vector), row, shared))

    def score(raw, shared):
        if raw < 0.50:
            return raw
        return raw + min(0.15, sum(0.12 / frequencies[w] for w in shared))

    return sorted(
        ((score(raw, shared), row) for raw, row, shared in scores), reverse=True
    )
