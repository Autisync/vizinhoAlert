"""
API tests run against a real Postgres (the SQL schema has enums and triggers the ORM
alone doesn't reproduce). Point TEST_DATABASE_URL at an EMPTY, throwaway database:

    TEST_DATABASE_URL=postgresql+asyncpg://postgres@localhost:5432/vizinhoalert_test pytest

Without it, only the pure unit tests run.
"""
import os

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if TEST_DATABASE_URL:
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("CLEANUP_INTERVAL_MINUTES", "0")
