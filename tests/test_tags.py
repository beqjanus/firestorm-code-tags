from pathlib import PurePosixPath

from fstags.tags import parse_tags


def parse_cpp(source: str):
    return parse_tags(PurePosixPath("example.cpp"), source)


def test_cpp_line_outside_block() -> None:
    result = parse_cpp("int unchanged;\nint changed;\n")
    assert result.tag_at(2) is None
    assert result.issues == ()


def test_cpp_line_inside_plain_block() -> None:
    result = parse_cpp("// <FS> reason\nint changed;\n// </FS>\n")
    assert result.tag_at(2).label == "<FS>"
    assert result.issues == ()


def test_cpp_block_comment_form() -> None:
    result = parse_cpp("/* <FS:Beq> reason */\nint changed;\n/* </FS:Beq> */\n")
    assert result.tag_at(2).label == "<FS:Beq>"
    assert result.issues == ()


def test_attributed_block_and_issue_metadata() -> None:
    result = parse_cpp(
        "// <FS:Beq> [FIRE-23456] explain\n"
        "bool fixed = true;\n"
        "// </FS:Beq> [FIRE-23456]\n"
    )
    tag = result.tag_at(2)
    assert tag.author == "Beq"
    assert tag.metadata == "[FIRE-23456] explain"
    assert result.issues == ()


def test_sanctioned_trailing_closing_tag_is_shorthand() -> None:
    result = parse_cpp("bool fixed = true; // </FS:Beq> [FIRE-23456] explain\n")
    tag = result.tag_at(1)
    assert tag is not None
    assert tag.kind == "shorthand"
    assert result.issues == ()


def test_real_world_self_closing_shorthand() -> None:
    result = parse_cpp('#include "thing.h" // <FS:ND/> For the feature\n')
    assert result.tag_at(1).kind == "shorthand"
    assert result.issues == ()


def test_trailing_open_tag_without_slash_is_treated_as_one_line() -> None:
    result = parse_cpp('#include "thing.h" // <FS:Ansariel> Legacy bake\nint outside;\n')
    assert result.tag_at(1).kind == "shorthand"
    assert result.tag_at(2) is None
    assert result.issues == ()


def test_xml_region() -> None:
    result = parse_tags(
        PurePosixPath("panel.xml"),
        "<!-- <FS:Zi> [FIRE-1] -->\n<button />\n<!-- </FS:Zi> -->\n",
    )
    assert result.tag_at(2).label == "<FS:Zi>"
    assert result.issues == ()


def test_tag_text_in_cpp_string_is_ignored() -> None:
    result = parse_cpp('const char* text = "// <FS:Nope>";\nint outside;\n')
    assert result.tag_at(2) is None
    assert result.issues == ()


def test_unbalanced_and_mismatched_tags_are_reported() -> None:
    unexpected = parse_cpp("// </FS:Beq>\n")
    unclosed = parse_cpp("// <FS:Beq>\nint value;\n")
    mismatch = parse_cpp("// <FS:Beq>\nint value;\n// </FS:ND>\n")

    assert "unexpected closing" in unexpected.issues[0].message
    assert "unclosed tag" in unclosed.issues[0].message
    assert "does not match" in mismatch.issues[0].message
