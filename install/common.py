import shutil
import subprocess
import sys
import venv
from pathlib import Path

from swissbench.orchestration.engines.paths import (
    ADAPTERS,
    BIN,
    SOURCES,
    venv_directory,
    venv_python,
)


def run(*command: str | Path, cwd: Path | None = None) -> None:
    """Run a command with the program taken from the path."""
    program = shutil.which(command[0])

    if program is None:
        sys.exit(f"Missing requirement: {command[0]}")
    subprocess.run([program, *command[1:]], cwd=cwd, check=True)  # noqa: S603


def fetch_source(name: str, url: str, revision: str) -> Path:
    """Download a single tag or commit of a repository and return its directory."""
    source = SOURCES / name
    shutil.rmtree(source, ignore_errors=True)
    source.mkdir(parents=True)

    run("git", "init", "--quiet", cwd=source)
    run("git", "fetch", "--quiet", "--depth", "1", url, revision, cwd=source)
    run(
        "git",
        "-c",
        "advice.detachedHead=false",
        "checkout",
        "--quiet",
        "FETCH_HEAD",
        cwd=source,
    )
    return source


def install_program(program: Path, name: str) -> None:
    """Copy a built program to the directory of all programs."""
    BIN.mkdir(parents=True, exist_ok=True)
    shutil.copy(program, BIN / name)


def install_python_packages(engine: str, *packages: str) -> None:
    """Install packages into a fresh virtual environment of the engine."""
    venv.create(venv_directory(engine), with_pip=True, clear=True)
    run(venv_python(engine), "-m", "pip", "install", "--quiet", *packages)


def install_node_packages(engine: str) -> None:
    """Install the locked packages of the adapter of the engine."""
    run("npm", "ci", "--silent", cwd=ADAPTERS / engine)
