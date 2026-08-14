"""Command-line interface for the milestone-1 audit."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .audit import FileAudit, Finding, audit
from .git import GitError, GitRepository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fs-tags",
        description="Audit uncommitted changes for existing Firestorm tag regions.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=["check"],
        help="run the audit (the default when omitted)",
    )
    return parser


def _ranges(findings: tuple[Finding, ...]) -> list[tuple[Finding, int]]:
    if not findings:
        return []
    groups: list[tuple[Finding, int]] = []
    start = previous = findings[0]
    for finding in findings[1:]:
        same = (
            finding.side == previous.side
            and finding.line == previous.line + 1
            and finding.status == previous.status
            and finding.tag == previous.tag
        )
        if not same:
            groups.append((start, previous.line))
            start = finding
        previous = finding
    groups.append((start, previous.line))
    return groups


def render(audits: list[FileAudit], untracked: list[object]) -> str:
    changed = audits
    lines = [f"Examining {len(changed)} changed file{'s' if len(changed) != 1 else ''}..."]
    inside = classification = 0
    for item in changed:
        lines.extend(["", item.path.as_posix()])
        if item.binary:
            lines.append("  BINARY  NOT_ANALYSED")
        elif not item.findings:
            lines.append("  NO_TEXTUAL_CHANGES")
        for finding, end in _ranges(item.findings):
            location = str(finding.line) if end == finding.line else f"{finding.line}-{end}"
            detail = f" {finding.tag}" if finding.tag else ""
            lines.append(f"  {finding.side}{location:<9} {finding.status}{detail}")
        for issue in item.issues:
            lines.append(f"  !{issue.line:<9} MALFORMED_TAG {issue.message}")
        inside += sum(finding.status == "INSIDE_FS_BLOCK" for finding in item.findings)
        classification += sum(
            finding.status == "NEEDS_CLASSIFICATION" for finding in item.findings
        )
    if untracked:
        lines.extend(["", "Untracked files (not analysed):"])
        lines.extend(f"  {path}" for path in untracked)
    issue_count = sum(len(item.issues) for item in audits)
    lines.extend(
        [
            "",
            "Summary:",
            f"  {inside} changed line{'s' if inside != 1 else ''} inside existing FS regions",
            f"  {classification} changed line{'s' if classification != 1 else ''} "
            f"{'requires' if classification == 1 else 'require'} ownership/tag classification",
            f"  {issue_count} malformed tag finding{'s' if issue_count != 1 else ''}",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    try:
        repository = GitRepository.discover(Path.cwd())
        audits = audit(repository, repository.uncommitted_diff())
        untracked = repository.untracked_files()
    except (GitError, OSError) as error:
        print(f"fs-tags: {error}", file=sys.stderr)
        return 2
    print(render(audits, untracked))
    return 1 if any(item.issues for item in audits) else 0


if __name__ == "__main__":
    raise SystemExit(main())
