# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [4.0.0] - 2026-12-20

A rewrite. Projects are now batteries included, and you pick the parts you want.

### Added

- Interactive setup: `quart-admin new` asks one question per feature.
  `--feature`, `--orm`, `--yes` and `--minimal` skip the questions.
- Database: async SQLAlchemy with Alembic migrations, or mizzle (PostgreSQL only,
  experimental) with its own migrations.
- Auth: signup, login, logout and a login-only page with quart-auth. Passwords are
  hashed with scrypt, and login and signup are rate-limited.
- API: request and response validation, OpenAPI docs at `/docs`, and CORS.
- Docker: a `Dockerfile` built with uv, and `compose.yaml` with PostgreSQL.
- CI: a GitHub Actions workflow, pre-commit hooks and Dependabot for new projects.
- Every project: uv, ruff, pytest, basedpyright settings, an app factory, CSRF
  protection, a `/health` endpoint, error pages, and settings read from `.env`
  with a random secret key and database password.
- Feature apps in `src/apps/` are registered automatically.

### Changed

- **Breaking:** the commands are now `quart-admin new NAME` and `quart-admin app NAME`.
  `startproject` and `startapp` still work, hidden from `--help`.
- **Breaking:** the name is an argument, not `--name`. `--empty` is now `--force`,
  and it asks before it deletes anything.
- **Breaking:** project code lives directly in `src/` and is imported as `src`.
- **Breaking:** routes use Quart decorators (`@bp.get("/")`) instead of `urls.py`
  and `Path` lists.
- Requires Python 3.11 or newer.
- Packaging moved from `setup.py` to `pyproject.toml`.

### Fixed

- `--code` opened the wrong folder unless `--git` was also given.
- Failed `git init` or `code` calls were not reported.
- `startapp` printed the wrong route for names with spaces or capitals.
- New projects no longer use the project name as the secret key.

## [3.0.0] - 2021-12-02

- Last release of the 3.x line: `startproject` and `startapp` with a Django-style
  `urls.py` layout.

[4.0.0]: https://github.com/shahriyardx/quart-admin/compare/v3.0.0...v4.0.0
[3.0.0]: https://github.com/shahriyardx/quart-admin/releases/tag/v3.0.0
