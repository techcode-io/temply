import platform
import sys
import tomllib
from pathlib import Path
from typing import Final, NoReturn


class Constants:
    """All constants"""

    DIST_PATH: Final[Path] = Path("dist")
    PYINSTALLER_SPEC_PATH: Final[Path] = Path("distributions/tarball/temply.spec")
    NFPM_CONFIG_PATH: Final[Path] = Path("distributions/packages/nfpm.yaml")
    PYPROJECT_PATH: Final[Path] = Path("pyproject.toml")
    TEMPLY_INIT_PATH: Final[Path] = Path("src/temply/__init__.py")
    UV_LOCK_PATH: Final[Path] = Path("uv.lock")
    SUPPORTED_ARCHS: Final[frozenset[str]] = frozenset({"amd64", "arm64"})


def fatal(msg: str, err: Exception | None = None) -> NoReturn:
    """Print error message on stderr and die."""
    print(msg, file=sys.stderr)
    if err:
        print(err, file=sys.stderr)
    sys.exit(1)


def project_version() -> str:
    """
    Returns:
        current project version (e.g. `1.2.3` or `1.2.4-dev`).
    """
    try:
        with Constants.PYPROJECT_PATH.open("rb") as pyproject:
            return tomllib.load(pyproject)["project"]["version"]
    except (OSError, tomllib.TOMLDecodeError, KeyError) as err:
        fatal(f"Unable to read version from `{Constants.PYPROJECT_PATH}`", err)


def normalized_arch() -> str:
    """
    Returns:
        current machine architecture using debian naming (amd64, arm64).
    """
    arch = platform.machine().lower()
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(arch, arch)
    if arch not in Constants.SUPPORTED_ARCHS:
        fatal(f"Unsupported architecture `{arch}`")
    return arch
