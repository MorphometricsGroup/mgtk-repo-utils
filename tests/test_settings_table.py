# SPDX-License-Identifier: Apache-2.0
"""The README's table of settings by release, held to the keys the parsers accept (section 12)."""

import re

from mgtk_repo_utils.config import Table, load
from mgtk_repo_utils_issues_view.config import HEADING_ROLES, KEY_ROLES
from support import REPO

HEADING = "### Settings by release"
# The keys of 0.1, which the table does not list. A key added later goes in the README, not here.
FIRST_RELEASE = {
    "": "schema requires lang issues freeze links clone",
    "issues": "dir items template read untracked untracked_rows id_pattern id_field title "
    "items_allow status fields views",
    "issues.status": "active deferred terminal check",
    "issues.fields": "priority type on_terminal closed_only_when_terminal",
    "issues.views.<file>": "marker lang show sections link columns extra_columns sort group_by empty",
    "freeze": "paths allow mode reason",
    "links": "read untracked anchors exclude ignore_targets",
    "clone": "roots urls sources",
    "clone.sources[]": "file entries root url id aliases dir local exclude",
}
# One of every table, so that the parser of each runs.
CONFIG = """\
schema = 1
[issues]
[issues.status]
[issues.fields]
[issues.views."README.md"]
marker = "issues-active"
[issues.roles]
steps = { heading = "Steps" }
decisions = { heading = "Decisions", fields = { decided = "decided" } }
parent = { key = "parent" }
[freeze]
paths = [".vscode"]
[links]
[clone]
roots = { work = "$SRC" }
urls = ["https://example.com/**"]
[[clone.sources]]
file = "registry.yaml"
entries = "repos[]"
root = { by = "kind", map = { a = "work" } }
url = "{url}"
id = "name"
local = "local"
"""


def first_release() -> set[str]:
    return {
        f"{table}.{key}" if table else key
        for table, keys in FIRST_RELEASE.items()
        for key in keys.split()
    }


def accepted(tmp_path, monkeypatch) -> set[str]:
    """Every key the parsers accept, under the name the messages print it by."""
    found = {f"issues.roles.{role}" for role in HEADING_ROLES + KEY_ROLES}
    create, read = Table.__init__, Table.table

    def record(name, allowed):
        name = re.sub(r"\[\d+\]", "[]", name).replace("issues.views.README.md", "issues.views.<file>")
        # Every role takes the same keys here; the parser of each then refuses the others'.
        name = re.sub(r"^issues\.roles\.\w+", "issues.roles.<role>", name)
        found.update(f"{name}.{key}" if name else key for key in allowed or ())

    def creating(self, raw, name, lang, allowed):
        record(name, allowed)
        create(self, raw, name, lang, allowed)

    def reading(self, key, allowed):
        record(self.dotted(key), allowed)  # also for a table that CONFIG does not hold
        return read(self, key, allowed)

    monkeypatch.setattr(Table, "__init__", creating)
    monkeypatch.setattr(Table, "table", reading)
    path = tmp_path / "mgtk-repo-utils.toml"
    path.write_text(CONFIG, encoding="utf-8")
    load(path, tmp_path)
    return found


def listed(text: str) -> set[str]:
    """The settings the table names, each in backticks and in full."""
    section = text.split(HEADING + "\n", 1)[1].split("\n#", 1)[0]
    rows = "\n".join(line for line in section.splitlines() if line.startswith("|"))
    names = set(re.findall(r"`((?:issues|freeze|links|clone)\.[^`]+)`", rows))
    return {re.sub(r"^issues\.roles\.\w+\.", "issues.roles.<role>.", name) for name in names}


def test_the_readme_lists_every_setting_added_after_the_first_release(tmp_path, monkeypatch):
    settings = accepted(tmp_path, monkeypatch)
    in_table = listed((REPO / "README.md").read_text(encoding="utf-8"))
    missing = settings - first_release() - in_table
    assert not missing, f"add to the table in README.md, {HEADING}: {sorted(missing)}"
    assert not in_table - settings, "the table names a setting that no parser accepts"


def test_the_keys_of_the_first_release_are_still_accepted(tmp_path, monkeypatch):
    assert not first_release() - accepted(tmp_path, monkeypatch)


def test_the_changelog_points_to_the_table():
    head = (REPO / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ", 1)[0]
    assert "README.md#settings-by-release" in head
