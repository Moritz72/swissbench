from install.common import ROOT, run

run("npm", "ci", "--silent", cwd=ROOT / "adapters" / "gridswiss")
