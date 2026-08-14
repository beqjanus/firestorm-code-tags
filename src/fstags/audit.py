"""Join changed-line data to tag-parser results."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath

from .diff import FileDiff
from .git import GitRepository
from .tags import TagIssue, parse_tags


@dataclass(frozen=True)
class Finding:
    side: str
    line: int
    status: str
    tag: str | None = None


@dataclass(frozen=True)
class FileAudit:
    path: PurePosixPath
    findings: tuple[Finding, ...]
    issues: tuple[TagIssue, ...]
    binary: bool = False


def audit_file(repository: GitRepository, diff: FileDiff) -> FileAudit:
    current_result = None
    head_result = None
    issues: list[TagIssue] = []

    if diff.new_path is not None:
        current = repository.working_text(diff.new_path)
        if current is not None:
            current_result = parse_tags(diff.new_path, current)
            issues.extend(current_result.issues)
    if diff.old_path is not None:
        old = repository.head_text(diff.old_path)
        if old is not None:
            head_result = parse_tags(diff.old_path, old)
            if diff.new_path is None:
                issues.extend(head_result.issues)

    findings: list[Finding] = []
    for hunk in diff.hunks:
        for changed in hunk.changed_lines:
            if changed.kind == "add":
                line = changed.new_line
                parsed = current_result
                side = "+"
            else:
                line = changed.old_line
                parsed = head_result
                side = "-"
            assert line is not None
            tag = parsed.tag_at(line) if parsed is not None else None
            findings.append(
                Finding(
                    side,
                    line,
                    "INSIDE_FS_BLOCK" if tag else "NEEDS_CLASSIFICATION",
                    tag.label if tag else None,
                )
            )
    return FileAudit(diff.display_path, tuple(findings), tuple(issues), diff.binary)


def audit(repository: GitRepository, diffs: list[FileDiff]) -> list[FileAudit]:
    return [audit_file(repository, diff) for diff in diffs]

