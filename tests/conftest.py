import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from src.simulation import Context

@pytest.fixture(scope="session")
def ctx():
    return Context()
