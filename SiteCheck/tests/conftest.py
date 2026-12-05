"""Fixtures: fresh seeded database for every test."""
import pytest

from sitecheck import create_app
from sitecheck.db import init_db


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "t.sqlite")})
    with app.app_context():
        init_db(seed=True)
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def ctx(app):
    with app.app_context():
        yield
