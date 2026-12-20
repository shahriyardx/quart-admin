import re
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import click
import jinja2
import questionary

TEMPLATES = Path(__file__).parent / "templates"

FEATURES = {
    "db": "Database  SQLAlchemy or mizzle, with migrations",
    "auth": "Auth      signup, login, logout with quart-auth (needs Database)",
    "api": "API       quart-schema validation + OpenAPI docs, quart-cors",
    "docker": "Docker    Dockerfile + compose.yaml",
    "ci": "CI        GitHub Actions + pre-commit",
}
NEEDS = {"auth": "db"}
ORMS = {
    "sqlalchemy": "SQLAlchemy  async, SQLite or Postgres, Alembic migrations",
    "mizzle": "mizzle      typed async ORM, Postgres only (experimental, 0.x)",
}
# Blueprint names the project already uses.
RESERVED_APP_NAMES = {"main", "auth", "api", "static"}

# Copier-style delimiters, so they never clash with the project's own Jinja templates.
ENV = jinja2.Environment(
    block_start_string="[%",
    block_end_string="%]",
    variable_start_string="[[",
    variable_end_string="]]",
    comment_start_string="[#",
    comment_end_string="#]",
    trim_blocks=True,
    lstrip_blocks=True,
    keep_trailing_newline=True,
    undefined=jinja2.StrictUndefined,
)


def to_identifier(name: str) -> str:
    """Turn a human name like "My Blog" into a Python identifier like "my_blog"."""
    ident = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    if not ident.isidentifier():
        raise click.BadParameter(f"{name!r} can't be turned into a Python package name.")
    return ident


def render(src: Path, dest: Path, context: dict[str, Any]) -> None:
    """Render a template tree into dest. Paths and file contents are both templates.

    A path that renders empty belongs to a feature that is off, so it is skipped.
    Files named dot-* are written as .* so build tools never treat them as real dotfiles.
    """
    for item in sorted(src.iterdir()):
        name = ENV.from_string(item.name).render(context)
        if not name:
            continue
        if name.startswith("dot-"):
            name = "." + name.removeprefix("dot-")
        target = dest / name
        if item.is_dir():
            render(item, target, context)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            text = ENV.from_string(item.read_text(encoding="utf-8")).render(context)
            target.write_text(text, encoding="utf-8")


def run(cmd: list[str], cwd: Path) -> None:
    if shutil.which(cmd[0]) is None:
        click.secho(f"Skipped `{' '.join(cmd)}`: {cmd[0]} is not installed.", fg="yellow", err=True)
        return
    subprocess.run(cmd, cwd=cwd, check=True)


def ask(question: questionary.Question) -> Any:
    answer = question.ask()
    if answer is None:  # Ctrl-C
        raise click.Abort()
    return answer


def missing_needs(picked: set[str]) -> str | None:
    for feature, needed in NEEDS.items():
        if feature in picked and needed not in picked:
            this, that = FEATURES[feature].split()[0], FEATURES[needed].split()[0]
            return f"{this} needs {that}. Tick {that} or untick {this}."
    return None


def find_project() -> tuple[Path, str]:
    """Find the project root and package name from the current directory or a parent."""
    cwd = Path.cwd()
    for root in (cwd, *cwd.parents):
        found = list(root.glob("src/*/apps/__init__.py"))
        if (root / "pyproject.toml").is_file() and len(found) == 1:
            return root, found[0].parent.parent.name
    raise click.ClickException(
        "No quart-admin project found here. Run this inside a project made with `startproject`."
    )


@click.group()
@click.version_option(package_name="quart-admin")
def cli() -> None:
    """Create production-ready Quart projects in seconds."""


