import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def cfg():
    return yaml.safe_load((ROOT / "config" / "qadf.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def sut_client(monkeypatch):
    """결함을 켠/끈 SUT 를 같은 프로세스에서 TestClient 로."""
    from fastapi.testclient import TestClient

    import sut.app as app_mod

    def make(*faults):
        monkeypatch.setattr(app_mod, "FAULTS", set(faults))
        app_mod.reset_state()
        return TestClient(app_mod.app)
    return make


@pytest.fixture(scope="session")
def live_sut():
    from qadf.runner import SutServer

    with SutServer([]) as s:
        yield s
