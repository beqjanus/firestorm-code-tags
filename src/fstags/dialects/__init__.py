"""Comment dialect selection for Firestorm tag parsing."""

from __future__ import annotations

from pathlib import PurePath
from typing import Protocol

from .cpp import CppDialect
from .xml import XmlDialect


class CommentDialect(Protocol):
    def comments(self, lines: list[str]) -> list[list[tuple[str, bool]]]:
        """Return ``(comment text, has code before comment)`` spans per line."""


_CPP_SUFFIXES = {
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inl",
    ".m", ".mm", ".glsl", ".vert", ".frag", ".cmake",
}
_XML_SUFFIXES = {".xml", ".xui"}


def dialect_for(path: PurePath) -> CommentDialect | None:
    suffix = path.suffix.lower()
    if suffix in _CPP_SUFFIXES or path.name == "CMakeLists.txt":
        return CppDialect()
    if suffix in _XML_SUFFIXES:
        return XmlDialect()
    return None


__all__ = ["CommentDialect", "dialect_for"]

