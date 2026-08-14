from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from fstags.audit import audit
from fstags.git import GitError, GitRepository


def run(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repository(tmp_path: Path) -> GitRepository:
    run(tmp_path, "init", "-q")
    run(tmp_path, "config", "user.email", "tests@example.invalid")
    run(tmp_path, "config", "user.name", "Test User")
    write(tmp_path / "example.cpp", "int one = 1;\nint two = 2;\nint three = 3;\n")
    run(tmp_path, "add", "example.cpp")
    run(tmp_path, "commit", "-qm", "initial")
    return GitRepository.discover(tmp_path)


def changed_texts(repository: GitRepository) -> list[str]:
    return [
        line.text
        for file in repository.uncommitted_diff()
        for hunk in file.hunks
        for line in hunk.changed_lines
    ]


def test_no_changes(repository: GitRepository) -> None:
    assert repository.uncommitted_diff() == []


def test_unstaged_changes(repository: GitRepository) -> None:
    write(repository.root / "example.cpp", "int one = 10;\nint two = 2;\nint three = 3;\n")
    assert {"int one = 1;", "int one = 10;"} <= set(changed_texts(repository))


def test_staged_changes(repository: GitRepository) -> None:
    write(repository.root / "example.cpp", "int one = 1;\nint two = 20;\nint three = 3;\n")
    run(repository.root, "add", "example.cpp")
    assert {"int two = 2;", "int two = 20;"} <= set(changed_texts(repository))


def test_combined_staged_and_unstaged_changes(repository: GitRepository) -> None:
    write(repository.root / "example.cpp", "int one = 10;\nint two = 2;\nint three = 3;\n")
    run(repository.root, "add", "example.cpp")
    write(repository.root / "example.cpp", "int one = 10;\nint two = 2;\nint three = 30;\n")
    texts = set(changed_texts(repository))
    assert {"int one = 10;", "int three = 30;"} <= texts


def test_audit_uses_worktree_for_additions_and_head_for_deletions(
    repository: GitRepository,
) -> None:
    write(
        repository.root / "example.cpp",
        "// <FS:Beq>\nint one = 10;\n// </FS:Beq>\nint three = 3;\n",
    )
    reports = audit(repository, repository.uncommitted_diff())
    added = [finding for finding in reports[0].findings if finding.side == "+"]
    deleted = [finding for finding in reports[0].findings if finding.side == "-"]

    assert any(finding.status == "INSIDE_FS_BLOCK" for finding in added)
    assert all(finding.status == "NEEDS_CLASSIFICATION" for finding in deleted)


def test_untracked_files_are_separate(repository: GitRepository) -> None:
    write(repository.root / "new.cpp", "int value;\n")
    assert repository.untracked_files() == [Path("new.cpp")]
    assert repository.uncommitted_diff() == []


def test_discovery_fails_outside_repository(tmp_path: Path) -> None:
    with pytest.raises(GitError):
        GitRepository.discover(tmp_path)


def test_unborn_repository_uses_empty_tree(tmp_path: Path) -> None:
    run(tmp_path, "init", "-q")
    write(tmp_path / "first.cpp", "int first;\n")
    run(tmp_path, "add", "first.cpp")
    repository = GitRepository.discover(tmp_path)

    diffs = repository.uncommitted_diff()
    assert len(diffs) == 1
    assert diffs[0].old_path is None
    assert diffs[0].new_path == Path("first.cpp")
