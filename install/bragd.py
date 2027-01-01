import shutil

from install.common import BIN, ROOT, SOURCES, clone, run

clone(
    "bragd",
    "https://github.com/mwo-dk/bragd",
    "504b6a97f8f62f389c99a93729825af2ad1cfe0e",
)
adapter = ROOT / "adapters" / "bragd"
target = SOURCES / "bragd-adapter"
run("cargo", "build", "--release", "--target-dir", target, cwd=adapter)
shutil.copy(target / "release" / "bragd-adapter", BIN / "bragd-adapter")
