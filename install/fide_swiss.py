# The project is built directly with the tools of the JDK.
from pathlib import Path

from install.common import fetch_source, run
from swissbench.orchestration.engines.paths import ADAPTERS, BIN

URL = "https://github.com/MarkDechamps/fide-swiss-pairing-engine"
REVISION = "c5cc7a3e80c4cf65d900ac7d09506792de2118bc"
MODULES = ("core", "trf", "generator", "cli")
MAIN_CLASS = "io.github.markdechamps.fideswiss.cli.Worker"


def compile_classes(source: Path, classes: Path) -> None:
    """Compile the library together with the adapter."""
    java_files = [
        java_file
        for module in MODULES
        for java_file in (source / module / "src/main/java").rglob("*.java")
        if java_file.name != "module-info.java"
    ]
    java_files.append(ADAPTERS / "fide_swiss" / "Worker.java")

    # Sealed classes across packages require all of them to be in one module.
    module_info = source / "module-info.java"
    module_info.write_text("module fideswiss {}\n", encoding="utf-8")

    options = ("--release", "25", "-encoding", "utf-8", "-d", classes)
    run("javac", *options, module_info, *java_files)


def build_jar(source: Path, classes: Path) -> None:
    """Pack the classes and resources into a runnable JAR."""
    contents: list[str | Path] = ["-C", classes, "."]
    for module in MODULES:
        resources = source / module / "src/main/resources"
        if resources.is_dir():
            contents += ["-C", resources, "."]

    BIN.mkdir(parents=True, exist_ok=True)
    jar = BIN / "fide-swiss-adapter.jar"
    run("jar", "--create", "--file", jar, "--main-class", MAIN_CLASS, *contents)


def main() -> None:
    """Install the engine."""
    source = fetch_source("fide-swiss", URL, REVISION)
    classes = source / "classes"
    compile_classes(source, classes)
    build_jar(source, classes)


if __name__ == "__main__":
    main()
