from importlib.metadata import version


# The version lives in pyproject.toml only (`uv version`, `just release`).
__version__ = version("wagtail-command-palette")
