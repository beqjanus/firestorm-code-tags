"""Models and parsing for Git's unified diff output."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath
import re


@dataclass(frozen=True)
class DiffLine:
    """One content line in a unified diff hunk."""

    kind: str
    text: str
    old_line: int | None
    new_line: int | None


@dataclass
class DiffHunk:
    """A unified diff hunk and its content lines."""

    old_start: int
    old_count: int
    new_start: int
    new_count: int
    section: str = ""
    lines: list[DiffLine] = field(default_factory=list)

    @property
    def changed_lines(self) -> list[DiffLine]:
        return [line for line in self.lines if line.kind in {"add", "delete"}]


@dataclass
class FileDiff:
    """All hunks for one changed path."""

    old_path: PurePosixPath | None
    new_path: PurePosixPath | None
    hunks: list[DiffHunk] = field(default_factory=list)
    binary: bool = False

    @property
    def display_path(self) -> PurePosixPath:
        path = self.new_path or self.old_path
        assert path is not None
        return path


_HUNK_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: ?(.*))?$"
)


def _header_path(line: str, prefix: str) -> PurePosixPath | None:
    value = line[len(prefix) :]
    if value == "/dev/null":
        return None
    expected = "a/" if prefix == "--- " else "b/"
    if value.startswith(expected):
        value = value[2:]
    return PurePosixPath(value)


def parse_unified_diff(text: str) -> list[FileDiff]:
    """Parse unified output produced by :mod:`fstags.git`.

    Git is invoked with stable ``a/`` and ``b/`` prefixes and with renames
    disabled, keeping path handling here independent from repository access.
    """

    files: list[FileDiff] = []
    current: FileDiff | None = None
    hunk: DiffHunk | None = None
    old_line = new_line = 0

    for raw_line in text.splitlines():
        if raw_line.startswith("diff --git "):
            if current is not None:
                files.append(current)
            current = FileDiff(None, None)
            hunk = None
            continue
        if current is None:
            continue
        if raw_line.startswith("--- "):
            current.old_path = _header_path(raw_line, "--- ")
            continue
        if raw_line.startswith("+++ "):
            current.new_path = _header_path(raw_line, "+++ ")
            continue
        if raw_line.startswith("Binary files ") or raw_line == "GIT binary patch":
            current.binary = True
            continue
        match = _HUNK_RE.match(raw_line)
        if match:
            hunk = DiffHunk(
                old_start=int(match.group(1)),
                old_count=int(match.group(2) or 1),
                new_start=int(match.group(3)),
                new_count=int(match.group(4) or 1),
                section=match.group(5) or "",
            )
            current.hunks.append(hunk)
            old_line, new_line = hunk.old_start, hunk.new_start
            continue
        if hunk is None or raw_line == r"\ No newline at end of file":
            continue
        if raw_line.startswith("+"):
            hunk.lines.append(DiffLine("add", raw_line[1:], None, new_line))
            new_line += 1
        elif raw_line.startswith("-"):
            hunk.lines.append(DiffLine("delete", raw_line[1:], old_line, None))
            old_line += 1
        elif raw_line.startswith(" "):
            hunk.lines.append(DiffLine("context", raw_line[1:], old_line, new_line))
            old_line += 1
            new_line += 1

    if current is not None:
        files.append(current)
    return [file for file in files if file.old_path is not None or file.new_path is not None]