@cli.command()
@click.argument("name", required=False)
@click.option(
    "-f",
    "--feature",
    "features",
    multiple=True,
    type=click.Choice(list(FEATURES)),
    help="Include a feature. Repeat it for more. Skips the menu.",
)
@click.option(
    "--orm",
    type=click.Choice(list(ORMS)),
    help="Database library. Turns the database on. Default: sqlalchemy.",
)
@click.option("-y", "--yes", is_flag=True, help="Include every feature. Skips the menu.")
@click.option("--minimal", is_flag=True, help="Include no extra features. Skips the menu.")
@click.option("--force", is_flag=True, help="Replace the folder if it already has files.")
@click.option("--git/--no-git", default=True, show_default=True, help="Run `git init`.")
@click.option("--code", is_flag=True, help="Open the project in VS Code.")
def startproject(
    name: str | None,
    features: tuple[str, ...],
    orm: str | None,
    yes: bool,
    minimal: bool,
    force: bool,
    git: bool,
    code: bool,
) -> None:
    """Create a new Quart project.

    With no options it shows a menu to pick features. Without a terminal it
    includes every feature.
    """
    if sum([bool(features), yes, minimal]) > 1:
        raise click.UsageError("Use only one of --feature, --yes and --minimal.")
    interactive = sys.stdin.isatty() and not (features or yes or minimal)

    if not name:
        if interactive:
            name = str(ask(questionary.text("Project name:", validate=lambda s: bool(s.strip()))))
        else:
            name = str(click.prompt("Project name"))
    package = to_identifier(name)

    if minimal:
        picked = set()
    elif features:
        picked = set(features)
    elif interactive:
        choices = [
            questionary.Choice(text, value=key, checked=True) for key, text in FEATURES.items()
        ]
        picked = set(
            ask(
                questionary.checkbox(
                    "Features:",
                    choices=choices,
                    instruction="(space to toggle, enter to confirm)",
                    validate=lambda p: missing_needs(set(p)) or True,
                )
            )
        )
    else:
        picked = set(FEATURES)

    if orm:
        picked.add("db")
    for feature, needed in NEEDS.items():
        if feature in picked and needed not in picked:
            picked.add(needed)
            click.echo(f"{feature} needs {needed}, so {needed} is included too.")

    if "db" in picked and not orm:
        if interactive:
            choices = [questionary.Choice(text, value=key) for key, text in ORMS.items()]
            orm = ask(questionary.select("Database library:", choices=choices))
        else:
            orm = "sqlalchemy"

    dest = Path(package.replace("_", "-"))
    if dest.exists() and any(dest.iterdir()):
        if not force:
            raise click.ClickException(f"{dest}/ is not empty. Use --force to replace it.")
        click.confirm(f"Delete everything in {dest}/?", abort=True)
        shutil.rmtree(dest)

    context = {"project": package, "secret": secrets.token_hex(32)}
    context |= {feature: feature in picked for feature in FEATURES}
    context |= {name: name == orm for name in ORMS}
    render(TEMPLATES / "project", dest, context)

    if git:
        run(["git", "init", "-q"], dest)
    if code:
        run(["code", "."], dest)

    included = ", ".join(f"db ({orm})" if f == "db" else f for f in FEATURES if f in picked)
    click.secho(f"Created {dest}/ with {included or 'no extra features'}.", fg="green")
    click.echo(f"\n  cd {dest}")
    if orm == "mizzle":
        click.echo("  docker compose up -d db" if "docker" in picked else "  # start PostgreSQL")
        click.echo("  uv run mizzle migrate")
    elif orm == "sqlalchemy":
        click.echo("  uv run alembic upgrade head")
    click.echo("  uv run quart run\n")


@cli.command()
@click.argument("name", required=False)
def startapp(name: str | None) -> None:
    """Create an app (a Quart blueprint) inside the current project."""
    app = to_identifier(name or click.prompt("App name"))
    if app in RESERVED_APP_NAMES:
        raise click.BadParameter(f"{app!r} is already used by the project. Pick another name.")
    root, package = find_project()

    app_dir = root / "src" / package / "apps" / app
    if app_dir.exists():
        raise click.ClickException(f"{app_dir.relative_to(root)}/ already exists.")

    render(TEMPLATES / "app", root, {"project": package, "app": app})
    click.secho(f"Created app {app}. It is served at /{app}/", fg="green")
