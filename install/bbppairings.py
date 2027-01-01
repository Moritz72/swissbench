import os

from install.common import fetch_source, install_program, run

URL = "https://github.com/BieremaBoyzProgramming/bbpPairings"
REVISION = "v6.0.0"


def main() -> None:
    """Install the engine."""
    source = fetch_source("bbpPairings", URL, REVISION)
    run("make", f"-j{os.process_cpu_count()}", cwd=source)
    install_program(source / "bbpPairings.exe", "bbpPairings")


if __name__ == "__main__":
    main()
