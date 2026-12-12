"""Shared fixtures — temporary DB seeded from generated CSVs."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from part_c import config
from part_c.app import create_app
from part_c.database import seed_database
from part_c.scripts.generate_data import generate


@pytest.fixture(scope="session")
def csv_ready() -> None:
    generate()


@pytest.fixture()
def db_path(tmp_path: Path, csv_ready) -> Path:
    path = tmp_path / "test.db"
    seed_database(path)
    return path


@pytest.fixture()
def reference() -> datetime:
    return datetime(2026, 12, 4, 12, 0, 0)


@pytest.fixture()
def app(db_path: Path, reference: datetime):
    application = create_app(db_path=db_path, reference_datetime=reference)
    application.config["TESTING"] = True
    return application


@pytest.fixture()
def client(app):
    return app.test_client()
