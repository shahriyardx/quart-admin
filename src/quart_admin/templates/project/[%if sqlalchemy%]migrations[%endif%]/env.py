"""Alembic runs this file for every migration command."""

import asyncio
import importlib
import os
import pkgutil

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import src
from src.db import Base

load_dotenv()
url = os.environ.get("QUART_DATABASE_URL", "")
if not url:
    raise RuntimeError("QUART_DATABASE_URL is not set. Set it in .env (see .env.example).")

# Import every module of the project, so every model is registered on Base.metadata.
for module in pkgutil.walk_packages(src.__path__, "src."):
    importlib.import_module(module.name)

options = {
    "target_metadata": Base.metadata,
    # SQLite can't alter tables in place; batch mode recreates them instead.
    "render_as_batch": url.startswith("sqlite"),
}


def run_offline() -> None:
    context.configure(url=url, literal_binds=True, **options)
    with context.begin_transaction():
        context.run_migrations()


def run_with_connection(connection: Connection) -> None:
    context.configure(connection=connection, **options)
    with context.begin_transaction():
        context.run_migrations()


async def run_online() -> None:
    engine = create_async_engine(url, poolclass=pool.NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run_with_connection)
    await engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    asyncio.run(run_online())
