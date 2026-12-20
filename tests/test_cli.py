import itertools
import os
import subprocess
import sys
import uuid
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from quart_admin.cli import FEATURES, NEEDS, ORMS, cli, to_identifier

PLACEHOLDERS = ("[[", "]]", "[%", "%]")
# mizzle needs a real PostgreSQL server, for example: postgresql://postgres:pg@localhost:5432
POSTGRES_URL = os.environ.get("QUART_ADMIN_TEST_POSTGRES_URL")

Combo = tuple[tuple[str, ...], str | None]


def valid_combos() -> list[Combo]:
    """Every (features, orm) pair where each feature's needs are also on."""
    combos: list[Combo] = []
    for size in range(len(FEATURES) + 1):
        for features in itertools.combinations(FEATURES, size):
            if all(NEEDS[f] in features for f in features if f in NEEDS):
                orms = list(ORMS) if "db" in features else [None]
                combos += [(features, orm) for orm in orms]
    return combos


def combo_id(combo: Combo) -> str:
    features, orm = combo
    return "+".join(orm if f == "db" and orm else f for f in features) or "minimal"


def make_project(
    tmp_path: Path, monkeypatch, features: tuple[str, ...], orm: str | None = None
) -> Path:
    """Generate a project with these features, plus one app called "blog"."""
    monkeypatch.chdir(tmp_path)
    args = [f"--feature={f}" for f in features] or ["--minimal"]
    if orm:
        args.append(f"--orm={orm}")
    runner = CliRunner()
    result = runner.invoke(cli, ["new", "My Site", "--no-git", *args])
    assert result.exit_code == 0, result.output

    root = tmp_path / "my-site"
    monkeypatch.chdir(root / "src")  # `app` must also work from a subfolder
    result = runner.invoke(cli, ["app", "blog"])
    assert result.exit_code == 0, result.output
    return root


def run_checks(root: Path, orm: str | None) -> None:
    env = {**os.environ, "PYTHONPATH": str(root)}
    commands = [
        ["pytest", "-q", "-p", "no:cacheprovider"],
        ["ruff", "check", "--no-cache"],
        ["ruff", "format", "--check", "--no-cache"],
    ]
    if orm == "sqlalchemy":
        env["QUART_DATABASE_URL"] = "sqlite+aiosqlite:///ci.db"
        commands += [["alembic", "upgrade", "head"], ["alembic", "check"]]
    if orm == "mizzle":
        # A fresh database per project. The project's own tests create it.
        url = f"{POSTGRES_URL}/qa_{uuid.uuid4().hex[:12]}"
        env["QUART_DATABASE_URL"] = env["QUART_TEST_DATABASE_URL"] = url
        commands += [["mizzle", "check"], ["mizzle", "migrate"], ["mizzle", "doctor"]]

    def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", *cmd], cwd=root, env=env, capture_output=True, text=True
        )

    for cmd in commands:
        result = run(cmd)
        assert result.returncode == 0, f"{cmd}:\n{result.stdout}{result.stderr}"

    if orm == "mizzle":  # mizzle has no drift check; a generate with nothing to write is one
        result = run(["mizzle", "generate", "--name", "unexpected"])
        output = result.stdout + result.stderr
        assert "No schema changes" in output or "no Table classes found" in output, output


@pytest.mark.parametrize("combo", valid_combos(), ids=combo_id)
def test_generated_project_passes_its_own_checks(tmp_path, monkeypatch, combo: Combo):
    features, orm = combo
    if orm == "mizzle":
        if sys.version_info < (3, 12):
            pytest.skip("mizzle needs Python 3.12+")
        if not POSTGRES_URL:
            pytest.skip("set QUART_ADMIN_TEST_POSTGRES_URL to test mizzle")
    root = make_project(tmp_path, monkeypatch, features, orm)

    for path in root.rglob("*"):
        assert not any(p in path.name for p in PLACEHOLDERS), path
        if path.is_file() and path.suffix != ".mako":
            text = path.read_text()
            assert "[%" not in text and "[[ " not in text, path

    expected = {
        "db": "src/db.py",
        "auth": "src/auth.py",
        "api": "src/api.py",
        "docker": "Dockerfile",
        "ci": ".github/workflows/ci.yml",
    }
    for feature, path in expected.items():
        assert (root / path).exists() == (feature in features), path

    run_checks(root, orm)


def test_to_identifier():
    assert to_identifier("  My Cool-Site! ") == "my_cool_site"
    with pytest.raises(click.BadParameter):
        to_identifier("123")


def test_secret_key_is_random(tmp_path, monkeypatch):
    root = make_project(tmp_path, monkeypatch, ())
    secret = (root / ".env").read_text().splitlines()[0].removeprefix("QUART_SECRET_KEY=")
    assert len(secret) == 64


def test_no_terminal_means_every_feature(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["new", "site", "--no-git"])
    assert result.exit_code == 0, result.output
    assert "db (sqlalchemy), auth, api, docker, ci" in result.output


def test_auth_turns_on_database(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["new", "site", "--no-git", "-f", "auth"])
    assert "auth needs db" in result.output
    assert (tmp_path / "site" / "src" / "db.py").exists()


def test_menu_options_conflict(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["new", "site", "--yes", "--minimal"])
    assert result.exit_code != 0 and "only one of" in result.output


def test_new_refuses_non_empty_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "keep.txt").write_text("x")
    runner = CliRunner()
    args = ["new", "site", "--no-git", "--minimal"]

    result = runner.invoke(cli, args)
    assert result.exit_code != 0 and "--force" in result.output

    result = runner.invoke(cli, [*args, "--force"], input="n\n")
    assert result.exit_code != 0 and (tmp_path / "site" / "keep.txt").exists()

    result = runner.invoke(cli, [*args, "--force"], input="y\n")
    assert result.exit_code == 0 and not (tmp_path / "site" / "keep.txt").exists()


def test_app_rejects_reserved_and_existing_names(tmp_path, monkeypatch):
    make_project(tmp_path, monkeypatch, ())
    runner = CliRunner()
    assert "already used" in runner.invoke(cli, ["app", "auth"]).output
    assert "already exists" in runner.invoke(cli, ["app", "blog"]).output


def test_app_outside_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["app", "blog"])
    assert result.exit_code != 0 and "No quart-admin project" in result.output


def test_old_command_names_still_work(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    assert runner.invoke(cli, ["startproject", "site", "--no-git", "--minimal"]).exit_code == 0
    monkeypatch.chdir(tmp_path / "site")
    assert runner.invoke(cli, ["startapp", "blog"]).exit_code == 0
    assert "startproject" not in runner.invoke(cli, ["--help"]).output
