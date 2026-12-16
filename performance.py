"""Process-local aggregate stage metrics. No input, output or identity labels."""

from collections import Counter
from contextvars import ContextVar
from functools import wraps
from threading import Lock
from time import perf_counter_ns

_lock = Lock()
_current = ContextVar("metrics", default=None)
_totals = {}


def model_call():
    counts = _current.get()
    if counts is not None:
        counts["models"] += 1


def measure(stage):
    def decorate(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            local = Counter(runs=1, errors=0, models=0)
            token = _current.set(local)
            start = perf_counter_ns()
            try:
                return fn(*args, **kwargs)
            except Exception:
                local["errors"] = 1
                raise
            finally:
                local["us"] = (perf_counter_ns() - start) // 1000
                _current.reset(token)
                with _lock:
                    _totals.setdefault(stage, Counter()).update(local)

        return run

    return decorate


def snapshot():
    with _lock:
        return {key: dict(value) for key, value in _totals.items()}
