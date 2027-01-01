from install.common import fetch_source, install_program, run

URL = "https://github.com/gnutterts/chesspairing"
REVISION = "v0.6.0"


def main() -> None:
    """Install the engine."""
    source = fetch_source("chesspairing", URL, REVISION)
    run("go", "build", "-o", "chesspairing", "./cmd/chesspairing", cwd=source)
    install_program(source / "chesspairing", "chesspairing")


if __name__ == "__main__":
    main()
