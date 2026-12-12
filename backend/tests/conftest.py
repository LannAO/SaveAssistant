from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from save_assistant.api.app import create_app
from save_assistant.core.config import AnalyticsDefaults, Settings
from save_assistant.core.db import make_engine, make_session_factory, run_migrations
from save_assistant.persistence.models import Save

# Small thresholds so abstract token tables of a few rows exercise every branch.
TEST_ANALYTICS = AnalyticsDefaults(
    reliability_low_below_minutes=10, reliability_high_from_minutes=100,
    min_percentile_pool=2, contract_watch_days=365, contract_urgent_days=30,
)


@pytest.fixture
def db_url(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def session(db_url):
    engine = make_engine(db_url)
    run_migrations(engine)
    factory = make_session_factory(engine)
    s = factory()
    yield s
    s.close()
    engine.dispose()


@pytest.fixture
def cfg():
    return TEST_ANALYTICS


@pytest.fixture
def save(session):
    s = Save(name="save-a")
    session.add(s)
    session.flush()
    return s


@pytest.fixture
def other_save(session):
    s = Save(name="save-b")
    session.add(s)
    session.flush()
    return s


def make_client(db_url, provider=None):
    settings = Settings(database_url=db_url, analytics=TEST_ANALYTICS)
    return TestClient(create_app(settings, provider=provider))


@pytest.fixture
def client(db_url):
    with make_client(db_url) as c:
        yield c
