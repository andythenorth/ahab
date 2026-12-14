"""Attach explicit purpose markers without changing historical test identities."""
from pathlib import Path
import pytest
from tests.suite_selection import SUITES, memberships

ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config):
    for name, description in SUITES.items():
        config.addinivalue_line('markers', f'{name}: {description}')


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    # Run before pytest's -m filter, including when running a targeted file.
    for item in items:
        nodeid = item.path.relative_to(ROOT).as_posix() + '::' + item.nodeid.split('::', 1)[1]
        try:
            tags = memberships(nodeid)
        except ValueError as exc:
            raise pytest.UsageError(str(exc)) from exc
        for tag in tags:
            item.add_marker(tag)
