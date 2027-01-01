import pkgutil
import subprocess
import sys
from pathlib import Path

names = sorted(m.name for m in pkgutil.iter_modules([str(Path(__file__).parent)]))
failed = [
    name
    for name in names
    if name not in ("all", "common")
    and subprocess.run(  # noqa: S603
        [sys.executable, "-m", f"install.{name}"], check=False
    ).returncode
]
sys.exit(f"Failed to install: {', '.join(failed)}" if failed else 0)
