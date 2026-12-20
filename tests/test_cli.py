import os
import subprocess
import sys
from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from quart_admin.cli import cli, to_identifier


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """A generated project with one app called "blog"."""
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(cli, ["startproject", "My Site", "--no-git"])
    assert result.exit_code == 0, result.output

    root = tmp_path / "my-site"
    monkeypatch.chdir(root / "src")  # startapp must also work from a subfolder
    result = runner.invoke(cli, ["startapp", "blog"])
    assert result.exit_code == 0, result.output
    return root


def test_to_identifier():
    assert to_identifier("  My Cool-Site! ") == "my_cool_site"
    with pytest.raises(click.BadParameter):
        to_identifier("123")


def test_files_are_rendered(project):
    files = {p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()}
    assert {
        ".env",
        ".gitignore",
        ".quartenv",
        "pyproject.toml",
        "src/my_site/__init__.py",
        "src/my_site/apps/blog/views.py",
        "src/my_site/apps/blog/templates/blog/index.html",
        "tests/test_blog.py",
    } <= files
    for path in project.rglob("*"):
        assert "__project__" not in str(path) and "__app__" not in str(path)
        if path.is_file():
            text = path.read_text()
            assert "__project__" not in text and "__app__" not in text and "__secret__" not in text
    assert len((project / ".env").read_text().split("\n")[0]) == len("QUART_SECRET_KEY=") + 64


def test_generated_project_passes_its_own_checks(project):
    env = {**os.environ, "PYTHONPATH": str(project / "src")}
    for cmd in (
        ["pytest", "-q", "-p", "no:cacheprovider"],
        ["ruff", "check"],
        ["ruff", "format", "--check"],
    ):
        result = subprocess.run(
            [sys.executable, "-m", *cmd],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_startproject_refuses_non_empty_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "keep.txt").write_text("x")
    runner = CliRunner()

    result = runner.invoke(cli, ["startproject", "site", "--no-git"])
    assert result.exit_code != 0 and "--force" in result.output

    result = runner.invoke(cli, ["startproject", "site", "--no-git", "--force"], input="n\n")
    assert result.exit_code != 0 and (tmp_path / "site" / "keep.txt").exists()

    result = runner.invoke(cli, ["startproject", "site", "--no-git", "--force"], input="y\n")
    assert result.exit_code == 0 and not (tmp_path / "site" / "keep.txt").exists()


def test_startapp_outside_project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["startapp", "blog"])
    assert result.exit_code != 0 and "No quart-admin project" in result.output
