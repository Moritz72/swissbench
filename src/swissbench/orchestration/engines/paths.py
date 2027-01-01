import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ADAPTERS = ROOT / "adapters"
INSTALLED = ROOT / ".engines"
BIN = INSTALLED / "bin"
SOURCES = INSTALLED / "src"


def venv_directory(name: str) -> Path:
    """Return the directory of the virtual environment of an engine."""
    return INSTALLED / "venvs" / name


def venv_python(name: str) -> Path:
    """Return the interpreter of the virtual environment of an engine."""
    if sys.platform == "win32":
        return venv_directory(name) / "Scripts" / "python.exe"
    return venv_directory(name) / "bin" / "python"


def find_python(name: str) -> Path:
    """Return the interpreter of an engine, or the current one if not installed."""
    python = venv_python(name)
    return python if python.is_file() else Path(sys.executable)


def find_program(name: str) -> str | Path:
    """Return an installed program, or else its name to be looked up on the path."""
    program = BIN / name
    return program if program.is_file() else name
