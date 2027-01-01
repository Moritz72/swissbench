from install.common import fetch_source, run

URL = "https://github.com/stefanoloberti/openpairing-php"
REVISION = "4e5bfe158ac6b708d3c1d51497166677ec24948e"


def main() -> None:
    """Install the engine."""
    source = fetch_source("openpairing-php", URL, REVISION)
    run("composer", "install", "--no-dev", "--quiet", "--no-interaction", cwd=source)


if __name__ == "__main__":
    main()
