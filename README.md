# quart-admin

Create production-ready [Quart](https://quart.palletsprojects.com) projects in seconds.

The generated project uses modern Python tooling:

- [uv](https://docs.astral.sh/uv/) for dependencies and running commands
- [ruff](https://docs.astral.sh/ruff/) for linting and formatting
- [pytest](https://docs.pytest.org) with async tests, ready to run
- An app factory, settings from environment variables, and a random secret key
- Feature apps (blueprints) that are registered automatically

## Install

```sh
uv tool install quart-admin
```

## Usage

Create a project:

```sh
quart-admin startproject "My Site"
cd my-site
uv run quart run
```

Create an app inside the project. It is served at `/blog/`:

```sh
quart-admin startapp blog
```

Options for `startproject`:

| Option | What it does |
| --- | --- |
| `--no-git` | Do not run `git init` |
| `--force` | Replace a folder that is not empty (asks first) |
| `--code` | Open the project in VS Code |

## Generated project

```
my-site/
├── pyproject.toml
├── .env               # local settings and secret key (git ignores it)
├── .env.example
├── .quartenv          # tells `quart run` which app to load
├── src/my_site/
│   ├── __init__.py    # create_app()
│   ├── views.py
│   ├── apps/
│   │   └── blog/      # made by `quart-admin startapp blog`
│   ├── templates/
│   └── static/
└── tests/
```

## Develop quart-admin

```sh
uv run pytest
uv run ruff check
uv run ruff format
```
