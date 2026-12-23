# SPDX-License-Identifier: Apache-2.0
"""Body reading shared by the tools: fenced code, ATX headings, sections, task items and decision
entries (design sections 9 and 18).

The reader is a strict subset of CommonMark, written for this tool as the frontmatter reader is
(section 6). `link-check`, the `field-or-h1` title of `issues-view` and `issues-roles` read the
body through it, so that every tool applies one fence rule.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

FENCE = re.compile(r"(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]|$)")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+$")
LIST_MARKER = re.compile(r"([-+*]|(\d{1,9})[.)])(?=[ \t]|$)")
THEMATIC_BREAK = re.compile(r"(?:-[ \t]*){3,}$|(?:\*[ \t]*){3,}$|(?:_[ \t]*){3,}$")
TASK_MARK = re.compile(r"\[(.)\](?=[ \t])")
SETEXT_UNDERLINE = re.compile(r"(?:=+|-+)[ \t]*$")
ENTRY_HEADING = re.compile(r"(D[0-9]+)\.[ \t]+(.+)$")
SEPARATOR = re.compile(r"：|:(?=[ \t]|$)")  # between the name of a field and its value
TAB_STOP = 4


class Line(NamedTuple):
    index: int  # position in the list that was scanned, counted from 0
    text: str
    fenced: bool  # inside fenced code, or a fence line itself
    commented: bool = False  # inside an HTML comment, when `scan` is asked to skip them
    opens: bool = False  # the first line of fenced code or of a comment


def frontmatter_end(lines: list[str]) -> int:
    """Index after the closing `---` of a frontmatter block; 0 when there is none."""
    if lines and lines[0].rstrip() == "---":
        for index in range(1, len(lines)):
            if lines[index].rstrip() == "---":
                return index + 1
    return 0


def scan(lines: list[str], comments: bool = False) -> list[Line]:
    """Every line with whether it is fenced code (section 18, Reading a body).

    A fence opens at a line whose text, after any leading whitespace, begins with three or more
    backticks or tildes, unless a backtick fence's rest of line holds a backtick. It closes at a
    line of the same character, at least as long, with nothing after it but whitespace. A fence
    left open runs to the last line.

    With `comments`, an HTML comment is skipped the same way: from a line that begins, after
    leading whitespace, with `<!--`, to the line that holds the matching `-->` (possibly the same
    line). `link-check` does not ask for this; it reads anchors in comments as it always has.
    """
    scanned: list[Line] = []
    fence: tuple[str, int] | None = None
    in_comment = False
    for index, line in enumerate(lines):
        if in_comment:
            in_comment = "-->" not in line
            scanned.append(Line(index, line, False, True))
            continue
        match = FENCE.match(line.lstrip())
        if fence is None:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)))
                scanned.append(Line(index, line, True, opens=True))
            elif comments and line.lstrip().startswith("<!--"):
                in_comment = "-->" not in line.lstrip()[len("<!--") :]
                scanned.append(Line(index, line, False, True, opens=True))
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


def heading_text(line: str) -> str:
    """The text of an ATX heading line (section 18, Declaration).

    The line without the opening `#` sequence, without a closing sequence of `#` that follows a
    space or a tab (so `## C#` keeps its `#`), and without the whitespace around them.
    """
    match = HEADING.match(line)
    assert match is not None, "not an ATX heading"
    content = line[match.end(1) :].strip()
    return CLOSING_HASHES.sub("", content).strip()


@dataclass(frozen=True)
class HeadingRule:
    """The headings that realize one role: ATX headings of `level` whose text is one of `texts`."""

    level: int
    texts: tuple[str, ...]
    prefix: bool = False  # the text may begin with one of `texts` instead of equalling it

    def realized_by(self, level: int, text: str) -> bool:
        if level != self.level:
            return False
        if self.prefix:
            return any(text.startswith(t) for t in self.texts)
        return text in self.texts


@dataclass(frozen=True)
class Section:
    """A heading and the lines up to where it ends; `role` is the rule's name, or None."""

    role: str | None
    index: int  # index of the heading line
    level: int
    heading: str  # the heading's text
    end: int  # index after the section's last line


def sections(lines: Sequence[Line], rules: Mapping[str, HeadingRule]) -> list[Section]:
    """A section for every heading of a scanned body, in document order (section 18).

    A section runs from its heading to the next heading whose level number is the same or lower,
    to the next heading that realizes a declared role, or to the end of the body. Sub-headings
    that realize no role belong to it. `lines` is `scan`'s result for the whole body.
    """
    found: list[tuple[int, int, str, str | None]] = []
    for line in lines:
        if line.fenced or line.commented:
            continue
        level = heading_level(line.text)
        if level is None:
            continue
        text = heading_text(line.text)
        role = next((n for n, rule in rules.items() if rule.realized_by(level, text)), None)
        found.append((line.index, level, text, role))
    result: list[Section] = []
    for position, (index, level, text, role) in enumerate(found):
        end = next(
            (i for i, lv, _, r in found[position + 1 :] if lv <= level or r is not None),
            len(lines),
        )
        result.append(Section(role, index, level, text, end))
    return result


