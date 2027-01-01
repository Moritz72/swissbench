from install.common import BIN, clone, run

source = clone(
    "fide-swiss",
    "https://github.com/MarkDechamps/fide-swiss-pairing-engine",
    "c5cc7a3e80c4cf65d900ac7d09506792de2118bc",
)
modules = ("core", "trf", "generator", "cli")
classes = source / "classes"
files = [
    f
    for m in modules
    for f in (source / m / "src/main/java").rglob("*.java")
    if f.name != "module-info.java"
]

# The sources use sealed classes across packages, which requires them to share a module.
module_info = source / "module-info.java"
module_info.write_text("module fideswiss {}\n", encoding="utf-8")
run(
    "javac", "--release", "25", "-encoding", "utf-8", "-d", classes, module_info, *files
)

resources = []
for module in modules:
    if (directory := source / module / "src/main/resources").is_dir():
        resources += ["-C", directory, "."]

main = next(
    f
    for f in (source / "cli").rglob("*.java")
    if "static void main(" in f.read_text("utf-8")
)
main_class = ".".join(
    main.relative_to(source / "cli/src/main/java").with_suffix("").parts
)
run(
    "jar",
    "--create",
    "--file",
    BIN / "fide-swiss.jar",
    "--main-class",
    main_class,
    "-C",
    classes,
    ".",
    *resources,
)
