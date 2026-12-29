"""Tests use their own databases ("repair_test"), so the demo data is never touched."""
import os

import psycopg
import pytest

DEMO_POSTGRES = "postgresql://repair:localdev@127.0.0.1:5433/repair"
os.environ["POSTGRES_URL"] = DEMO_POSTGRES + "_test"
os.environ["MONGO_DATABASE"] = "repair_test"
os.environ["LANGSMITH_TRACING"] = "false"

with psycopg.connect(DEMO_POSTGRES, autocommit=True) as conn:
    if not conn.execute("SELECT 1 FROM pg_database WHERE datname = 'repair_test'").fetchone():
        conn.execute("CREATE DATABASE repair_test")

from app import mongo, postgres  # noqa: E402  (must come after the settings above)


@pytest.fixture(autouse=True)
def fresh_data():
    postgres.reset()
    mongo.reset()


@pytest.fixture
def visits():
    return {visit["visit_id"]: visit for visit in postgres.get_tomorrow_visits()}
