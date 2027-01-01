from install.common import fetch_source, install_program, run
from swissbench.orchestration.engines.paths import ADAPTERS, SOURCES

URL = "https://github.com/mwo-dk/bragd"
REVISION = "504b6a97f8f62f389c99a93729825af2ad1cfe0e"


def main() -> None:
    """Install the engine."""
    # The adapter depends on the sources by their path.
    fetch_source("bragd", URL, REVISION)
    build = SOURCES / "bragd-adapter"
    adapter = ADAPTERS / "bragd"
    run("cargo", "build", "--release", "--locked", "--target-dir", build, cwd=adapter)
    install_program(build / "release" / "bragd-adapter", "bragd-adapter")


if __name__ == "__main__":
    main()
