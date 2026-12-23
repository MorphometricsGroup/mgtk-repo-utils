# SPDX-License-Identifier: Apache-2.0
"""Conformance report: the body reader against a CommonMark reference (design section 18).

usage: markdown_vs_reference.py ISSUE_DIR [ISSUE_DIR ...]

Reads the body (the text after the frontmatter) of every issue file under each directory (the
directory itself and its `items/` subdirectory) with `mgtk_repo_utils.markdown`, as `issues-roles`
reads it (HTML comments skipped), and with markdown-it-py's CommonMark parser plus the task list
plugin. It compares the ATX headings (line, level), the task items (line, state `open` or `done`,
line of the parent task item) and the top-level list items under every heading, those of the
decision entries among them (line, last line that is not blank), and prints the number of files,
the mismatches, and the permitted differences counted by the rule of section 18 each traces to:
setext headings, the `other` state, a fence indented four or more spaces, HTML blocks other than
comments, and task items or headings inside block quotes; and, for the lines a list item spans, a
heading indented inside it and a line of fenced code or of a comment indented less than its
content. Every other difference is a finding. Always exits 0: it is a report, not a gate.

One difference of the reference's own is left to show as a finding: it lets a block quote, a
thematic break or a list marker that is indented four or more columns interrupt a paragraph of a
list item, where CommonMark reads a continuation line. No current item holds one.

Needs markdown-it-py and mdit-py-plugins (development dependencies; the reader never imports them).
"""

from __future__ import annotations

import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin

sys.dont_write_bytecode = True

from mgtk_repo_utils import frontmatter, markdown  # noqa: E402

NOT_ISSUES = {"README.md", "TEMPLATE.md"}
SETEXT = "setext heading"
OTHER = "task in the `other` state"
FENCE = "fence indented four or more spaces"
HTML = "HTML block other than a comment"
QUOTE = "heading or task item inside a block quote"
INDENTED_HEADING = "heading indented inside a list item"
LESS_INDENTED = "fenced code or comment indented less than its list item"


@dataclass(frozen=True)
class Entry:
    kind: str  # "heading", "task" or "item"
    line: int  # index in the body, from 0
    detail: tuple[object, ...]  # (level,), (state, line of the parent task) or (last line,)

    def describe(self) -> str:
        if self.kind == "heading":
            return f"heading level {self.detail[0]}"
        if self.kind == "item":
            return f"list item of {self.detail[0] - self.line + 1} line(s)"
        return f"task {self.detail[0]}, parent {self.detail[1]}"


@dataclass
class Result:
    mismatches: list[Entry]
    permitted: dict[Entry, str]  # the entries that differ and the rule that permits each
    sides: dict[Entry, str]


def issue_files(directory: Path) -> list[Path]:
    found: list[Path] = []
    for folder in (directory, directory / "items"):
        if folder.is_dir():
            found.extend(
                p
                for p in sorted(folder.glob("*.md"))
                if p.name not in NOT_ISSUES and not p.name.startswith("_")
            )
    return found


def list_items(scanned: list[markdown.Line]) -> list[markdown.ListItem]:
    """The top-level list items under every heading, and before the first."""
    starts = [-1, *(s.index for s in markdown.sections(scanned, {})), len(scanned)]
    return [
        item
        for start, end in zip(starts, starts[1:])
        for item in markdown.read_items(scanned[start + 1 : end])
    ]


def reader_entries(lines: list[str]) -> tuple[set[Entry], list[tuple[int, int]]]:
    """Entries of the reader, and the line ranges of fenced code that an indented fence opens."""
    scanned = markdown.scan(lines, comments=True)
    entries = {
        Entry("heading", s.index, (s.level,)) for s in markdown.sections(scanned, {})
    }

    def walk(tasks: list[markdown.Task], parent: int | None) -> None:
        for task in tasks:
            entries.add(Entry("task", task.index, (task.state, parent)))
            # The reference does not read an `other` task, so a task below one has the parent above it.
            walk(task.tasks, parent if task.state == "other" else task.index)

    walk(markdown.read_lists(scanned).tasks, None)
    entries |= {Entry("item", item.index, (item.end - 1,)) for item in list_items(scanned)}
    return entries, indented_fences(scanned)


def indented_fences(scanned: list[markdown.Line]) -> list[tuple[int, int]]:
    """Line ranges of fenced code whose opening fence is indented four or more columns."""
    ranges: list[tuple[int, int]] = []
    start: int | None = None
    for line in [*scanned, markdown.Line(len(scanned), "", False)]:
        if line.fenced and start is None:
            start = line.index
        elif not line.fenced and start is not None:
            opener = scanned[start].text.expandtabs(4)
            if len(opener) - len(opener.lstrip()) >= 4:
                ranges.append((start, line.index - 1))
            start = None
    return ranges


