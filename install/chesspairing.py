import os

from install.common import BIN, clone, run

os.environ["GOTOOLCHAIN"] = "go1.27.5+auto"
source = clone("chesspairing", "https://github.com/gnutterts/chesspairing", "v0.6.0")
run("go", "build", "-o", BIN / "chesspairing", "./cmd/chesspairing", cwd=source)