@dataclass
class Task:
    """A task item: `state` is open (`[ ]`), done (`[x]`, `[X]`) or other (one more symbol)."""

    index: int  # index of the item's first line
    state: str
    mark: str
    text: str
    tasks: list[Task] = field(default_factory=list)


@dataclass
class Lists:
    tasks: list[Task] = field(default_factory=list)  # the top-level task items, in order
    texts: list[str] = field(default_factory=list)  # first line of every list item, after its marker


@dataclass
class _Entry:
    content_column: int
    kind: str  # the bullet character or the ordered delimiter: items of one list share it
    task: Task | None


def _indent(text: str, start: int = 0) -> tuple[int, int]:
    """(column, position) of the first character that is not a space or a tab.

    The text begins at column `start`; a tab advances to the next multiple of four.
    """
    column = start
    for position, char in enumerate(text):
        if char == " ":
            column += 1
        elif char == "\t":
            column += TAB_STOP - column % TAB_STOP
        else:
            return column, position
    return column, len(text)


def _content(rest: str, marker_end: int) -> tuple[int, str, bool]:
    """(content column, content, indented) of the list item text that follows its marker.

    One to four spaces after the marker belong to it; five or more, or none at all, leave the
    content column at one past the marker, and the item then begins with indented code.
    """
    column, position = _indent(rest, marker_end)
    content = rest[position:]
    if not content:
        return marker_end + 1, "", False
    if column - marker_end > TAB_STOP:
        return marker_end + 1, rest[1:], True
    return column, content, False


def _task_of(content: str, index: int) -> Task | None:
    match = TASK_MARK.match(content)
    if match is None:
        return None
    mark = match.group(1)
    if mark == " ":
        state = "open"
    elif mark in "xX":
        state = "done"
    elif mark.isalnum() or mark.isspace():
        return None
    else:
        state = "other"
    return Task(index, state, mark, content[match.end() :].strip())


def read_lists(lines: Sequence[Line]) -> Lists:
    """The task items of a run of scanned lines, nested as CommonMark nests list items.

    A list item belongs under the nearest preceding list item whose content column its marker
    reaches. A task item's parent is its nearest ancestor that is a task item; plain list items
    between are transparent. Its text is its first line after the mark joined, by single spaces,
    with the lines that continue the same paragraph, up to a blank line, a list item or a heading.
    A heading ends every list. Fenced code and comments are not read.
    """
    result = Lists()
    stack: list[_Entry] = []
    collecting: Task | None = None  # the task whose paragraph is open
    paragraph = False  # a paragraph is open, so a following text line continues it
    for line in lines:
        text = line.text
        if line.fenced or line.commented or not text.strip():
            collecting, paragraph = None, False
            continue
        if heading_level(text) is not None:
            stack.clear()
            collecting, paragraph = None, False
            continue
        column, position = _indent(text)
        rest = text[position:]
        depth = sum(1 for entry in stack if entry.content_column <= column)
        base = stack[depth - 1].content_column if depth else 0
        marker = None if THEMATIC_BREAK.match(rest.rstrip()) else LIST_MARKER.match(rest)
        sibling = stack[depth] if depth < len(stack) else None
        if marker is not None and column - base < TAB_STOP:
            kind = marker.group(1)[-1] if marker.group(2) else marker.group(1)
            first_of_list = sibling is None or sibling.kind != kind
            interrupts = paragraph and first_of_list and marker.group(2) and marker.group(2) != "1"
            if not interrupts:
                del stack[depth:]
                content_column, content, indented = _content(
                    rest[marker.end() :], column + marker.end()
                )
                task = None if indented else _task_of(content, line.index)
                if task is not None:
                    parent = next((e.task for e in reversed(stack) if e.task), None)
                    (parent.tasks if parent else result.tasks).append(task)
                result.texts.append(content.strip())
                stack.append(_Entry(content_column, kind, task))
                collecting, paragraph = task, bool(content.strip())
                continue
        interrupted = rest.startswith(">") or THEMATIC_BREAK.match(rest.rstrip()) is not None
        if paragraph and not interrupted:
            if collecting is not None:
                collecting.text = f"{collecting.text} {rest.strip()}".strip()
            continue
        del stack[depth:]
        collecting = None
        paragraph = column - base < TAB_STOP and THEMATIC_BREAK.match(rest.rstrip()) is None
    return result


@dataclass
class ListItem:
    """A list item at the top level: the lines it spans, as CommonMark ends it."""

    index: int  # index of the item's first line
    end: int  # index after its last line that is not blank
    bullet: bool  # marked by `-`, `*` or `+`, not by a number
    column: int  # its content column
    lines: list[str]  # its text: each line without the indentation up to the content column


def _dedent(text: str, column: int) -> str:
    """`text` without its leading whitespace up to `column`.

    A tab that straddles the column leaves the spaces beyond it.
    """
    reached = 0
    for position, char in enumerate(text):
        if reached >= column or char not in " \t":
            return " " * (reached - column) + text[position:]
        reached += TAB_STOP - reached % TAB_STOP if char == "\t" else 1
    return ""


