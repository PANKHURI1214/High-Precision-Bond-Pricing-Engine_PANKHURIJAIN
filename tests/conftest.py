from datetime import date
from pathlib import Path

import pytest

from bond_engine import Bond

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def root():
    return ROOT


@pytest.fixture
def par_bond():
    return Bond("PAR", date(2025, 1, 15), date(2030, 1, 15), 0.05, 2, "ACT/ACT_ICMA")
