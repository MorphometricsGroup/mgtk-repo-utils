# SPDX-License-Identifier: Apache-2.0
"""The `[issues]` table (design sections 4 and 7)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from mgtk_repo_utils.config import READ_MODES, SEVERITIES, ConfigError, Table
from mgtk_repo_utils.markdown import SEPARATOR
from mgtk_repo_utils.report import LANGS, message
from mgtk_repo_utils.tool import TableSpec

SHOW_PARTS = ("counts", "active", "deferred")
DEFAULT_ID_PATTERN = r"\d{8}_[a-z0-9-]+"
MARKER_RE = re.compile(r"[a-z0-9-]+")
KEY_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")  # the frontmatter key syntax of section 6
HEADING_ROLES = ("acceptance_criteria", "steps", "decisions")
KEY_ROLES = ("parent",)
ENTRY_FIELDS = ("decided", "superseded_by")  # the fields of a decision the tool reads
# Keys whose shape the tools fix (section 6); a role cannot read them as a scalar.
FIXED_KEYS = ("id", "title", "status", "created", "closed", "blocked_by", "priority", "type")
LEVELS = (2, 3, 4, 5, 6)


@dataclass(frozen=True)
class ViewConfig:
    file: str
    marker: str
    lang: str
    show: tuple[str, ...]
    sections: bool
    link: str
    columns: tuple[str, ...]
    extra_columns: dict[str, tuple[str, ...]]
    sort: tuple[str, ...]
    group_by: str
    empty: str


@dataclass(frozen=True)
class RoleConfig:
    """A declared role (design section 18): a heading role has `headings`, a key role a `key`.

    `decided` and `superseded_by` are the names a tracker gives those fields of a decision, empty
    when it declares none. `value_prefix` is what it writes before the id in the value of `key`.
    """

    name: str
    headings: tuple[str, ...] = ()
    prefix: bool = False  # `match = "prefix"`
    level: int = 2
    key: str = ""
    value_prefix: str = ""
    decided: str = ""
    superseded_by: str = ""


@dataclass(frozen=True)
class IssuesConfig:
    dir: str
    items: str
    template: str
    read: str
    untracked: str
    untracked_rows: str
    id_pattern: str
    id_regex: re.Pattern[str]
    id_field: str
    title: str
    items_allow: tuple[str, ...]
    active: tuple[str, ...]
    deferred: tuple[str, ...]
    terminal: tuple[str, ...]
    status_check: bool
    priority: tuple[str, ...]
    type: tuple[str, ...]
    on_terminal: tuple[str, ...]
    closed_only_when_terminal: bool
    views: tuple[ViewConfig, ...]
    roles: tuple[RoleConfig, ...] = ()



def _parse_issues(table: Table, lang: str) -> IssuesConfig:
    status = table.table("status", ("active", "deferred", "terminal", "check")) or Table(
        {}, "issues.status", lang, None
    )
    fields = table.table(
        "fields", ("priority", "type", "on_terminal", "closed_only_when_terminal")
    ) or Table({}, "issues.fields", lang, None)
    active = status.strings("active", ("in_progress", "blocked", "open"))
    deferred = status.strings("deferred", ("deferred",))
    terminal = status.strings("terminal", ("closed", "wont_fix"))
    known = active + deferred + terminal
    for value in known:
        if known.count(value) > 1:
            raise ConfigError(message(lang, "cfg-duplicate-status", value=value))
    pattern, id_regex = table.regex("id_pattern", DEFAULT_ID_PATTERN, re.ASCII)
    template = table.string("template", "_template.md")
    views_table = table.table("views", None)
    views: list[ViewConfig] = []
    if views_table is not None:
        for file_name, raw_view in views_table.raw.items():
            views.append(_parse_view(file_name, raw_view, views_table, lang, known))
    roles = _parse_roles(table, lang)
    return IssuesConfig(
        dir=table.string("dir", "issues"),
        items=table.string("items", "items"),
        template=template,
        read=table.enum("read", "tracked", READ_MODES),
        untracked=table.enum("untracked", "warn", SEVERITIES),
        untracked_rows=table.enum("untracked_rows", "warn", SEVERITIES),
        id_pattern=pattern,
        id_regex=id_regex,
        id_field=table.enum("id_field", "required", ("required", "absent")),
        title=table.enum("title", "field", ("field", "field-or-h1")),
        items_allow=table.strings("items_allow", ()),
        active=active,
        deferred=deferred,
        terminal=terminal,
        status_check=status.boolean("check", True),
        priority=fields.strings("priority", ()),
        type=fields.strings("type", ()),
        on_terminal=fields.strings("on_terminal", ()),
        closed_only_when_terminal=fields.boolean("closed_only_when_terminal", False),
        views=tuple(views),
        roles=roles,
    )


def _parse_roles(table: Table, lang: str) -> tuple[RoleConfig, ...]:
    roles_table = table.table("roles", None)
    if roles_table is None:
        return ()
    roles: list[RoleConfig] = []
    for name, raw in roles_table.raw.items():
        dotted = roles_table.dotted(name)
        if name not in HEADING_ROLES + KEY_ROLES:
            raise ConfigError(
                message(
                    lang,
                    "cfg-role-unknown",
                    name=dotted,
                    choices=", ".join(HEADING_ROLES + KEY_ROLES),
                )
            )
        entry = Table(raw, dotted, lang, ("heading", "match", "level", "key", "fields", "prefix"))
        if name in KEY_ROLES:
            roles.append(_parse_key_role(name, entry, lang))
        else:
            roles.append(_parse_heading_role(name, entry, lang))
    _check_overlaps(roles, lang)
    return tuple(roles)


def _parse_key_role(name: str, entry: Table, lang: str) -> RoleConfig:
    for given in ("heading", "match", "level", "fields"):
        if entry.has(given):
            raise ConfigError(
                message(lang, "cfg-role-kind", name=entry.dotted(given), role=name, expected="key")
            )
    if not entry.has("key"):
        raise ConfigError(message(lang, "cfg-required", name=entry.dotted("key")))
    key = entry.string("key", "")
    if not KEY_RE.fullmatch(key) or key in FIXED_KEYS:
        raise ConfigError(
            message(lang, "cfg-role-key", name=entry.dotted("key"), value=repr(key))
        )
    prefix = entry.string("prefix", "")
    if entry.has("prefix") and (not prefix or prefix != prefix.strip()):
        raise ConfigError(
            message(lang, "cfg-role-prefix", name=entry.dotted("prefix"), value=repr(prefix))
        )
    return RoleConfig(name=name, key=key, value_prefix=prefix)


def _parse_heading_role(name: str, entry: Table, lang: str) -> RoleConfig:
    for given in ("key", "prefix") if name == "decisions" else ("key", "prefix", "fields"):
        if entry.has(given):
            raise ConfigError(
                message(
                    lang, "cfg-role-kind", name=entry.dotted(given), role=name, expected="heading"
                )
            )
    if not entry.has("heading"):
        raise ConfigError(message(lang, "cfg-required", name=entry.dotted("heading")))
    raw = entry.raw["heading"]
    headings = (raw,) if isinstance(raw, str) else raw
    if (
        not isinstance(headings, (list, tuple))
        or not headings
        or not all(isinstance(h, str) and h and h == h.strip() for h in headings)
    ):
        raise ConfigError(message(lang, "cfg-role-heading", name=entry.dotted("heading")))
    match = entry.enum("match", "exact", ("exact", "prefix"))
    level = entry.raw.get("level", 2)
    levels = LEVELS[:-1] if name == "decisions" else LEVELS  # its entries stand one level below
    if isinstance(level, bool) or not isinstance(level, int) or level not in levels:
        raise ConfigError(
            message(
                lang,
                "cfg-role-level",
                name=entry.dotted("level"),
                last=levels[-1],
                value=repr(level),
            )
        )
    return RoleConfig(
        name=name,
        headings=tuple(headings),
        prefix=match == "prefix",
        level=level,
        **_parse_entry_fields(entry, lang),
    )


def _parse_entry_fields(entry: Table, lang: str) -> dict[str, str]:
    fields = entry.table("fields", ENTRY_FIELDS)
    if fields is None:
        return {}
    names = {key: fields.string(key, "") for key in fields.raw}
    for key, value in names.items():
        # A colon that ends the name is part of it, so the name is searched as if more followed.
        if not value or value != value.strip() or SEPARATOR.search(value + "."):
            raise ConfigError(
                message(lang, "cfg-role-field", name=fields.dotted(key), value=repr(value))
            )
    if len(set(names.values())) < len(names):
        raise ConfigError(
            message(lang, "cfg-role-field-twice", name=fields.name, value=names["decided"])
        )
    return names


def _check_overlaps(roles: list[RoleConfig], lang: str) -> None:
    """Two roles at one level must not both be realized by one heading (section 18)."""
    for i, first in enumerate(roles):
        for second in roles[i + 1 :]:
            if not first.headings or not second.headings or first.level != second.level:
                continue
            for a in first.headings:
                for b in second.headings:
                    if a == b or (second.prefix and a.startswith(b)) or (
                        first.prefix and b.startswith(a)
                    ):
                        raise ConfigError(
                            message(
                                lang,
                                "cfg-role-overlap",
                                first=first.name,
                                second=second.name,
                                a=repr(a),
                                b=repr(b),
                                level=first.level,
                            )
                        )


def _parse_view(
    file_name: str, raw: object, views_table: Table, lang: str, known: tuple[str, ...]
) -> ViewConfig:
    if not file_name or "/" in file_name or "\\" in file_name:
        raise ConfigError(message(lang, "cfg-view-name", value=file_name))
    name = views_table.dotted(file_name)
    table = Table(
        raw,
        name,
        lang,
        (
            "marker",
            "lang",
            "show",
            "sections",
            "link",
            "columns",
            "extra_columns",
            "sort",
            "group_by",
            "empty",
        ),
    )
    if not table.has("marker"):
        raise ConfigError(message(lang, "cfg-required", name=table.dotted("marker")))
    marker = table.string("marker", "")
    if not MARKER_RE.fullmatch(marker):
        raise ConfigError(
            message(lang, "cfg-marker", name=table.dotted("marker"), value=repr(marker))
        )
    show = table.strings("show", SHOW_PARTS)
    for part in show:
        table.check_choice(part, table.dotted("show"), SHOW_PARTS)
    extra: dict[str, tuple[str, ...]] = {}
    extra_raw = table.table("extra_columns", None)
    if extra_raw is not None:
        for status_name in extra_raw.raw:
            if status_name not in known:
                raise ConfigError(
                    message(
                        lang,
                        "cfg-unknown-status",
                        name=extra_raw.dotted(status_name),
                        value=status_name,
                    )
                )
            extra[status_name] = extra_raw.strings(status_name, ())
    return ViewConfig(
        file=file_name,
        marker=marker,
        lang=table.enum("lang", lang, LANGS),
        show=show,
        sections=table.boolean("sections", True),
        link=table.enum("link", "issue", ("issue", "title")),
        columns=table.strings("columns", ("issue", "title", "created")),
        extra_columns=extra,
        sort=table.strings("sort", ("created",)),
        group_by=table.string("group_by", ""),
        empty=table.enum("empty", "nothing", ("nothing", "counts")),
    )




KEYS = (
    "dir",
    "items",
    "template",
    "read",
    "untracked",
    "untracked_rows",
    "id_pattern",
    "id_field",
    "title",
    "items_allow",
    "status",
    "fields",
    "views",
    "roles",
)
TABLE = TableSpec("issues", KEYS, _parse_issues)
