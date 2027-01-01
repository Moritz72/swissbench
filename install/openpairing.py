from install.common import clone, run

source = clone(
    "openpairing-php",
    "https://github.com/stefanoloberti/openpairing-php",
    "4e5bfe158ac6b708d3c1d51497166677ec24948e",
)
run("composer", "install", "--no-dev", "--quiet", "--no-interaction", cwd=source)
