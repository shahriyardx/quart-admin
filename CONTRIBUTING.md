# Contributing

Thanks for helping. Bug reports, ideas and pull requests are all welcome.

## Set up

You need [uv](https://docs.astral.sh/uv/). Docker is optional; you need it only
to test the mizzle templates.

```sh
git clone https://github.com/shahriyardx/quart-admin
cd quart-admin
uv sync
uvx pre-commit install   # run ruff before every commit
```

## Check your change

```sh
uv run ruff check
uv run ruff format
uvx basedpyright
uv run pytest
```

`pytest` generates a project for every valid feature combination and runs that
project's own tests, lint and migration checks. The mizzle combinations need
PostgreSQL. Without it, they are skipped:

```sh
docker run -d --name qa-pg -e POSTGRES_PASSWORD=pg -p 55432:5432 postgres:17
QUART_ADMIN_TEST_POSTGRES_URL=postgresql://postgres:pg@localhost:55432 uv run pytest
```

## How the templates work

Templates live in `src/quart_admin/templates/`:

- `project/` is copied by `quart-admin new`, and `app/` by `quart-admin app`.
- Files are Jinja templates with `[[ ]]` and `[% %]` delimiters, so they never
  clash with the generated project's own `{{ }}` templates.
- A file or folder whose name renders empty is skipped. For example,
  `[%if db%]db.py[%endif%]` exists only when the database is on.
- Files named `dot-*` are written as `.*`, for example `dot-env` becomes `.env`.

## Pull requests

- Keep each pull request to one change.
- Add or update a test when you change behavior.
- Add a line to `CHANGELOG.md` under the unreleased version.
