[% if mizzle %]
import os
from pathlib import Path

[% endif %]
import pytest
[% if mizzle %]
from dotenv import load_dotenv
from mizzle import Database, DatabaseError, sql
from mizzle.kit import migrate
[% endif %]

from src import create_app
[% if mizzle %]

load_dotenv()
TEST_DATABASE_URL = os.environ.get("QUART_TEST_DATABASE_URL", "")
MIGRATIONS = Path(__file__).parent.parent / "migrations"


async def create_database(url: str) -> None:
    """Create the test database if it doesn't exist yet."""
    server, name = url.rsplit("/", 1)
    admin = await Database.connect(f"{server}/postgres")
    try:
        await admin.execute(sql(f'CREATE DATABASE "{name}"'))
    except DatabaseError as error:
        if error.sqlstate != "42P04":  # 42P04: the database already exists
            raise
    finally:
        await admin.close()


@pytest.fixture
async def app():
    """An app on a migrated, empty test database. Needs Postgres running."""
    if not TEST_DATABASE_URL:
        pytest.fail("Set QUART_TEST_DATABASE_URL in .env (see .env.example).")
    await create_database(TEST_DATABASE_URL)
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE_URL": TEST_DATABASE_URL})
    async with app.test_app():  # runs startup, which connects to the database
        database = app.extensions["db"]
        await migrate(database, MIGRATIONS)
        tables = await database.execute(
            sql(
                "SELECT tablename FROM pg_tables"
                " WHERE schemaname = 'public' AND tablename <> '__mizzle_migrations'"
            )
        )
        if tables:
            names = ", ".join(f'"{row["tablename"]}"' for row in tables)
            await database.execute(sql(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
        yield app
[% elif sqlalchemy %]
from src.db import Base


@pytest.fixture
async def app(tmp_path):
    database = tmp_path / "test.db"
    app = create_app(
        {"TESTING": True, "SECRET_KEY": "test", "DATABASE_URL": f"sqlite+aiosqlite:///{database}"}
    )
    engine = app.extensions["db_engine"]
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield app
    await engine.dispose()
[% else %]


@pytest.fixture
def app():
    return create_app({"TESTING": True, "SECRET_KEY": "test"})
[% endif %]


@pytest.fixture
def client(app):
    return app.test_client()
[% if auth %]


@pytest.fixture
async def csrf_token(client) -> str:
    """Put a CSRF token in the test client's session and return it."""
    async with client.session_transaction() as session:
        session["csrf_token"] = "test-token"
    return "test-token"
[% endif %]
