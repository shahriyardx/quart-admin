# quart-admin

[![CI](https://github.com/shahriyardx/quart-admin/actions/workflows/ci.yml/badge.svg)](https://github.com/shahriyardx/quart-admin/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/quart-admin)](https://pypi.org/project/quart-admin/)
[![Python](https://img.shields.io/pypi/pyversions/quart-admin)](https://pypi.org/project/quart-admin/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Create production-ready [Quart](https://quart.palletsprojects.com) projects in seconds.
Batteries included: database, auth, API docs, Docker and CI. Pick only what you need.

```
$ quart-admin new
? Project name: My Site
? Database: SQLAlchemy  async, SQLite or Postgres, Alembic migrations
? Add auth? (signup, login, logout with quart-auth) Yes
? Add an API? (validation and OpenAPI docs with quart-schema, CORS) Yes
? Add Docker? (Dockerfile and compose.yaml) Yes
? Add CI? (GitHub Actions and pre-commit) Yes
Created my-site/ with db (sqlalchemy), auth, api, docker, ci.
```

## Install

```sh
uv tool install quart-admin
```

## Usage

```sh
quart-admin new "My Site"
cd my-site
uv run alembic upgrade head   # only with Database (SQLAlchemy)
uv run quart run
```

Add a feature app (a blueprint, registered automatically) inside a project:

```sh
quart-admin app blog   # served at /blog/
```

### Options for `new`

| Option | What it does |
| --- | --- |
| `-f`, `--feature NAME` | Include a feature, no menu. Repeat it: `-f db -f auth`. Names: `db`, `auth`, `api`, `docker`, `ci`. |
| `--orm NAME` | Database library: `sqlalchemy` (default) or `mizzle`. Turns the database on. |
| `-y`, `--yes` | Include every feature, no menu. |
| `--minimal` | Include no extra features, no menu. |
| `--no-git` | Do not run `git init`. |
| `--force` | Replace a folder that is not empty (asks first). |
| `--code` | Open the project in VS Code. |

Without a terminal (for example in a script), `quart-admin new` includes every feature.

The 3.x names `startproject` and `startapp` still work.

## What you get

Every project:

- [uv](https://docs.astral.sh/uv/), [ruff](https://docs.astral.sh/ruff/), and [pytest](https://docs.pytest.org) with async tests
- An app factory, settings from `QUART_*` environment variables, and a random secret key in `.env`
- CSRF protection for forms, a `/health` endpoint, error pages, and a base template
- Feature apps in `apps/` that are registered automatically

With features:

| Feature | What it adds |
| --- | --- |
| Database | Async [SQLAlchemy](https://www.sqlalchemy.org) with [Alembic](https://alembic.sqlalchemy.org) migrations (SQLite for development, Postgres for production). Or [mizzle](https://mizzle.readthedocs.io), a typed async ORM for Postgres with its own migrations. mizzle is experimental (0.x) and needs Python 3.12+. |
| Auth | Signup, login, logout and a login-only page with [quart-auth](https://quart-auth.readthedocs.io). Passwords are hashed with scrypt. Login and signup are rate-limited with [quart-rate-limiter](https://github.com/pgjones/quart-rate-limiter). |
| API | Request and response validation with [quart-schema](https://quart-schema.readthedocs.io), docs at `/docs`, `/scalar` and `/redocs`, and CORS with [quart-cors](https://github.com/pgjones/quart-cors). |
| Docker | A `Dockerfile` built with uv, and `compose.yaml` that also starts Postgres when Database is on. |
| CI | A GitHub Actions workflow (lint, tests, migration check), pre-commit hooks for ruff, and Dependabot to keep dependencies up to date. |

## Tab completion

Add one line to your shell's config file:

```sh
eval "$(_QUART_ADMIN_COMPLETE=zsh_source quart-admin)"    # ~/.zshrc
eval "$(_QUART_ADMIN_COMPLETE=bash_source quart-admin)"   # ~/.bashrc
_QUART_ADMIN_COMPLETE=fish_source quart-admin | source    # ~/.config/fish/config.fish
```

## Develop quart-admin

```sh
uv run pytest        # generates every feature combination and runs its checks
uv run ruff check
uv run ruff format
```

The mizzle combinations need PostgreSQL. Without it, they are skipped:

```sh
docker run -d --name qa-pg -e POSTGRES_PASSWORD=pg -p 55432:5432 postgres:17
QUART_ADMIN_TEST_POSTGRES_URL=postgresql://postgres:pg@localhost:55432 uv run pytest
```

Templates live in `src/quart_admin/templates/`. They use Jinja with `[[ ]]` and `[% %]`
delimiters, so they never clash with the generated project's own `{{ }}` templates.
A file or folder whose name renders empty, like `[%if db%]db.py[%endif%]`, is skipped.

To release, update `CHANGELOG.md` and the version in `pyproject.toml`, then push a tag
like `v4.0.0`. The release workflow tests, publishes to PyPI and creates a GitHub release.

See [CONTRIBUTING.md](CONTRIBUTING.md) to help, and [SECURITY.md](SECURITY.md) to report a
security problem.
