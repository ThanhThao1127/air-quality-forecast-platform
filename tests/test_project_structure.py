"""Initial project smoke test."""

from app.main import app


def test_application():
    assert app.title == "Air Quality Forecast Platform"