def _opens_paragraph(content: str) -> tuple[bool, bool]:
    """(a paragraph is open after a block begins with `content`, it stands in a block quote)."""
    quoted = False
    while content.startswith(">"):
        quoted, content = True, content[1:].lstrip()
    closed = (
        not content
        or THEMATIC_BREAK.match(content.rstrip())
        or heading_level(content) is not None
        or content.startswith("<!--")
    )
    return not closed, quoted


def read_items(lines: Sequence[Line]) -> list[ListItem]:
    """The top-level list items of a run of scanned lines without headings (section 18).

    An item holds the lines indented to its content column, the lazy continuation lines of its open
    paragraph, and the blank lines before a line it holds. Fenced code and a comment belong to it
    whole when their first line does. Any other line ends it.
    """
    items: list[ListItem] = []
    stack: list[tuple[int, str]] = []  # (content column, kind) of the open items, outermost first
    paragraph = quoted = False  # a paragraph is open; it stands in a block quote
    held = False  # the fenced code or the comment being read belongs to the item
    bare = False  # the line before opened an item and has nothing after the marker

    def hold(line: Line) -> None:
        items[-1].lines.append(_dedent(line.text, items[-1].column))
        if line.text.strip():
            items[-1].end = line.index + 1

    for line in lines:
        text = line.text
        column, position = _indent(text)
        if line.fenced or line.commented:
            if line.opens:
                stack = [entry for entry in stack if entry[0] <= column]
                held = bool(stack)
            if held:
                hold(line)
            paragraph = bare = False
            continue
        rest = text[position:]
        if not rest:
            if bare:
                stack.pop()  # an item that begins with a blank line holds no second one
            if stack:
                hold(line)
            paragraph = bare = False
            continue
        bare = False
        depth = sum(1 for entry in stack if entry[0] <= column)
        base = stack[depth - 1][0] if depth else 0
        indented = column - base >= TAB_STOP
        # The line stands where the open paragraph does, so it may only interrupt or continue it.
        inside = paragraph and not quoted and depth == len(stack)
        rule = not indented and THEMATIC_BREAK.match(rest.rstrip()) is not None
        if inside and not indented and SETEXT_UNDERLINE.match(rest):
            if stack:
                hold(line)
            paragraph = False
            continue
        marker = None if indented or rule else LIST_MARKER.match(rest)
        if marker is not None:
            number = marker.group(2)
            content = rest[marker.end() :].strip()
            if inside and (not content or (number and int(number) != 1)):
                marker = None
        if marker is not None:
            stack = stack[:depth]
            if stack:
                hold(line)
            start = column
            first = not stack
            while marker is not None:
                kind = marker.group(1)[-1]
                after = start + marker.end()
                start, content, code = _content(rest[marker.end() :], after)
                stack.append((start, kind))
                if first:
                    bullet = not marker.group(2)
                    items.append(ListItem(line.index, line.index + 1, bullet, start, [content]))
                    first = False
                rest = content
                broken = code or THEMATIC_BREAK.match(content.rstrip())
                marker = None if broken else LIST_MARKER.match(content)
            paragraph, quoted = (False, False) if code else _opens_paragraph(content)
            bare = not content
            continue
        if paragraph and (indented or not (rule or rest.startswith(">"))):
            if stack:
                hold(line)
            continue
        stack = stack[:depth]
        if stack:
            hold(line)
        paragraph, quoted = (False, False) if indented else _opens_paragraph(rest)
    for item in items:
        del item.lines[item.end - item.index :]
    return items


@dataclass(frozen=True)
class Field:
    index: int  # index of the field's first line
    name: str
    value: str  # as written, with its line breaks


@dataclass(frozen=True)
class DecisionEntry:
    """A heading `D<n>. <sentence>` and the named fields under it (section 18)."""

    index: int  # index of the heading line
    id: str
    title: str
    fields: tuple[Field, ...]


def _field(item: ListItem) -> Field | None:
    separator = SEPARATOR.search(item.lines[0])
    if not item.bullet or separator is None:
        return None
    name = item.lines[0][: separator.start()].strip()
    if not name:
        return None
    value = "\n".join([item.lines[0][separator.end() :], *item.lines[1:]])
    return Field(item.index, name, value.strip())


def read_entries(
    lines: Sequence[Line], found: Sequence[Section], section: Section
) -> list[DecisionEntry]:
    """The decision entries of `section`, one of `found`, the sections of the scanned `lines`.

    An entry stands one level below its section. Its fields are the top-level bullets with a
    separator between its heading and the next heading of any level.
    """
    entries: list[DecisionEntry] = []
    inside = [s for s in found if section.index < s.index < section.end]
    for position, heading in enumerate(inside):
        match = ENTRY_HEADING.match(heading.heading)
        if match is None or heading.level != section.level + 1:
            continue
        end = inside[position + 1].index if position + 1 < len(inside) else section.end
        fields = (_field(item) for item in read_items(lines[heading.index + 1 : end]))
        entries.append(
            DecisionEntry(
                heading.index,
                match.group(1),
                match.group(2).strip(),
                tuple(field for field in fields if field is not None),
            )
        )
    return entries
