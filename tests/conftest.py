"""Gemeinsame Fixtures: die Mini-Instanz aus zwei Linien, an der die Rechnung von Hand geprüft wird, und die vorgerechnete Tabelle."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import wtb_beobachtung as B  # noqa: E402


@pytest.fixture(scope="session")
def tabelle():
    return B.lade_tabelle()


@pytest.fixture
def mini():
    """Zwei Linien: Fahrpreise 4 und 2, Strafe 2, Folgeschaden 0,5, ein Team."""
    return (4, 2), 2, 0.5
