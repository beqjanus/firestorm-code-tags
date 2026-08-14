from fstags.diff import parse_unified_diff


def test_parse_changed_file_and_hunk() -> None:
    diff = """diff --git a/example.cpp b/example.cpp
index 1111111..2222222 100644
--- a/example.cpp
+++ b/example.cpp
@@ -2,2 +2,3 @@
-old line
+new line
 context
+another line
"""
    files = parse_unified_diff(diff)

    assert len(files) == 1
    assert files[0].display_path.as_posix() == "example.cpp"
    assert [(line.kind, line.old_line, line.new_line) for line in files[0].hunks[0].lines] == [
        ("delete", 2, None),
        ("add", None, 2),
        ("context", 3, 3),
        ("add", None, 4),
    ]


def test_parse_new_and_deleted_files() -> None:
    diff = """diff --git a/new.cpp b/new.cpp
new file mode 100644
--- /dev/null
+++ b/new.cpp
@@ -0,0 +1 @@
+new
diff --git a/old.cpp b/old.cpp
deleted file mode 100644
--- a/old.cpp
+++ /dev/null
@@ -1 +0,0 @@
-old
"""
    files = parse_unified_diff(diff)

    assert files[0].old_path is None
    assert files[0].new_path.as_posix() == "new.cpp"
    assert files[1].old_path.as_posix() == "old.cpp"
    assert files[1].new_path is None


def test_empty_diff_has_no_files() -> None:
    assert parse_unified_diff("") == []

