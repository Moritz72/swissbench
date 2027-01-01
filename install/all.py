import subprocess
import sys

ENGINES = (
    "bbppairings",
    "bragd",
    "caissify",
    "chesspairing",
    "echecs",
    "fide_swiss",
    "gacrux",
    "gridswiss",
    "openpairing",
    "pairing_core",
    "py4swiss",
)

# Every script runs in its own process, so that one failure does not stop the others.
failed = []
for engine in ENGINES:
    command = [sys.executable, "-m", f"install.{engine}"]
    if subprocess.run(command, check=False).returncode != 0:  # noqa: S603
        failed.append(engine)

if failed:
    sys.exit(f"Failed to install: {', '.join(failed)}")
