"""Git worktree access. No tagging policy belongs in this module."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import subprocess

from .diff import FileDiff, parse_unified_diff


class GitError(RuntimeError):
    """Raised when repository discovery or Git data acquisition fails."""


@dataclass(frozen=True)
class GitRepository:
    root: Path

    @classmethod
    def discover(cls, start: Path) -> GitRepository:
        result = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            detail = result.stderr.strip() or "not inside a Git worktree"
            raise GitError(detail)
        return cls(Path(result.stdout.strip()).resolve())

    def _run(self, args: list[str], *, text: bool = True) -> subprocess.CompletedProcess:
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=text,
            encoding="utf-8" if text else None,
            errors="replace" if text else None,
            check=False,
        )
        if result.returncode != 0:
            stderr = result.stderr if text else result.stderr.decode("utf-8", "replace")
            raise GitError(stderr.strip() or f"git {' '.join(args)} failed")
        return result

    def uncommitted_diff(self) -> list[FileDiff]:
        """Return staged plus unstaged tracked changes relative to ``HEAD``."""

        head = subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if head.returncode == 0:
            baseline = "HEAD"
        else:
            # Compute, but do not write, the empty tree object. Unlike a fixed
            # SHA-1 constant this also works in SHA-256 repositories.
            empty = subprocess.run(
                ["git", "-C", str(self.root), "hash-object", "-t", "tree", "--stdin"],
                input=b"",
                capture_output=True,
                check=False,
            )
            if empty.returncode != 0:
                raise GitError(empty.stderr.decode("utf-8", "replace").strip())
            baseline = empty.stdout.decode("ascii").strip()
        result = self._run(
            [
                "-c",
                "core.quotePath=false",
                "diff",
                "--no-ext-diff",
                "--no-color",
                "--no-renames",
                "--unified=3",
                baseline,
                "--",
            ]
        )
        return parse_unified_diff(result.stdout)

    def untracked_files(self) -> list[PurePosixPath]:
        result = self._run(["ls-files", "--others", "--exclude-standard", "-z"], text=False)
        return [
            PurePosixPath(value.decode("utf-8", "surrogateescape"))
            for value in result.stdout.split(b"\0")
            if value
        ]

    def working_text(self, path: PurePosixPath) -> str | None:
        candidate = self.root.joinpath(*path.parts)
        try:
            return candidate.read_text(encoding="utf-8", errors="replace")
        except (OSError, UnicodeError):
            return None

    def head_text(self, path: PurePosixPath) -> str | None:
        result = subprocess.run(
            ["git", "-C", str(self.root), "show", f"HEAD:{path.as_posix()}"],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0 or b"\0" in result.stdout:
            return None
        return result.stdout.decode("utf-8", "replace")
