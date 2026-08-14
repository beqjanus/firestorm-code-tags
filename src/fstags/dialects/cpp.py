"""Small stateful lexer for comments in C/C++-family source."""

from __future__ import annotations


class CppDialect:
    def comments(self, lines: list[str]) -> list[list[tuple[str, bool]]]:
        result: list[list[tuple[str, bool]]] = []
        in_block = False
        for line in lines:
            spans: list[tuple[str, bool]] = []
            index = 0
            code_seen = False
            while index < len(line):
                if in_block:
                    end = line.find("*/", index)
                    if end < 0:
                        spans.append((line[index:], code_seen))
                        index = len(line)
                    else:
                        spans.append((line[index:end], code_seen))
                        index = end + 2
                        in_block = False
                    continue
                if line.startswith("//", index):
                    spans.append((line[index + 2 :], code_seen))
                    break
                if line.startswith("/*", index):
                    in_block = True
                    index += 2
                    continue
                char = line[index]
                if char in {'"', "'"}:
                    quote = char
                    code_seen = True
                    index += 1
                    while index < len(line):
                        if line[index] == "\\":
                            index += 2
                        elif line[index] == quote:
                            index += 1
                            break
                        else:
                            index += 1
                    continue
                if not char.isspace() and char != "*":
                    code_seen = True
                index += 1
            result.append(spans)
        return result

