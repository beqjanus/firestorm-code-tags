"""Comment extraction for XML source."""

from __future__ import annotations


class XmlDialect:
    def comments(self, lines: list[str]) -> list[list[tuple[str, bool]]]:
        result: list[list[tuple[str, bool]]] = []
        in_comment = False
        for line in lines:
            spans: list[tuple[str, bool]] = []
            index = 0
            code_seen = False
            while index < len(line):
                if in_comment:
                    end = line.find("-->", index)
                    if end < 0:
                        spans.append((line[index:], code_seen))
                        index = len(line)
                    else:
                        spans.append((line[index:end], code_seen))
                        index = end + 3
                        in_comment = False
                    continue
                start = line.find("<!--", index)
                if start < 0:
                    if line[index:].strip():
                        code_seen = True
                    break
                if line[index:start].strip():
                    code_seen = True
                in_comment = True
                index = start + 4
            result.append(spans)
        return result

