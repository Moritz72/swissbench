from install.common import install_python_packages

PACKAGES = ("py4swiss==0.6.0",)


def main() -> None:
    """Install the engine."""
    install_python_packages("py4swiss", *PACKAGES)


if __name__ == "__main__":
    main()
