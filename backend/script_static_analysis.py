"""Conservative, non-executing lexical checks for JavaScript and TypeScript."""
from __future__ import annotations

from typing import Any


def analyze_javascript(source: str, path: str) -> list[dict[str, Any]]:
    """Check delimiter balance and terminated comments/strings; not a full JS/TS parser."""
    findings: list[dict[str, Any]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[tuple[str, int, int]] = []
    quote: str | None = None
    quote_at = (1, 1)
    comment: str | None = None
    comment_at = (1, 1)
    escaped = False
    line = column = 1
    i = 0
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if comment == "line":
            if ch == "\n":
                comment = None
        elif comment == "block":
            if ch == "*" and nxt == "/":
                comment = None
                i += 2
                column += 2
                continue
        elif quote:
            if escaped:
                escaped = False
            elif ch == "\\\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "/" and nxt == "/":
            comment = "line"
            comment_at = (line, column)
            i += 2
            column += 2
            continue
        elif ch == "/" and nxt == "*":
            comment = "block"
            comment_at = (line, column)
            i += 2
            column += 2
            continue
        elif ch in ("'", '"', "`"):
            quote = ch
            quote_at = (line, column)
        elif ch in "([{":
            stack.append((ch, line, column))
        elif ch in ")]}":
            if not stack or stack[-1][0] != pairs[ch]:
                findings.append({"path": path, "line": line, "column": column,
                                 "severity": "error", "code": "JS-UNMATCHED-CLOSE",
                                 "message": f"Closing delimiter {ch!r} has no matching opener.",
                                 "fix_suggestion": "Review JavaScript/TypeScript bracket and block structure."})
            else:
                stack.pop()
        if ch == "\n":
            line += 1
            column = 1
        else:
            column += 1
        i += 1
    if quote:
        findings.append({"path": path, "line": quote_at[0], "column": quote_at[1],
                         "severity": "error", "code": "JS-UNTERMINATED-STRING",
                         "message": "JavaScript/TypeScript string or template literal is not terminated.",
                         "fix_suggestion": "Close the quoted string or template literal and review escaping."})
    if comment == "block":
        findings.append({"path": path, "line": comment_at[0], "column": comment_at[1],
                         "severity": "error", "code": "JS-UNTERMINATED-COMMENT",
                         "message": "JavaScript/TypeScript block comment is not terminated.",
                         "fix_suggestion": "Add the missing */ comment terminator."})
    for opener, open_line, open_column in stack:
        findings.append({"path": path, "line": open_line, "column": open_column,
                         "severity": "error", "code": "JS-UNCLOSED-OPEN",
                         "message": f"Opening delimiter {opener!r} is not closed.",
                         "fix_suggestion": "Add the matching closing delimiter."})
    return findings
