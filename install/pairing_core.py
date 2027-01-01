from install.common import install_python_packages

PACKAGES = ("pairing-core==0.4.1",)


def main() -> None:
    """Install the engine."""
    install_python_packages("pairing_core", *PACKAGES)


if __name__ == "__main__":
    main()
