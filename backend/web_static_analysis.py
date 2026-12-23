"""Small, non-executing structural checks for HTML and CSS."""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Any


class _TagChecker(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    OPTIONAL = {"p", "li", "dt", "dd", "rt", "rp", "optgroup", "option", "colgroup", "thead", "tbody", "tfoot", "tr", "td", "th"}

    def __init__(self, path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.path = path
        self.stack: list[tuple[str, int]] = []
        self.items: list[dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag not in self.VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        for pos in range(len(self.stack) - 1, -1, -1):
            if self.stack[pos][0] == tag:
                for unclosed, line in self.stack[pos + 1:]:
                    if unclosed not in self.OPTIONAL:
                        self.items.append({"path": self.path, "line": line, "column": 1,
                                           "severity": "warning", "code": "HTML-UNCLOSED-TAG",
                                           "message": f"Opening <{unclosed}> tag was not closed before </{tag}>.",
                                           "fix_suggestion": f"Close </{unclosed}> before closing </{tag}>."})
                del self.stack[pos:]
                return
        self.items.append({"path": self.path, "line": self.getpos()[0], "column": self.getpos()[1] + 1,
                           "severity": "warning", "code": "HTML-UNMATCHED-END",
                           "message": f"Closing tag </{tag}> has no matching open tag.",
                           "fix_suggestion": "Review element nesting and remove an extra closing tag if appropriate."})

    def finish(self) -> list[dict[str, Any]]:
        for tag, line in self.stack:
            if tag not in self.OPTIONAL:
                self.items.append({"path": self.path, "line": line, "column": 1,
                                   "severity": "warning", "code": "HTML-UNCLOSED-TAG",
                                   "message": f"Opening <{tag}> tag has no matching closing tag.",
                                   "fix_suggestion": f"Add </{tag}> if this element should contain following markup."})
        return self.items


def analyze_html(source: str, path: str) -> list[dict[str, Any]]:
    parser = _TagChecker(path)
    try:
        parser.feed(source)
        parser.close()
    except Exception:
        return [{"path": path, "line": 1, "column": 1, "severity": "warning",
                 "code": "HTML-PARSE", "message": "HTML parser could not finish this document.",
                 "fix_suggestion": "Review malformed markup."}]
    return parser.finish()


def analyze_css(source: str, path: str) -> list[dict[str, Any]]:
    """Check balanced CSS delimiters and terminated strings/comments."""
    result: list[dict[str, Any]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[tuple[str, int, int]] = []
    quote: str | None = None
    quote_at = (1, 1)
    comment = False
    comment_at = (1, 1)
    escaped = False
    line = column = 1
    i = 0
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if comment:
            if ch == "*" and nxt == "/":
                comment = False
                i += 2
                column += 2
                continue
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "/" and nxt == "*":
            comment = True
            comment_at = (line, column)
            i += 2
            column += 2
            continue
        elif ch in ("'", '"'):
            quote = ch
            quote_at = (line, column)
        elif ch in "([{":
            stack.append((ch, line, column))
        elif ch in ")]}":
            if not stack or stack[-1][0] != pairs[ch]:
                result.append({"path": path, "line": line, "column": column, "severity": "error",
                               "code": "CSS-UNMATCHED-CLOSE",
                               "message": f"Closing delimiter {ch!r} has no matching opener.",
                               "fix_suggestion": "Review CSS braces, brackets and parentheses."})
            else:
                stack.pop()
        if ch == "\n":
            line += 1
            column = 1
        else:
            column += 1
        i += 1
    if quote:
        result.append({"path": path, "line": quote_at[0], "column": quote_at[1], "severity": "error",
                       "code": "CSS-UNTERMINATED-STRING", "message": "CSS string is not terminated.",
                       "fix_suggestion": "Close the quoted CSS string or correct its escaping."})
    if comment:
        result.append({"path": path, "line": comment_at[0], "column": comment_at[1], "severity": "error",
                       "code": "CSS-UNTERMINATED-COMMENT", "message": "CSS block comment is not terminated.",
                       "fix_suggestion": "Add the missing */ comment terminator."})
    for opener, open_line, open_column in stack:
        result.append({"path": path, "line": open_line, "column": open_column, "severity": "error",
                       "code": "CSS-UNCLOSED-OPEN",
                       "message": f"Opening delimiter {opener!r} is not closed.",
                       "fix_suggestion": "Add the matching closing delimiter."})
    return result
