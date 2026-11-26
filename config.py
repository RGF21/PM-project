"""Application configuration.

All secrets come from environment variables (see .env.example).
"""
import os
import secrets
from datetime import timedelta


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # SECRET_KEY signs the session cookie and CSRF tokens. It must come from the
    # environment in production; the entrypoint generates one if it is missing.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///grades-dev.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True          # not readable from JavaScript
    SESSION_COOKIE_SAMESITE = "Lax"         # basic CSRF mitigation
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)  # True behind HTTPS
    SESSION_COOKIE_NAME = "gms_session"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)

    # CSRF protection (Flask-WTF)
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # Seed demo data on start-up
    SEED_DEMO_DATA = _bool("SEED_DEMO_DATA", True)


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    # In-memory SQLite by default; set TEST_DATABASE_URL to run the tests on PostgreSQL.
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}
    WTF_CSRF_ENABLED = False
