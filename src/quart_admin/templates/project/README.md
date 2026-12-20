# [[ project ]]

A [Quart](https://quart.palletsprojects.com) app made with [quart-admin](https://github.com/shahriyardx/quart-admin).

## Start

```sh
[% if mizzle %]
[% if docker %]
docker compose up -d db       # start Postgres (or point QUART_DATABASE_URL at your own)
[% else %]
# Start PostgreSQL, then set QUART_DATABASE_URL in .env.
[% endif %]
uv run mizzle migrate         # create the database tables
[% elif sqlalchemy %]
uv run alembic upgrade head   # create the database tables
[% endif %]
uv run quart run              # http://localhost:5000
```

## Develop

```sh
uv run pytest             # tests
uv run ruff check --fix   # lint
uv run ruff format        # format
quart-admin app NAME      # add a feature app, served at /NAME/
```
[% if ci %]

Run ruff before every commit (one-time setup):

```sh
uvx pre-commit install
```
[% endif %]

## What's inside

- `src/__init__.py`: `create_app()` builds the app.
- `src/views.py`: the home page, `/health`, and error pages.
- `src/csrf.py`: CSRF protection for every form.
- `src/apps/`: feature apps. Each one is registered automatically.
[% if mizzle %]
- `src/db.py` and `models.py`: [mizzle](https://mizzle.readthedocs.io) setup and tables (PostgreSQL).
- `migrations/`: mizzle migrations.
[% elif sqlalchemy %]
- `src/db.py` and `models.py`: SQLAlchemy (async) setup and models.
- `migrations/`: Alembic migrations.
[% endif %]
[% if auth %]
- `src/auth.py`: signup, login and logout with [quart-auth](https://quart-auth.readthedocs.io). Login and signup are rate-limited.
[% endif %]
[% if api %]
- `src/api.py`: a JSON API with [quart-schema](https://quart-schema.readthedocs.io). Docs are at `/docs`, `/scalar` and `/redocs`.
[% endif %]
[% if mizzle %]

## Database

This project uses [mizzle](https://mizzle.readthedocs.io), an async ORM for PostgreSQL.
mizzle is young (version 0.x), so read its changelog before you upgrade it.

Change `models.py`, then make and apply a migration:

```sh
uv run mizzle generate --name add_posts
uv run mizzle migrate
```

Browse and edit data in the browser with `uv run mizzle studio`.

Tests need Postgres too. They create and use the database in `QUART_TEST_DATABASE_URL`.
[% elif sqlalchemy %]

## Database

Change `models.py`, then make and apply a migration:

```sh
uv run alembic revision --autogenerate -m "add posts"
uv run alembic upgrade head
```

Development uses SQLite. For Postgres, set
`QUART_DATABASE_URL=postgresql+asyncpg://user:password@host:5432/dbname`.
[% endif %]

## Configuration

Settings come from environment variables that start with `QUART_`.
For example, `QUART_SECRET_KEY` sets `SECRET_KEY`.
In development they are read from `.env`. Git ignores `.env`.
For a fresh clone, copy `.env.example` to `.env` and set a new secret.

| Variable | What it does |
| --- | --- |
| `QUART_SECRET_KEY` | Signs sessions and cookies. Required. |
| `QUART_DEBUG` | `true` for development. |
| `QUART_LOG_LEVEL` | `DEBUG`, `INFO` (default), `WARNING` or `ERROR`. |
[% if mizzle %]
| `QUART_DATABASE_URL` | PostgreSQL database to use. |
| `QUART_TEST_DATABASE_URL` | PostgreSQL database for tests. It is emptied on every test. |
[% elif sqlalchemy %]
| `QUART_DATABASE_URL` | Database to use. Default: `sqlite+aiosqlite:///app.db`. |
[% endif %]
[% if db and docker %]
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | The Postgres server that `docker compose` starts. The password is random. |
[% endif %]
[% if api %]
| `QUART_CORS_ORIGINS` | Sites that may call the API from a browser: `*` or a JSON list. |
[% endif %]

## Production

[% if docker %]
```sh
docker compose up --build   # http://localhost:8000
```

The image installs from `uv.lock`. Any `uv run` command makes that file. Commit it.

[% if db %]
The compose file starts Postgres too, and runs migrations on start.
[% endif %]
Or without Docker:

[% endif %]
```sh
[% if mizzle %]
uv run mizzle migrate
[% elif sqlalchemy %]
uv run alembic upgrade head
[% endif %]
QUART_SECRET_KEY=... uv run hypercorn "src:create_app()" --bind 0.0.0.0:8000
```
