from install.common import install_python_packages

PACKAGES = ("gacrux==1.12.66", "python-dateutil==2.9.0.post0")


def main() -> None:
    """Install the engine."""
    install_python_packages("gacrux", *PACKAGES)


if __name__ == "__main__":
    main()
