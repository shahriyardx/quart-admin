import copy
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

# Feature key -> the yes/no question the menu asks. The database is asked separately.
FEATURES = {
    "db": "Database?",
    "auth": "Add auth? (signup, login, logout with quart-auth)",
    "api": "Add an API? (validation and OpenAPI docs with quart-schema, CORS)",
    "docker": "Add Docker? (Dockerfile and compose.yaml)",
    "ci": "Add CI? (GitHub Actions and pre-commit)",
}
NEEDS = {"auth": "db"}
ORMS = {
    "sqlalchemy": "SQLAlchemy  async, SQLite or Postgres, Alembic migrations",
    "mizzle": "mizzle      typed async ORM, Postgres only (experimental, 0.x)",
}
# Plain colors that read well on any terminal theme (no reversed or filled rows).
STYLE = questionary.Style(
    [
        ("qmark", "fg:ansicyan bold"),
        ("question", "bold"),
        ("pointer", "fg:ansicyan bold"),
        ("highlighted", "fg:ansicyan bold"),
        ("selected", "noreverse"),
        ("answer", "fg:ansicyan"),
        ("instruction", "fg:ansibrightblack"),
    ]
)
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


def ask_features(orm: str | None) -> tuple[set[str], str | None]:
    """Ask one question per feature. Returns the picked features and the database library."""
    if orm is None:
        choices = [questionary.Choice(text, value=key) for key, text in ORMS.items()]
        choices.append(questionary.Choice("None", value="none"))
        answer = ask(questionary.select("Database:", choices=choices, style=STYLE))
        orm = None if answer == "none" else answer

    picked = {"db"} if orm else set()
    for feature, question in FEATURES.items():
        needed = NEEDS.get(feature)
        if feature == "db" or (needed and needed not in picked):
            continue
        if ask(questionary.confirm(question, default=True, style=STYLE)):
            picked.add(feature)
    return picked, orm


def find_project() -> Path:
    """Find the project root from the current directory or a parent."""
    cwd = Path.cwd()
    for root in (cwd, *cwd.parents):
        if (root / "pyproject.toml").is_file() and (
            root / "src" / "apps" / "__init__.py"
        ).is_file():
            return root
    raise click.ClickException(
        "No quart-admin project found here. Run this inside a project made with `quart-admin new`."
    )


@click.group()
@click.version_option(package_name="quart-admin")
def cli() -> None:
    """Create production-ready Quart projects in seconds."""


@cli.command("new")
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
def new(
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
            question = questionary.text(
                "Project name:", validate=lambda s: bool(s.strip()), style=STYLE
            )
            name = str(ask(question))
        else:
            name = str(click.prompt("Project name"))
    package = to_identifier(name)

    if minimal:
        picked = set()
    elif features:
        picked = set(features)
    elif interactive:
        picked, orm = ask_features(orm)
    else:
        picked = set(FEATURES)

    if orm:
        picked.add("db")
    for feature, needed in NEEDS.items():
        if feature in picked and needed not in picked:
            picked.add(needed)
            click.echo(f"{feature} needs {needed}, so {needed} is included too.")

    if "db" in picked and not orm:
        orm = "sqlalchemy"

    dest = Path(package.replace("_", "-"))
    if dest.exists() and any(dest.iterdir()):
        if not force:
            raise click.ClickException(f"{dest}/ is not empty. Use --force to replace it.")
        click.confirm(f"Delete everything in {dest}/?", abort=True)
        shutil.rmtree(dest)

    context = {
        "project": package,
        "secret": secrets.token_hex(32),
        "db_password": secrets.token_hex(16),
    }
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


@cli.command("app")
@click.argument("name", required=False)
def app(name: str | None) -> None:
    """Create an app (a Quart blueprint) inside the current project."""
    app_name = to_identifier(name or click.prompt("App name"))
    if app_name in RESERVED_APP_NAMES:
        raise click.BadParameter(f"{app_name!r} is already used by the project. Pick another name.")
    root = find_project()

    app_dir = root / "src" / "apps" / app_name
    if app_dir.exists():
        raise click.ClickException(f"{app_dir.relative_to(root)}/ already exists.")

    render(TEMPLATES / "app", root, {"app": app_name})
    click.secho(f"Created app {app_name}. It is served at /{app_name}/", fg="green")


# The 3.x command names still work, hidden from --help.
for old_name, command in (("startproject", new), ("startapp", app)):
    alias = copy.copy(command)
    alias.hidden = True
    cli.add_command(alias, old_name)
