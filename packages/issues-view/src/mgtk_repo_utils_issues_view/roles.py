# SPDX-License-Identifier: Apache-2.0
"""issues-roles: items printed by declared role, as JSON (design section 18)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from mgtk_repo_utils import markdown
from mgtk_repo_utils.config import Config, add_common_options, load_for_tool
from mgtk_repo_utils.report import ToolError, message

from .config import IssuesConfig, RoleConfig

if TYPE_CHECKING:
    from . import Item

TOOL = "issues-roles"
SCHEMA = 1
DATED_ENTRY = re.compile(r"(?:\*\*|__|\*|_)?(\d{4}-\d{2}-\d{2})(?!\d)")
ENTRY_ID = re.compile(r"D[0-9]+(?![A-Za-z0-9])")
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)


def heading_rules(roles: tuple[RoleConfig, ...]) -> dict[str, markdown.HeadingRule]:
    return {
        role.name: markdown.HeadingRule(role.level, role.headings, role.prefix)
        for role in roles
        if role.headings
    }


def _task(task: markdown.Task, body_line: int) -> dict[str, object]:
    return {
        "line": body_line + task.index,
        "state": task.state,
        "mark": task.mark,
        "text": task.text,
        "tasks": [_task(child, body_line) for child in task.tasks],
    }


def _holds_decided_task(tasks: list[markdown.Task]) -> bool:
    return any(t.state != "other" or _holds_decided_task(t.tasks) for t in tasks)


def _leading_date(text: str) -> str | None:
    """The valid date `text` begins with, possibly emphasised, or None."""
    match = DATED_ENTRY.match(text)
    if match is None:
        return None
    try:
        date.fromisoformat(match.group(1))
    except ValueError:
        return None
    return match.group(1)


def _shapes(scanned: list[markdown.Line], section: markdown.Section, subs: list[str]) -> list[str]:
    lists = markdown.read_lists(scanned[section.index + 1 : section.end])
    shapes: list[str] = []
    if _holds_decided_task(lists.tasks):
        shapes.append("checklist")
    if any(_leading_date(text) for text in lists.texts + subs):
        shapes.append("dated-entries")
    return shapes


def _superseded_by(
    entry: markdown.DecisionEntry, name: str, ids: set[str]
) -> dict[str, object] | None:
    """What replaced the entry, read from its field `name`; None when nothing did."""
    values = (field.value for field in entry.fields if field.name == name)
    value = next((v for v in values if COMMENT.sub("", v).strip()), None)
    if value is None:
        return None
    match = ENTRY_ID.match(value)
    if match is None:
        return {"id": None, "resolved": False, "reason": "no-id"}
    ident = match.group(0)
    if ident == entry.id:
        return {"id": ident, "resolved": False, "reason": "self"}
    if ident not in ids:
        return {"id": ident, "resolved": False, "reason": "no-entry"}
    return {"id": ident, "resolved": True}


def _entry(
    entry: markdown.DecisionEntry, role: RoleConfig, ids: set[str], body_line: int
) -> dict[str, object]:
    printed: dict[str, object] = {
        "line": body_line + entry.index,
        "id": entry.id,
        "title": entry.title,
    }
    if role.decided:
        value = next((f.value for f in entry.fields if f.name == role.decided), "")
        printed["decided"] = _leading_date(value)
    if role.superseded_by:
        printed["superseded_by"] = _superseded_by(entry, role.superseded_by, ids)
    printed["fields"] = [
        {"line": body_line + field.index, "name": field.name, "value": field.value}
        for field in entry.fields
    ]
    return printed


def _decisions(
    scanned: list[markdown.Line], found: list[markdown.Section], role: RoleConfig, body_line: int
) -> list[dict[str, object]]:
    """The sections that realize `decisions`, each with its entries."""
    read = [(s, markdown.read_entries(scanned, found, s)) for s in found if s.role == role.name]
    ids = {entry.id for _, entries in read for entry in entries}
    return [
        {
            "line": body_line + section.index,
            "heading": section.heading,
            "entries": [_entry(entry, role, ids, body_line) for entry in entries],
        }
        for section, entries in read
    ]


def read_item(item: Item, roles: tuple[RoleConfig, ...]) -> dict[str, object]:
    """The `roles` and `undeclared` entries of one item (section 18)."""
    scanned = markdown.scan(item.body, comments=True)
    found = markdown.sections(scanned, heading_rules(roles))
    realized: dict[str, object] = {}
    for role in roles:
        if not role.headings:
            continue
        if role.name == "decisions":
            realized[role.name] = _decisions(scanned, found, role, item.body_line)
            continue
        realized[role.name] = [
            {
                "line": item.body_line + section.index,
                "heading": section.heading,
                "tasks": [
                    _task(task, item.body_line)
                    for task in markdown.read_lists(scanned[section.index + 1 : section.end]).tasks
                ],
            }
            for section in found
            if section.role == role.name
        ]
    undeclared: list[dict[str, object]] = []
    for section in found:
        if section.role is not None or section.level != 2:
            continue
        subs = [s.heading for s in found if section.index < s.index < section.end]
        shapes = _shapes(scanned, section, subs)
        if shapes:
            undeclared.append({"line": item.body_line + section.index, "shapes": shapes})
    return {"roles": realized, "undeclared": undeclared}


def build(cfg: IssuesConfig, items: list[Item], selected: list[str]) -> dict[str, object]:
    """The JSON object `issues-roles` prints for the items read, selecting `selected` ids."""
    parent = next((r for r in cfg.roles if r.key), None)
    by_id = {item.id: item for item in items}
    parents: dict[str, dict[str, object] | None] = {}
    children: dict[str, list[str]] = {item.id: [] for item in items}
    if parent is not None:
        for item in sorted(items, key=lambda i: i.id):
            value = item.values.get(parent.key)
            if not isinstance(value, str) or not value:
                parents[item.id] = None
                continue
            named = value.removeprefix(parent.value_prefix)
            found: dict[str, object] = {
                "value": value,
                "id": named if cfg.id_regex.fullmatch(named) else None,
                "resolved": named in by_id and named != item.id,
            }
            if found["resolved"]:
                children[named].append(item.id)
            else:
                found["reason"] = "self" if named == item.id else "no-item"
            parents[item.id] = found
    printed: list[dict[str, object]] = []
    for ident in selected:
        item = by_id[ident]
        read = read_item(item, cfg.roles)
        roles = read["roles"]
        assert isinstance(roles, dict)
        if parent is not None:
            roles["parent"] = parents[ident]
        entry: dict[str, object] = {
            "id": item.id,
            "path": item.path,
            "title": item.title,
            "status": item.status,
            "roles": dict(sorted(roles.items())),
        }
        if parent is not None:
            entry["children"] = children[ident]
        entry["undeclared"] = read["undeclared"]
        printed.append(entry)
    return {
        "schema": SCHEMA,
        "declared": sorted(role.name for role in cfg.roles),
        "items": printed,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mgtk-repo-utils issues-roles",
        description="Print the items, or the given ids, by declared role as one JSON object. "
        "Problems and warnings go to standard error.",
    )
    add_common_options(parser)
    parser.add_argument("ids", nargs="*", metavar="id", help="items to print (default: all)")
    return parser


def main(argv: list[str], cwd: Path | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_for_tool(args, TOOL, cwd or Path.cwd())
        return _execute(config, args.ids)
    except ToolError as exc:
        print(f"mgtk-repo-utils: {exc}", file=sys.stderr)
        return 2


def _execute(config: Config, ids: list[str]) -> int:
    from . import _Run, issues_config  # the package imports this module before defining them

    cfg = issues_config(config)
    for ident in ids:
        if ids.count(ident) > 1:
            raise ToolError(message(config.lang, "roles-id-duplicate", id=ident))
    run = _Run(config, False)
    run.report.tool = TOOL
    items = [item for item in run.read_items() if item.path not in run.demoted]
    report = run.report
    if report.items:
        print("\n".join(report.lines()), file=sys.stderr)
    if report.problems:
        return 1
    known = {item.id for item in items}
    for ident in ids:
        if ident not in known:
            raise ToolError(message(config.lang, "roles-id-unknown", id=ident))
    selected = ids or sorted(known)
    print(json.dumps(build(cfg, items, selected)))
    return 0
