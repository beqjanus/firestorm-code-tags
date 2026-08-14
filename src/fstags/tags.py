"""Dialect-aware parsing of existing Firestorm tag regions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePath
import re

from .dialects import dialect_for


_TAG_RE = re.compile(
    r"<(?P<close>/)?FS(?::(?P<author>[^>/]+))?(?P<self>/)?>",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Tag:
    kind: str
    label: str
    author: str | None
    metadata: str
    line: int


@dataclass(frozen=True)
class TagIssue:
    line: int
    message: str


@dataclass(frozen=True)
class TagParseResult:
    """One-based line membership and structural parser findings."""

    membership: tuple[Tag | None, ...]
    issues: tuple[TagIssue, ...]

    def tag_at(self, line: int) -> Tag | None:
        if 1 <= line < len(self.membership):
            return self.membership[line]
        return None


def parse_tags(path: PurePath, text: str) -> TagParseResult:
    """Parse FS regions from source using the dialect selected by ``path``."""

    lines = text.splitlines()
    dialect = dialect_for(path)
    membership: list[Tag | None] = [None] * (len(lines) + 1)
    if dialect is None:
        return TagParseResult(tuple(membership), ())

    stack: list[Tag] = []
    issues: list[TagIssue] = []
    for line_number, spans in enumerate(dialect.comments(lines), start=1):
        if stack:
            membership[line_number] = stack[-1]
        for comment, code_before in spans:
            matches = list(_TAG_RE.finditer(comment))
            for index, match in enumerate(matches):
                author = match.group("author")
                label = match.group(0)
                metadata_end = matches[index + 1].start() if index + 1 < len(matches) else len(comment)
                metadata = comment[match.end() : metadata_end].strip()
                is_close = bool(match.group("close"))
                is_shorthand = bool(match.group("self")) or (code_before and not is_close)
                tag = Tag(
                    kind="close" if is_close else ("shorthand" if is_shorthand else "open"),
                    label=label,
                    author=author.strip() if author else None,
                    metadata=metadata,
                    line=line_number,
                )

                if is_shorthand:
                    membership[line_number] = tag
                elif not is_close:
                    stack.append(tag)
                    membership[line_number] = tag
                elif stack:
                    opening = stack.pop()
                    membership[line_number] = opening
                    if author and opening.author and author.casefold() != opening.author.casefold():
                        issues.append(
                            TagIssue(
                                line_number,
                                f"closing {label} does not match {opening.label} from line {opening.line}",
                            )
                        )
                elif code_before:
                    # CONTRIBUTING.md sanctions a trailing closing tag as a
                    # single-line annotation. With no open region, it is not
                    # an unmatched close.
                    membership[line_number] = Tag(
                        "shorthand", label, tag.author, metadata, line_number
                    )
                else:
                    issues.append(TagIssue(line_number, f"unexpected closing tag {label}"))

    for opening in stack:
        issues.append(TagIssue(opening.line, f"unclosed tag {opening.label}"))
    return TagParseResult(tuple(membership), tuple(issues))
