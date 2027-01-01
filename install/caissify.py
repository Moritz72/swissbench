from install.common import install_python_packages

PACKAGES = ("caissify-pairings==0.8.0",)


def main() -> None:
    """Install the engine."""
    install_python_packages("caissify", *PACKAGES)


if __name__ == "__main__":
    main()
