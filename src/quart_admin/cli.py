import re
import secrets
import shutil
import subprocess
from pathlib import Path

import click

TEMPLATES = Path(__file__).parent / "templates"


def to_identifier(name: str) -> str:
    """Turn a human name like "My Blog" into a Python identifier like "my_blog"."""
    ident = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    if not ident.isidentifier():
        raise click.BadParameter(f"{name!r} can't be turned into a Python package name.")
    return ident


def render(src: Path, dest: Path, subs: dict[str, str]) -> None:
    """Copy a template tree to dest, filling placeholders in paths and file contents.

    Files named dot-* are written as .* so build tools never treat them as real dotfiles.
    """
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        name = item.name
        for key, value in subs.items():
            name = name.replace(key, value)
        if name.startswith("dot-"):
            name = "." + name.removeprefix("dot-")
        if item.is_dir():
            render(item, dest / name, subs)
        else:
            text = item.read_text(encoding="utf-8")
            for key, value in subs.items():
                text = text.replace(key, value)
            (dest / name).write_text(text, encoding="utf-8")


def run(cmd: list[str], cwd: Path) -> None:
    if shutil.which(cmd[0]) is None:
        click.secho(
            f"Skipped `{' '.join(cmd)}`: {cmd[0]} is not installed.",
            fg="yellow",
            err=True,
        )
        return
    subprocess.run(cmd, cwd=cwd, check=True)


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
@click.option("--force", is_flag=True, help="Replace the folder if it already has files.")
@click.option("--git/--no-git", default=True, show_default=True, help="Run `git init`.")
@click.option("--code", is_flag=True, help="Open the project in VS Code.")
def startproject(name: str | None, force: bool, git: bool, code: bool) -> None:
    """Create a new Quart project."""
    package = to_identifier(name or click.prompt("Project name"))
    dest = Path(package.replace("_", "-"))

    if dest.exists() and any(dest.iterdir()):
        if not force:
            raise click.ClickException(f"{dest}/ is not empty. Use --force to replace it.")
        click.confirm(f"Delete everything in {dest}/?", abort=True)
        shutil.rmtree(dest)

    render(
        TEMPLATES / "project",
        dest,
        {"__project__": package, "__secret__": secrets.token_hex(32)},
    )

    if git:
        run(["git", "init", "-q"], dest)
    if code:
        run(["code", "."], dest)

    click.secho(f"Created {dest}/", fg="green")
    click.echo(f"\n  cd {dest}\n  uv run quart run\n")


@cli.command()
@click.argument("name", required=False)
def startapp(name: str | None) -> None:
    """Create an app (a Quart blueprint) inside the current project."""
    app = to_identifier(name or click.prompt("App name"))
    root, package = find_project()

    app_dir = root / "src" / package / "apps" / app
    if app_dir.exists():
        raise click.ClickException(f"{app_dir.relative_to(root)}/ already exists.")

    render(TEMPLATES / "app", root, {"__project__": package, "__app__": app})
    click.secho(f"Created app {app}. It is served at /{app}/", fg="green")
