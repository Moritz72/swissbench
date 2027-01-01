import shutil

from install.common import BIN, clone, run

source = clone(
    "bbpPairings", "https://github.com/BieremaBoyzProgramming/bbpPairings", "v6.0.0"
)
run("make", "-j4", cwd=source)
shutil.copy(source / "bbpPairings.exe", BIN / "bbpPairings")