def item_differences(lines: list[str], theirs: set[Entry]) -> list[tuple[int, int, str]]:
    """Line ranges in which the list items may differ, each with the rule that permits it."""
    scanned = markdown.scan(lines, comments=True)
    headings = {s.index for s in markdown.sections(scanned, {})}
    ranges: list[tuple[int, int, str]] = []
    for entry in theirs:
        if entry.kind == "item" and headings & set(range(entry.line + 1, entry.detail[0] + 1)):
            ranges.append((entry.line, entry.detail[0], INDENTED_HEADING))
    for item in list_items(scanned):
        for line in scanned[item.index + 1 : item.end]:
            text = line.text.expandtabs(4)
            hidden = (line.fenced or line.commented) and text.strip()
            if hidden and len(text) - len(text.lstrip()) < item.column:
                ranges.append((item.index, item.end - 1, LESS_INDENTED))
                break
    return ranges


def reference_entries(text: str) -> tuple[set[Entry], dict[Entry, str], list[tuple[int, int]]]:
    """Entries of the reference; the permitted reason of those the reader does not read; HTML blocks."""
    tokens = MarkdownIt("commonmark").use(tasklists_plugin).parse(text)
    lines = text.split("\n")
    entries: set[Entry] = set()
    reasons: dict[Entry, str] = {}
    html: list[tuple[int, int]] = []
    items: list[tuple[int, bool]] = []  # (line, is a task item) of the open list items
    quotes = 0
    for position, token in enumerate(tokens):
        if token.type == "blockquote_open":
            quotes += 1
        elif token.type == "blockquote_close":
            quotes -= 1
        elif token.type == "html_block" and token.map and not token.content.lstrip().startswith("<!--"):
            html.append((token.map[0], token.map[1] - 1))
        elif token.type == "heading_open" and token.map:
            entry = Entry("heading", token.map[0], (int(token.tag[1]),))
            entries.add(entry)
            if not token.markup.startswith("#"):
                reasons[entry] = SETEXT
            elif quotes:
                reasons[entry] = QUOTE
        elif token.type == "list_item_open" and token.map:
            is_task = "task-list-item" in str(token.attrGet("class") or "")
            if is_task:
                parent = next((line for line, task in reversed(items) if task), None)
                inline = next(t for t in tokens[position + 1 :] if t.type == "inline")
                checked = 'checked="checked"' in (inline.children[0].content if inline.children else "")
                entry = Entry("task", token.map[0], ("done" if checked else "open", parent))
                entries.add(entry)
                if quotes:
                    reasons[entry] = QUOTE
            if token.level == 1:
                last = token.map[1] - 1
                while last > token.map[0] and not lines[last].strip():
                    last -= 1
                entries.add(Entry("item", token.map[0], (last,)))
            items.append((token.map[0], is_task))
        elif token.type == "list_item_close":
            items.pop()
    return entries, reasons, html


def compare(lines: list[str]) -> Result:
    """Compare the two readings of one body (lines after the frontmatter)."""
    mine, fences = reader_entries(lines)
    theirs, reasons, html = reference_entries("\n".join(lines))
    mismatches: list[Entry] = []
    permitted: dict[Entry, str] = {}
    sides: dict[Entry, str] = {}
    spans = [(a, b, HTML) for a, b in html] + [(a, b, FENCE) for a, b in fences]
    spans += item_differences(lines, theirs)
    for entry in sorted(mine ^ theirs, key=lambda e: (e.line, e.kind, str(e.detail))):
        side = "reader only" if entry in mine else "reference only"
        sides[entry] = side
        reason = None
        if entry.kind == "item":
            overlap = (r for a, b, r in spans if a <= entry.detail[0] and entry.line <= b)
            reason = next(overlap, None)
        elif entry in theirs:
            reason = reasons.get(entry)
        elif entry.detail[0] == "other":
            reason = OTHER
        elif any(a <= entry.line <= b for a, b in html):
            reason = HTML
        if reason is None and any(a <= entry.line <= b for a, b in fences):
            reason = FENCE
        if reason is None:
            mismatches.append(entry)
        else:
            permitted[entry] = reason
    return Result(mismatches, permitted, sides)


def main(argv: list[str]) -> int:
    files = [path for arg in argv for path in issue_files(Path(arg))]
    mismatches: list[str] = []
    permitted: dict[str, list[str]] = defaultdict(list)
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        fm = frontmatter.parse(text, {})
        lines = fm.body if fm.present else text.replace("\r\n", "\n").split("\n")
        offset = fm.body_line if fm.present else 1
        result = compare(lines)
        for entry in result.mismatches:
            mismatches.append(
                f"{path}:{offset + entry.line}: {entry.describe()} ({result.sides[entry]})"
            )
        for entry, reason in result.permitted.items():
            permitted[reason].append(f"{path}:{offset + entry.line}")
    print(f"files: {len(files)}")
    print(f"mismatches: {len(mismatches)}")
    for line in mismatches:
        print(f"  {line}")
    print(f"permitted differences by rule: {sum(len(v) for v in permitted.values())}")
    for rule in sorted(permitted):
        print(f"  {rule}: {len(permitted[rule])}")
        for where in permitted[rule]:
            print(f"    {where}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
