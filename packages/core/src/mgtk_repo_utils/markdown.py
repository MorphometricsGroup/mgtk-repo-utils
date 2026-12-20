# SPDX-License-Identifier: Apache-2.0
"""Body reading shared by the tools: fenced code and ATX headings (design sections 9 and 18).

The reader is a strict subset of CommonMark, written for this tool as the frontmatter reader is
(section 6). `link-check`, the `field-or-h1` title of `issues-view` and `issues-roles` read the
body through it, so that every tool applies one fence rule.
"""

from __future__ import annotations

import re
from typing import NamedTuple

FENCE = re.compile(r"(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]|$)")


class Line(NamedTuple):
    index: int  # position in the list that was scanned, counted from 0
    text: str
    fenced: bool  # inside fenced code, or a fence line itself


def frontmatter_end(lines: list[str]) -> int:
    """Index after the closing `---` of a frontmatter block; 0 when there is none."""
    if lines and lines[0].rstrip() == "---":
        for index in range(1, len(lines)):
            if lines[index].rstrip() == "---":
                return index + 1
    return 0


def scan(lines: list[str]) -> list[Line]:
    """Every line with whether it is fenced code (section 18, Reading a body).

    A fence opens at a line whose text, after any leading whitespace, begins with three or more
    backticks or tildes, unless a backtick fence's rest of line holds a backtick. It closes at a
    line of the same character, at least as long, with nothing after it but whitespace. A fence
    left open runs to the last line.
    """
    scanned: list[Line] = []
    fence: tuple[str, int] | None = None
    for index, line in enumerate(lines):
        match = FENCE.match(line.lstrip())
        if fence is None:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)))
                scanned.append(Line(index, line, True))
            else:
                scanned.append(Line(index, line, False))
            continue
        scanned.append(Line(index, line, True))
        if (
            match
            and match.group(1)[0] == fence[0]
            and len(match.group(1)) >= fence[1]
            and not match.group(2).strip()
        ):
            fence = None
    return scanned


def outside_fences(lines: list[str]) -> list[tuple[int, str]]:
    """(index, line) for every line outside fenced code, fence lines excluded."""
    return [(line.index, line.text) for line in scan(lines) if not line.fenced]


def heading_level(line: str) -> int | None:
    """The level (1 to 6) of an ATX heading line, or None for any other line.

    One to six `#` after at most three spaces, followed by a space, a tab or the end of the line.
    Setext headings are not recognised.
    """
    match = HEADING.match(line)
    return len(match.group(1)) if match else None
