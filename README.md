# firestorm-code-tags

`firestorm-code-tags` is the beginning of an auditing tool for the Firestorm
Viewer's `<FS>` source annotations. Its installed command is `fs-tags`.

## Current status

Milestone 1 is deliberately conservative and audit-only. The tool examines all
tracked staged and unstaged changes relative to `HEAD`, parses their unified
diff, and reports whether each added or deleted line is already in a recognised
Firestorm region. It also reports untracked files separately. It never rewrites
source files.

Lines outside an existing region are reported as `NEEDS_CLASSIFICATION`. That
status is informational in this milestone: the tool does not yet know whether
the affected code is maintained upstream or owned by Firestorm, RLV, or
OpenSim. Malformed or unbalanced tags are audit findings.

Recognised syntax is based on Firestorm's `CONTRIBUTING.md` and representative
viewer sources. It includes ordinary and attributed blocks, optional trailing
metadata, documented trailing closing-tag shorthand, the real-world
self-closing shorthand, C/C++ comments, and XML comments.

## Development

Python 3.10 or newer and the system `git` executable are required.

```bash
python -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -e '.[test]'
pytest
```

Run either alias from anywhere inside the Git worktree to inspect the current
repository:

```bash
fs-tags
fs-tags check
```

Exit status `0` means the audit ran and found no malformed tag structure. A
`NEEDS_CLASSIFICATION` result does not currently change that status. Exit `1`
means malformed/unbalanced tags were found in an affected file, and exit `2`
means the command could not run (for example, outside a Git worktree).

## Limitations and direction

This milestone only analyses tracked, textual uncommitted changes relative to
`HEAD`. Binary files and untracked files are not tag-analysed. Comment lexing is
intentionally small and currently supports C/C++-family and XML files; other
dialects can be added independently of Git handling.

Future milestones can add history-aware provenance and ownership, more scopes
(commits, ranges, and branches), richer policy auditing, and finally a separate
safe transformation layer. None of those decisions or source-editing features
are implemented yet.

