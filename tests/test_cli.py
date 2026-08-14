from pathlib import Path, PurePosixPath

from fstags.audit import FileAudit, Finding
from fstags.cli import render
from fstags.tags import TagIssue


def test_render_summary_and_ranges() -> None:
    report = FileAudit(
        PurePosixPath("example.cpp"),
        (
            Finding("+", 10, "INSIDE_FS_BLOCK", "<FS:Beq>"),
            Finding("+", 11, "INSIDE_FS_BLOCK", "<FS:Beq>"),
            Finding("-", 20, "NEEDS_CLASSIFICATION"),
        ),
        (),
    )
    output = render([report], [Path("new.cpp")])
    assert "+10-11" in output
    assert "INSIDE_FS_BLOCK <FS:Beq>" in output
    assert "1 changed line requires ownership/tag classification" in output
    assert "new.cpp" in output


def test_render_malformed_tag() -> None:
    report = FileAudit(
        PurePosixPath("example.cpp"),
        (),
        (TagIssue(4, "unclosed tag <FS>"),),
    )
    assert "MALFORMED_TAG" in render([report], [])
