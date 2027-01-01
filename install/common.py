import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINES = ROOT / ".engines"
BIN = ENGINES / "bin"
SOURCES = ENGINES / "src"


def run(*command: str | Path, cwd: Path | None = None) -> None:
    """Run a command, resolving the program on the path."""
    program = shutil.which(str(command[0]))

    if program is None:
        sys.exit(f"Missing requirement: {command[0]}")
    subprocess.run([program, *map(str, command[1:])], cwd=cwd, check=True)  # noqa: S603


def clone(name: str, url: str, revision: str) -> Path:
    """Check out the given tag or commit of a repository."""
    target = SOURCES / name
    shutil.rmtree(target, ignore_errors=True)
    run("git", "clone", "--quiet", url, target)
    run("git", "checkout", "--quiet", revision, cwd=target)
    BIN.mkdir(parents=True, exist_ok=True)
    return target


def install_packages(name: str, *packages: str) -> None:
    """Install Python packages into a virtual environment of their own."""
    directory = ENGINES / "venvs" / name
    venv.create(directory, with_pip=True, clear=True)
    python = directory / (
        "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    )
    run(python, "-m", "pip", "install", "--quiet", *packages)
