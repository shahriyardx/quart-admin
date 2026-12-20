# __project__

A [Quart](https://quart.palletsprojects.com) app made with [quart-admin](https://github.com/shahriyardx/quart-admin).

## Develop

```sh
uv run quart run          # http://localhost:5000
uv run pytest             # tests
uv run ruff check --fix   # lint
uv run ruff format        # format
```

Add a feature app (a blueprint served at `/NAME/`):

```sh
quart-admin startapp NAME
```

## Configuration

Settings come from environment variables that start with `QUART_`.
For example, `QUART_SECRET_KEY` sets `SECRET_KEY`.
In development they are read from `.env`. Git ignores `.env`.
For a fresh clone, copy `.env.example` to `.env` and set a new secret.

## Production

```sh
QUART_SECRET_KEY=... uv run hypercorn "__project__:create_app()" --bind 0.0.0.0:8000
```
