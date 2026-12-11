import sys

from scripts.binds import PyInstaller, Tar, Temply
from scripts.utils import Constants, fatal, normalized_arch, project_version

SMOKE_TEMPLATE = (
    "{{ (JSON_VAR | from_json).a | to_json }}\n"
    "{{ (YAML_VAR | from_yaml).b | to_yaml }}\n"
    "{% for key, value in environment('SMOKE_') %}{{ key }}={{ value }}{% endfor %}\n"
)
SMOKE_ENV = {"JSON_VAR": '{"a": [1, "é"]}', "YAML_VAR": "b: c", "SMOKE_D": "e"}
# The newline after the last block tag is removed by trim_blocks
SMOKE_EXPECTED = '[1, "é"]\nc\nD=e'


def run() -> None:
    version = project_version()
    arch = normalized_arch()

    # Build standalone bundle
    PyInstaller().build(Constants.PYINSTALLER_SPEC_PATH)

    # Check temply bundle is working, including modules only loaded when rendering
    bundle_path = Constants.DIST_PATH / "temply"
    temply = Temply(bundle_path / "temply")
    temply.version()
    rendering = temply.render(SMOKE_TEMPLATE, SMOKE_ENV)
    if rendering != SMOKE_EXPECTED:
        fatal(
            f"Bundle rendering mismatch:\nexpected: {SMOKE_EXPECTED!r}\n"
            f"got: {rendering!r}"
        )

    # Create a tarball
    tarball_path = (
        Constants.DIST_PATH / f"temply-{version}-{sys.platform}-{arch}.tar.gz"
    )
    Tar().create_archive(tarball_path, bundle_path)
    print(f"Created {tarball_path}")
