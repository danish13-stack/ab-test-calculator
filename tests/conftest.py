import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def stats_fn():
    """Return a function from stats.py, or skip the test if it isn't written yet.

    Lets you implement stats.py one function at a time: anything missing or
    still raising NotImplementedError shows up as SKIPPED, not FAILED.
    """
    stats = pytest.importorskip("stats", reason="stats.py not created yet")

    def get(name):
        fn = getattr(stats, name, None)
        if fn is None:
            pytest.skip(f"stats.{name} not written yet")

        def wrapper(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except NotImplementedError:
                pytest.skip(f"stats.{name} raises NotImplementedError")

        return wrapper

    return get
