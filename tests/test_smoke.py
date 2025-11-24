"""Smoke tests to verify the test harness works."""

import app


def test_smoke():
    """Simple smoke test to verify imports and test harness."""
    assert app.__version__ == "0.0.1"
    assert True

