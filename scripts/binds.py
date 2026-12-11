"""Typed wrappers around the external tools used by the automation scripts."""

import os
from pathlib import Path
from typing import Self

from proclet import Bind, Command, CommandNotFound

from scripts.utils import fatal


class _StreamingBind(Bind):
    """Bind whose operations stream their output to the current process."""

    def _run(self, *args: str) -> Command:
        """
        Args:
            *args: the operation's arguments.

        Returns:
            a fresh command inheriting stdout and stderr.
        """
        return self._command(*args).inherit_out()


class Git(_StreamingBind):
    """Git operations used by the release flow."""

    def __init__(self) -> None:
        """Resolve `git` or raise `CommandNotFound`."""
        super().__init__("git")

    def checkout_new_branch(self, name: str) -> None:
        """
        Create a branch and switch to it.
        Args:
            name: branch name.
        """
        self._run("checkout", "-b", name).exec()

    def add(self, *paths: Path) -> None:
        """
        Stage files.
        Args:
            *paths: files to stage.
        """
        self._run("add", *(path.as_posix() for path in paths)).exec()

    def commit(self, message: str) -> None:
        """
        Commit the staged changes, skipping the pre-commit hooks.
        Args:
            message: commit message.
        """
        self._run("commit", "-m", message, "--no-verify").exec()

    def push(self, ref: str) -> None:
        """
        Push a branch or a tag to `origin`.
        Args:
            ref: branch or tag name.
        """
        self._run("push", "origin", ref).exec()

    def tag(self, name: str) -> None:
        """
        Create a lightweight tag on `HEAD`.
        Args:
            name: tag name.
        """
        self._run("tag", name).exec()

    def delete_tag(self, name: str) -> None:
        """
        Delete a local tag.
        Args:
            name: tag name.
        """
        self._run("tag", "-d", name).exec()


class Gh(_StreamingBind):
    """GitHub CLI operations used by the release flow."""

    def __init__(self) -> None:
        """Resolve `gh` or raise `CommandNotFound`."""
        super().__init__("gh")

    def create_pr(self, head: str, base: str = "main") -> None:
        """
        Open a pull request, with title and body filled from the commits.
        Args:
            head: branch to merge.
            base: branch to merge into.
        """
        self._run("pr", "create", "--fill", f"--base={base}", f"--head={head}").exec()

    def create_release(self, tag: str, title: str, assets: list[Path]) -> None:
        """
        Publish a release marked as latest, with generated notes.
        Args:
            tag: existing tag to release.
            title: release title.
            assets: files to attach to the release.
        """
        self._run(
            "release",
            "create",
            "--generate-notes",
            "--latest",
            f"--title={title}",
            tag,
            *(asset.as_posix() for asset in assets),
        ).exec()


class Uv(_StreamingBind):
    """uv operations, run without `UV_FROZEN` and `UV_LOCKED` so the lockfile can change."""

    def __init__(self) -> None:
        """Resolve `uv` or raise `CommandNotFound`."""
        super().__init__("uv")
        # Allow uv to update the lockfile, whatever the caller's settings
        self.env(
            {
                key: value
                for key, value in os.environ.items()
                if key not in ("UV_FROZEN", "UV_LOCKED")
            }
        )

    def lock(self) -> None:
        """Refresh `uv.lock`."""
        self._run("lock").exec()


class PyInstaller(_StreamingBind):
    """PyInstaller, to bundle temply into a standalone binary."""

    def __init__(self) -> None:
        """Resolve `pyinstaller` or raise `CommandNotFound`."""
        super().__init__("pyinstaller")

    def build(self, spec: Path) -> None:
        """
        Build a bundle, overwriting any previous one.
        Args:
            spec: PyInstaller spec file.
        """
        self._run("--noconfirm", spec.as_posix()).exec()


class Tar(_StreamingBind):
    """tar, to create release tarballs."""

    def __init__(self) -> None:
        """Resolve `tar` or raise `CommandNotFound`."""
        super().__init__("tar")

    def create_archive(self, archive: Path, source_dir: Path) -> None:
        """
        Create a gzipped tarball of a directory's content.
        Args:
            archive: tarball to create.
            source_dir: directory whose content is archived, at the tarball root.
        """
        self._run("-C", source_dir.as_posix(), "-czf", archive.as_posix(), "./").exec()


class PreCommit(_StreamingBind):
    """pre-commit, to manage the git hooks."""

    def __init__(self) -> None:
        """Resolve `pre-commit` or raise `CommandNotFound`."""
        super().__init__("pre-commit")

    def install(self) -> None:
        """Install the git hooks in the repository."""
        self._run("install").exec()


class Temply(_StreamingBind):
    """A built temply binary, to smoke test the bundle."""

    def __init__(self, binary: Path) -> None:
        """
        Args:
            binary: path to the temply binary.
        """
        super().__init__(binary)

    def version(self) -> None:
        """Print the binary's version."""
        self._run("--version").exec()

    def render(self, template: str, env: dict[str, str]) -> str:
        """
        Render a template given on stdin.
        Args:
            template: template content.
            env: variables to render with, the only environment besides `PATH`.

        Returns:
            the rendered output.
        """
        return (
            self._command()
            .stdin(template)
            .env({"PATH": os.environ.get("PATH", ""), **env})
            .output()
            .stdout
        )


class ContainerBackend(_StreamingBind):
    """A container engine: docker or podman."""

    def __init__(self, name: str) -> None:
        """
        Resolve a container engine or raise `CommandNotFound`.
        Args:
            name: engine binary, `docker` or `podman`.
        """
        super().__init__(name)
        self.name = name
        if name == "podman":
            self.env({**os.environ, "BUILDAH_FORMAT": "docker"})

    @classmethod
    def detect(cls) -> Self:
        """
        Find an installed container engine, preferring docker, or die.

        Returns:
            the first engine found.
        """
        for name in ("docker", "podman"):
            try:
                return cls(name)
            except CommandNotFound:
                continue
        fatal("Unable to find a suitable container backend: docker or podman")

    def run(self, *args: str) -> None:
        """
        Run a container.
        Args:
            *args: `run` options, image and container command.
        """
        self._run("run", *args).exec()
