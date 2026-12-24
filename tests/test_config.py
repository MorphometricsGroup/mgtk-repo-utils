# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

from mgtk_repo_utils import __version__
from mgtk_repo_utils.config import ConfigError, load, resolve_config_path, resolve_root
from support import Repo


def load_text(tmp_path: Path, text: str):
    path = tmp_path / "mgtk-repo-utils.toml"
    path.write_text(text, encoding="utf-8")
    return load(path, tmp_path)


def fail(tmp_path: Path, text: str) -> str:
    with pytest.raises(ConfigError) as info:
        load_text(tmp_path, text)
    return str(info.value)


def test_minimal_file_has_no_tools_enabled(tmp_path):
    config = load_text(tmp_path, "schema = 1\n")
    assert config.lang == "en"
    assert (config.table("issues"), config.table("freeze"), config.table("links")) == (None, None, None)


def test_issues_defaults_are_exactly_the_documented_ones(tmp_path):
    cfg = load_text(tmp_path, "schema = 1\n[issues]\n").table("issues")
    assert cfg is not None
    assert (cfg.dir, cfg.items, cfg.template) == ("issues", "items", "_template.md")
    assert (cfg.read, cfg.untracked, cfg.untracked_rows) == ("tracked", "warn", "warn")
    assert cfg.id_pattern == r"\d{8}_[a-z0-9-]+"
    assert cfg.id_regex.fullmatch("20260101_a-b")
    assert (cfg.id_field, cfg.title, cfg.items_allow) == ("required", "field", ())
    assert cfg.active == ("in_progress", "blocked", "open")
    assert cfg.deferred == ("deferred",)
    assert cfg.terminal == ("closed", "wont_fix")
    assert cfg.status_check is True
    assert (cfg.priority, cfg.type, cfg.on_terminal) == ((), (), ())
    assert cfg.closed_only_when_terminal is False
    assert cfg.views == ()


def test_view_defaults_are_exactly_the_documented_ones(tmp_path):
    text = 'schema = 1\nlang = "ja"\n[issues.views."README.md"]\nmarker = "m"\n'
    (view,) = load_text(tmp_path, text).table("issues").views
    assert view.file == "README.md"
    assert view.lang == "ja"
    assert view.show == ("counts", "active", "deferred")
    assert view.sections is True
    assert view.link == "issue"
    assert view.columns == ("issue", "title", "created")
    assert view.extra_columns == {}
    assert view.sort == ("created",)
    assert view.group_by == ""
    assert view.empty == "nothing"


def test_id_pattern_is_ascii_only(tmp_path):
    cfg = load_text(tmp_path, "schema = 1\n[issues]\n").table("issues")
    assert not cfg.id_regex.fullmatch("２０２６０１０１_a")


def test_freeze_and_links_defaults(tmp_path):
    config = load_text(tmp_path, 'schema = 1\n[freeze]\npaths = [".x"]\n[links]\n')
    assert (config.table("freeze").allow, config.table("freeze").mode, config.table("freeze").reason) == ((), "subset", "")
    assert config.table("freeze").paths == (".x",)
    assert (config.table("links").read, config.table("links").untracked) == ("tracked", "warn")
    assert (config.table("links").anchors, config.table("links").exclude, config.table("links").ignore_targets) == (
        False,
        (),
        (),
    )


def test_full_example_of_the_design_is_accepted(tmp_path):
    text = """
schema = 1
requires = "0.1"
lang = "ja"
[issues]
dir = "issues"
items = "items"
template = "_template.md"
read = "tracked"
untracked = "warn"
untracked_rows = "warn"
id_pattern = '\\d{8}_[a-z0-9-]+'
id_field = "required"
title = "field"
items_allow = [".gitkeep"]
[issues.status]
active = ["in_progress", "blocked", "open"]
deferred = ["deferred"]
terminal = ["closed", "wont_fix"]
check = true
[issues.fields]
priority = ["critical", "high", "medium", "low"]
type = ["bug", "feature", "task", "chore", "question"]
on_terminal = ["closed", "closed_by"]
closed_only_when_terminal = true
[issues.views."README.md"]
marker = "issues-active"
lang = "ja"
show = ["counts", "active", "deferred"]
sections = true
link = "issue"
columns = ["issue", "title", "priority", "created"]
extra_columns = { blocked = ["blocked_by"] }
sort = ["priority", "created"]
group_by = ""
empty = "nothing"
[freeze]
paths = [".vscode"]
allow = []
mode = "subset"
reason = ""
[links]
read = "tracked"
untracked = "warn"
anchors = true
exclude = ["archive/**"]
ignore_targets = ['^\\$']
"""
    config = load_text(tmp_path, text)
    assert config.table("issues").views[0].extra_columns == {"blocked": ("blocked_by",)}
    assert config.table("links").anchors is True


def test_missing_file_is_an_error_naming_the_remedy(tmp_path):
    with pytest.raises(ConfigError, match="--config"):
        load(tmp_path / "absent.toml", tmp_path)


def test_invalid_toml_is_an_error(tmp_path):
    assert "invalid TOML" in fail(tmp_path, "schema = \n")


def test_schema_is_required(tmp_path):
    assert "schema = 1" in fail(tmp_path, "lang = 'en'\n")


@pytest.mark.parametrize("value", ["2", '"1"'])
def test_schema_must_be_one(tmp_path, value):
    fail(tmp_path, f"schema = {value}\n")


def test_requires_newer_than_this_copy_names_both_versions(tmp_path):
    message = fail(tmp_path, 'schema = 1\nrequires = "9.0"\n')
    assert "9.0" in message and __version__ in message


def test_requires_satisfied_by_this_release(tmp_path):
    load_text(tmp_path, 'schema = 1\nrequires = "0.1"\n')
    load_text(tmp_path, 'schema = 1\nrequires = "0.1.0"\n')


def test_requires_must_look_like_a_version(tmp_path):
    fail(tmp_path, 'schema = 1\nrequires = "latest"\n')
    fail(tmp_path, "schema = 1\nrequires = 1\n")


def test_requires_is_checked_before_unknown_keys_so_newer_files_explain_themselves(tmp_path):
    message = fail(tmp_path, 'schema = 1\nrequires = "9.0"\nfuture_key = 1\n')
    assert "requires" in message


@pytest.mark.parametrize(
    "text",
    [
        "schema = 1\nlangg = 'en'\n",
        "schema = 1\n[issues]\nreed = 'tracked'\n",
        "schema = 1\n[issues.status]\nactive = []\nchek = true\n",
        "schema = 1\n[issues.fields]\nprio = []\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\ncolumn = []\n",
        "schema = 1\n[freeze]\npaths = []\nmodus = 'x'\n",
        "schema = 1\n[links]\nanchor = true\n",
    ],
)
def test_unknown_keys_are_errors_naming_this_version(tmp_path, text):
    message = fail(tmp_path, text)
    assert "unknown" in message and __version__ in message


def test_unknown_table_is_an_error(tmp_path):
    message = fail(tmp_path, "schema = 1\n[issues.bogus]\nx = 1\n")
    assert "unknown table" in message and "issues.bogus" in message
    assert "unknown table" in fail(tmp_path, "schema = 1\n[future]\n")


@pytest.mark.parametrize(
    "text",
    [
        "schema = 1\nlang = 3\n",
        "schema = 1\n[issues]\ndir = 3\n",
        "schema = 1\n[issues]\nitems_allow = 'x'\n",
        "schema = 1\n[issues]\nitems_allow = [1]\n",
        "schema = 1\n[issues.status]\nactive = ['a', 2]\n",
        "schema = 1\n[issues.status]\ncheck = 'yes'\n",
        "schema = 1\n[issues.fields]\npriority = 'high'\n",
        "schema = 1\n[issues.fields]\nclosed_only_when_terminal = 1\n",
        "schema = 1\nissues = 'x'\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 3\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nsections = 'no'\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nextra_columns = { open = 'x' }\n",
        "schema = 1\n[freeze]\npaths = 'x'\n",
        "schema = 1\n[links]\nanchors = 'yes'\n",
    ],
)
def test_type_mismatches_are_errors(tmp_path, text):
    fail(tmp_path, text)


@pytest.mark.parametrize(
    "text",
    [
        "schema = 1\nlang = 'fr'\n",
        "schema = 1\n[issues]\nread = 'index'\n",
        "schema = 1\n[issues]\nuntracked = 'ignore'\n",
        "schema = 1\n[issues]\nuntracked_rows = 'ignore'\n",
        "schema = 1\n[issues]\nid_field = 'maybe'\n",
        "schema = 1\n[issues]\ntitle = 'h1'\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nlink = 'both'\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nempty = 'x'\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nshow = ['rows']\n",
        "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nlang = 'fr'\n",
        "schema = 1\n[freeze]\npaths = ['x']\nmode = 'loose'\n",
        "schema = 1\n[links]\nread = 'index'\n",
    ],
)
def test_enums_take_only_listed_values(tmp_path, text):
    assert "must be one of" in fail(tmp_path, text)


@pytest.mark.parametrize("marker", ["Issues", "a b", "a_b", "", "a:b"])
def test_marker_name_must_match_the_grammar(tmp_path, marker):
    text = f"schema = 1\n[issues.views.'R.md']\nmarker = '{marker}'\n"
    assert "[a-z0-9-]+" in fail(tmp_path, text)


def test_marker_is_required_for_a_view(tmp_path):
    assert "marker" in fail(tmp_path, "schema = 1\n[issues.views.'R.md']\n")


def test_freeze_paths_are_required(tmp_path):
    assert "paths" in fail(tmp_path, "schema = 1\n[freeze]\n")


def test_invalid_regular_expressions_are_errors(tmp_path):
    assert "regular expression" in fail(tmp_path, "schema = 1\n[issues]\nid_pattern = '('\n")
    assert "regular expression" in fail(
        tmp_path, "schema = 1\n[links]\nignore_targets = ['(']\n"
    )


def test_a_status_in_two_classes_is_an_error(tmp_path):
    text = "schema = 1\n[issues.status]\nactive = ['a']\ndeferred = ['a']\n"
    assert "more than one class" in fail(tmp_path, text)


def test_view_file_name_must_be_plain(tmp_path):
    assert "plain file name" in fail(tmp_path, "schema = 1\n[issues.views.'sub/R.md']\nmarker = 'm'\n")


def test_extra_columns_must_name_configured_statuses(tmp_path):
    text = "schema = 1\n[issues.views.'R.md']\nmarker = 'm'\nextra_columns = { bloked = ['x'] }\n"
    assert "bloked" in fail(tmp_path, text)


def test_configuration_errors_use_the_configured_language(tmp_path):
    message = fail(tmp_path, "schema = 1\nlang = 'ja'\n[issues]\nreed = 'x'\n")
    assert "未知のキー" in message


def test_root_defaults_to_the_git_top_level_of_the_current_directory(tmp_path):
    repo = Repo(tmp_path / "repo")
    nested = repo.root / "a" / "b"
    nested.mkdir(parents=True)
    assert resolve_root(None, nested) == repo.root.resolve()


def test_root_defaults_to_the_current_directory_outside_a_work_tree(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    assert resolve_root(None, plain) == plain.resolve()


def test_root_option_overrides_and_resolves_against_the_current_directory(tmp_path):
    (tmp_path / "x").mkdir()
    assert resolve_root("x", tmp_path) == (tmp_path / "x").resolve()
    assert resolve_root(str(tmp_path / "x"), Path("/")) == (tmp_path / "x").resolve()


def test_root_must_be_a_directory(tmp_path):
    with pytest.raises(ConfigError, match="--root"):
        resolve_root("absent", tmp_path)


def test_config_path_defaults_to_the_configuration_file_in_the_root(tmp_path):
    assert resolve_config_path(None, tmp_path, Path("/elsewhere")) == tmp_path / "mgtk-repo-utils.toml"
    assert resolve_config_path("alt.toml", tmp_path, tmp_path / "cwd") == (
        tmp_path / "cwd" / "alt.toml"
    ).resolve()


# [clone] (design section 13)

CLONE = """\
schema = 1
[clone]
roots = { work = "~/src", ops = "~/src/ops", env = "$EXAMPLE_ROOT" }
urls = ["git@github.com:example/*"]
[[clone.sources]]
file = "registry/repos.yaml"
entries = "teams[].services[]"
root = "ops"
url = "git@github.com:{repo}.git"
"""


def clone_fail(tmp_path: Path, old: str, new: str) -> str:
    assert old in CLONE
    return fail(tmp_path, CLONE.replace(old, new, 1))


def test_clone_source_defaults_are_exactly_the_documented_ones(tmp_path):
    clone = load_text(tmp_path, CLONE).table("clone")
    assert clone is not None
    assert clone.roots == {"work": "~/src", "ops": "~/src/ops", "env": "$EXAMPLE_ROOT"}
    assert clone.urls == ("git@github.com:example/*",)
    (source,) = clone.sources
    assert source.name == "clone.sources[0]"
    assert (source.file, source.entries, source.root) == (
        "registry/repos.yaml",
        "teams[].services[]",
        "ops",
    )
    assert (source.id, source.aliases, source.dir, source.local, source.exclude) == (
        "",
        "",
        "id",
        "",
        (),
    )


def test_a_file_without_a_clone_table_disables_the_clone_tools(tmp_path):
    assert load_text(tmp_path, "schema = 1\n").table("clone") is None


@pytest.mark.parametrize("key", ["roots", "urls", "sources"])
def test_roots_urls_and_sources_are_required(tmp_path, key):
    lines = [line for line in CLONE.splitlines() if not line.startswith(key)]
    if key == "sources":
        lines = lines[: lines.index("[[clone.sources]]")]
    assert f"`clone.{key}` is required" in fail(tmp_path, "\n".join(lines) + "\n")


@pytest.mark.parametrize("key", ["file", "entries", "root", "url"])
def test_a_source_requires_file_entries_root_and_url(tmp_path, key):
    text = "\n".join(line for line in CLONE.splitlines() if not line.startswith(f"{key} ="))
    assert f"`clone.sources[0].{key}` is required" in fail(tmp_path, text + "\n")


@pytest.mark.parametrize(
    "text",
    ["~/src/", "~/src//ops", "~/./src", "~/src/..", "src", "~", "$1ROOT", "${ROOT}", "$ROOT/x", "/a\tb", "~/a\u0085b", "/a\u2028b"],
)
def test_a_root_outside_the_three_forms_is_an_error(tmp_path, text):
    message = clone_fail(tmp_path, '"~/src/ops"', f'"{text}"')
    assert "`clone.roots.ops` must be `~/<path>`, `/<path>` or `$NAME` alone" in message


def test_a_root_name_must_be_a_plain_key(tmp_path):
    message = clone_fail(tmp_path, "work =", '"a b" =')
    assert "root name 'a b' in `clone.roots` must match [A-Za-z0-9_-]+" in message


@pytest.mark.parametrize("key", ["roots = {}", "urls = []"])
def test_empty_roots_or_urls_are_an_error(tmp_path, key):
    name = key.split(" ")[0]
    old = next(line for line in CLONE.splitlines() if line.startswith(name))
    assert f"`clone.{name}` must not be empty" in clone_fail(tmp_path, old, key)


@pytest.mark.parametrize(
    "pattern",
    [
        "git@github.com:example/*",
        "github.com:example/*",
        "ssh://git@github.com:22/example/*",
        "ssh://github.com/example/**",
        "file:///srv/example/*",
        "/srv/example/**",
    ],
)
def test_url_patterns_with_a_literal_transport_and_host_are_accepted(tmp_path, pattern):
    text = CLONE.replace('"git@github.com:example/*"', f'"{pattern}"', 1)
    assert load_text(tmp_path, text).table("clone").urls == (pattern,)


@pytest.mark.parametrize(
    "pattern",
    [
        "*@github.com:example/*",
        "git@*:example/*",
        "ssh://*/example/*",
        "ssh://github.com",
        "**",
        "example/*",
        "--template=example:*",
        "-oProxyCommand=x:*",
        "git@-oProxyCommand=x:*",
        "ssh://-oProxyCommand=x/*",
        "ssh://git@-oProxyCommand=x/*",
    ],
)
def test_url_patterns_without_a_literal_transport_and_host_are_an_error(tmp_path, pattern):
    message = clone_fail(tmp_path, '"git@github.com:example/*"', f'"{pattern}"')
    assert "must begin with a literal" in message


@pytest.mark.parametrize("file", ["/etc/repos.yaml", "../repos.yaml", "registry/../x.yaml", "a//b.yaml", ""])
def test_a_registry_file_must_stay_inside_the_repository(tmp_path, file):
    message = clone_fail(tmp_path, '"registry/repos.yaml"', f'"{file}"')
    assert "must be a path inside the repository" in message


@pytest.mark.parametrize("entries", ["teams[0]", "teams.[]", ".teams", "teams[].", "te ams", "teams[*]"])
def test_entries_are_keys_joined_by_dots_with_optional_brackets(tmp_path, entries):
    message = clone_fail(tmp_path, '"teams[].services[]"', f'"{entries}"')
    assert "must be keys joined by `.`" in message


def test_a_source_root_must_be_declared(tmp_path):
    assert "which is not in `clone.roots`" in clone_fail(tmp_path, 'root = "ops"', 'root = "other"')


ROUTED = 'root = { by = "class", map = { project = "work", template = "ops" } }'


def clone_source(tmp_path: Path, extra: str, root: str = 'root = "ops"'):
    text = CLONE.replace('root = "ops"', root, 1) + extra
    return load_text(tmp_path, text).table("clone").sources[0]


def test_a_routed_root_is_a_by_key_and_a_map_to_declared_roots(tmp_path):
    root = clone_source(tmp_path, "", ROUTED).root
    assert (root.by, root.map) == ("class", {"project": "work", "template": "ops"})


def test_a_source_without_a_name_is_called_by_its_position(tmp_path):
    source = clone_source(tmp_path, "")
    assert (source.name, source.declared, source.display) == ("clone.sources[0]", "", "clone.sources[0]")


def test_a_declared_name_is_what_reports_call_the_source(tmp_path):
    source = clone_source(tmp_path, 'name = "services"\n')
    assert (source.name, source.display) == ("clone.sources[0]", "services")


@pytest.mark.parametrize("name", ["", "a b", "a.b", "é"])
def test_a_source_name_must_match_the_key_pattern(tmp_path, name):
    message = fail(tmp_path, CLONE + f'name = "{name}"\n')
    assert "`clone.sources[0].name` must match" in message


def test_two_sources_cannot_share_a_name(tmp_path):
    block = CLONE.split("[[clone.sources]]\n", 1)[1]
    text = CLONE + 'name = "a"\n[[clone.sources]]\n' + block + 'name = "a"\n'
    message = fail(tmp_path, text)
    assert "`clone.sources[1].name`" in message and "`clone.sources[0]` already uses" in message


def test_sources_with_different_names_load(tmp_path):
    block = CLONE.split("[[clone.sources]]\n", 1)[1]
    text = CLONE + 'name = "a"\n[[clone.sources]]\n' + block + 'name = "b"\n'
    assert [s.display for s in load_text(tmp_path, text).table("clone").sources] == ["a", "b"]


@pytest.mark.parametrize("by", ["", "a b", "a.b"])
def test_the_by_key_of_a_routed_root_must_match_the_key_pattern(tmp_path, by):
    root = f'root = {{ by = "{by}", map = {{ a = "work" }} }}'
    assert "`clone.sources[0].root.by` must name a key" in fail(tmp_path, CLONE.replace('root = "ops"', root, 1))


def test_the_map_of_a_routed_root_must_not_be_empty(tmp_path):
    message = fail(tmp_path, CLONE.replace('root = "ops"', 'root = { by = "class", map = {} }', 1))
    assert "`clone.sources[0].root.map` must not be empty" in message


def test_the_map_of_a_routed_root_names_declared_roots(tmp_path):
    root = 'root = { by = "class", map = { a = "work", b = "other" } }'
    message = fail(tmp_path, CLONE.replace('root = "ops"', root, 1))
    assert "`clone.sources[0].root.map.b`" in message and "not in `clone.roots`" in message


def test_the_map_of_a_routed_root_holds_strings(tmp_path):
    root = 'root = { by = "class", map = { a = 1 } }'
    assert "`clone.sources[0].root.map.a` must be a string" in fail(
        tmp_path, CLONE.replace('root = "ops"', root, 1)
    )


@pytest.mark.parametrize("root", ['{ by = "class" }', '{ map = { a = "work" } }'])
def test_a_routed_root_requires_by_and_map(tmp_path, root):
    message = fail(tmp_path, CLONE.replace('root = "ops"', f"root = {root}", 1))
    assert "is required" in message


def test_a_routed_root_rejects_unknown_keys(tmp_path):
    root = 'root = { by = "class", map = { a = "work" }, other = 1 }'
    assert "unknown key `clone.sources[0].root.other`" in fail(tmp_path, CLONE.replace('root = "ops"', root, 1))


def test_defaults_are_strings_by_key(tmp_path):
    source = clone_source(tmp_path, 'defaults = { class = "project", status = "active" }\n')
    assert source.defaults == {"class": "project", "status": "active"}
    assert "`clone.sources[0].defaults.class` must be a string" in fail(
        tmp_path, CLONE + "defaults = { class = 1 }\n"
    )


def test_sets_are_conditions_of_key_to_string_lists_and_an_empty_one_is_allowed(tmp_path):
    source = clone_source(tmp_path, 'sets = { all = {}, live = { status = ["active", "new"], class = ["a"] } }\n')
    assert source.sets == {"all": {}, "live": {"status": ("active", "new"), "class": ("a",)}}


@pytest.mark.parametrize(
    ("sets", "fragment"),
    [
        ('{ "a b" = {} }', "set name 'a b' in `clone.sources[0].sets`"),
        ('{ a = { "x y" = ["v"] } }', "key 'x y' in the condition `clone.sources[0].sets.a`"),
        ('{ a = { status = "active" } }', "`clone.sources[0].sets.a.status` must be an array of strings"),
        ('{ a = { status = [1] } }', "`clone.sources[0].sets.a.status` must be an array of strings"),
        ('{ a = ["active"] }', "`clone.sources[0].sets.a` must be a table"),
    ],
)
def test_sets_are_validated(tmp_path, sets, fragment):
    assert fragment in fail(tmp_path, CLONE + f"sets = {sets}\n")


def test_a_key_designed_for_later_is_rejected_with_this_copys_version(tmp_path):
    message = fail(tmp_path, CLONE + 'all = { status = ["active"] }\n')
    assert "unknown" in message and __version__ in message


@pytest.mark.parametrize("url", ["{}", "{a.b}", "{repo", "repo}", "{{repo}}", "x{repo}y}"])
def test_a_url_template_has_only_key_placeholders(tmp_path, url):
    message = clone_fail(tmp_path, '"git@github.com:{repo}.git"', f'"{url}"')
    assert "is not a valid template" in message


@pytest.mark.parametrize("key", ["id", "aliases", "local"])
def test_id_aliases_and_local_name_a_key_or_are_empty(tmp_path, key):
    assert load_text(tmp_path, CLONE + f'{key} = ""\n').table("clone") is not None
    assert f"`clone.sources[0].{key}` must name a key" in fail(tmp_path, CLONE + f'{key} = "a.b"\n')


def test_dir_is_id_or_url(tmp_path):
    assert load_text(tmp_path, CLONE + 'dir = "url"\n').table("clone").sources[0].dir == "url"
    assert "`clone.sources[0].dir` must be one of" in fail(tmp_path, CLONE + 'dir = "name"\n')


def test_sources_must_be_an_array_of_tables(tmp_path):
    text = CLONE.replace("[[clone.sources]]", "[clone.sources]", 1)
    assert "`clone.sources` must be an array of tables" in fail(tmp_path, text)


# --- [issues.roles] (design section 18) -------------------------------------------------------


def roles(tmp_path: Path, body: str):
    return load_text(tmp_path, "schema = 1\n[issues]\n[issues.roles]\n" + body).table("issues").roles


def test_no_roles_table_and_an_empty_one_declare_nothing(tmp_path):
    assert load_text(tmp_path, "schema = 1\n[issues]\n").table("issues").roles == ()
    assert roles(tmp_path, "") == ()


def test_a_declared_heading_role_defaults_to_exact_matching_at_level_two(tmp_path):
    (role,) = roles(tmp_path, 'steps = { heading = "Steps" }\n')
    assert (role.name, role.headings, role.prefix, role.level) == ("steps", ("Steps",), False, 2)


def test_a_heading_role_takes_a_list_a_match_and_a_level(tmp_path):
    (role,) = roles(
        tmp_path,
        'acceptance_criteria = { heading = ["A", "B"], match = "prefix", level = 3 }\n',
    )
    assert (role.headings, role.prefix, role.level) == (("A", "B"), True, 3)


def test_a_key_role_names_a_frontmatter_key(tmp_path):
    (role,) = roles(tmp_path, 'parent = { key = "up" }\n')
    assert (role.name, role.key, role.value_prefix) == ("parent", "up", "")


def test_a_key_role_takes_the_prefix_of_its_value(tmp_path):
    (role,) = roles(tmp_path, 'parent = { key = "parent", prefix = "issue:" }\n')
    assert (role.key, role.value_prefix) == ("parent", "issue:")


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ('log = { heading = "D" }\n', "is not a role key"),
        ('children = { key = "c" }\n', "is not a role key"),
        ("steps = {}\n", "issues.roles.steps.heading` is required"),
        ("parent = {}\n", "issues.roles.parent.key` is required"),
        ('steps = { heading = "S", key = "k" }\n', "issues.roles.steps.key"),
        ('parent = { key = "k", heading = "S" }\n', "issues.roles.parent.heading"),
        ('parent = { key = "k", level = 2 }\n', "issues.roles.parent.level"),
        ('steps = { heading = "S", other = 1 }\n', "unknown key"),
        ('steps = { heading = "" }\n', "none empty"),
        ('steps = { heading = [] }\n', "none empty"),
        ('steps = { heading = ["S", ""] }\n', "none empty"),
        ('steps = { heading = " S" }\n', "none empty"),
        ('steps = { heading = "S " }\n', "none empty"),
        ("steps = { heading = 3 }\n", "none empty"),
        ('steps = { heading = "S", match = "regex" }\n', "must be one of"),
        ('steps = { heading = "S", level = 1 }\n', "from 2 to 6"),
        ('steps = { heading = "S", level = 7 }\n', "from 2 to 6"),
        ('steps = { heading = "S", level = true }\n', "from 2 to 6"),
        ('steps = { heading = "S", level = "2" }\n', "from 2 to 6"),
        ('parent = { key = "" }\n', "frontmatter key name"),
        ('parent = { key = "a b" }\n', "frontmatter key name"),
        ('parent = { key = "1a" }\n', "frontmatter key name"),
        ("parent = { key = 3 }\n", "must be a string"),
        ('parent = { key = "status" }\n', "frontmatter key name"),
        ('parent = { key = "blocked_by" }\n', "frontmatter key name"),
        ('steps = "Steps"\n', "must be a table"),
        # decisions (revision 8)
        ("decisions = {}\n", "issues.roles.decisions.heading` is required"),
        ('decisions = { heading = "D", key = "k" }\n', "issues.roles.decisions.key"),
        ('decisions = { heading = "D", level = 6 }\n', "from 2 to 5"),
        ('decisions = { heading = "D", level = 1 }\n', "from 2 to 5"),
        ('steps = { heading = "S", fields = {} }\n', "issues.roles.steps.fields` does not belong"),
        ('parent = { key = "k", fields = {} }\n', "issues.roles.parent.fields` does not belong"),
        ('decisions = { heading = "D", fields = "decided" }\n', "must be a table"),
        ('decisions = { heading = "D", fields = { reason = "r" } }\n', "unknown key"),
        ('decisions = { heading = "D", fields = { decided = 3 } }\n', "must be a string"),
        ('decisions = { heading = "D", fields = { decided = "" } }\n', "name of a field"),
        ('decisions = { heading = "D", fields = { decided = " d" } }\n', "name of a field"),
        ('decisions = { heading = "D", fields = { decided = "d\u3000" } }\n', "name of a field"),
        ('decisions = { heading = "D", fields = { decided = "a：b" } }\n', "name of a field"),
        ('decisions = { heading = "D", fields = { decided = "a: b" } }\n', "name of a field"),
        ('decisions = { heading = "D", fields = { decided = "a:\\tb" } }\n', "name of a field"),
        (
            'decisions = { heading = "D", fields = { decided = "x", superseded_by = "x" } }\n',
            "both",
        ),
        # the prefix of a parent (revision 9)
        ('parent = { prefix = "issue:" }\n', "issues.roles.parent.key` is required"),
        ('parent = { key = "k", prefix = "" }\n', "before the id"),
        ('parent = { key = "k", prefix = " issue:" }\n', "before the id"),
        ('parent = { key = "k", prefix = "issue: " }\n', "before the id"),
        ('parent = { key = "k", prefix = "issue:\u3000" }\n', "before the id"),
        ('parent = { key = "k", prefix = 3 }\n', "must be a string"),
        ('parent = { key = "k", prefix = ["issue:"] }\n', "must be a string"),
        ('steps = { heading = "S", prefix = "x" }\n', "issues.roles.steps.prefix` does not belong"),
        (
            'decisions = { heading = "D", prefix = "x" }\n',
            "issues.roles.decisions.prefix` does not belong",
        ),
    ],
)
def test_role_declaration_errors_are_configuration_errors(tmp_path, body, expected):
    assert expected in fail(tmp_path, "schema = 1\n[issues]\n[issues.roles]\n" + body)


@pytest.mark.parametrize(
    "body",
    [
        'acceptance_criteria = { heading = "X" }\nsteps = { heading = ["Y", "X"] }\n',
        'acceptance_criteria = { heading = "Done" }\nsteps = { heading = "Do", match = "prefix" }\n',
        'acceptance_criteria = { heading = "Do", match = "prefix" }\n'
        'steps = { heading = "Done 2026" }\n',
        'acceptance_criteria = { heading = "Do", match = "prefix" }\n'
        'steps = { heading = "Do", match = "prefix" }\n',
    ],
)
def test_two_roles_one_heading_could_realize_are_an_error(tmp_path, body):
    assert "can both be realized" in fail(
        tmp_path, "schema = 1\n[issues]\n[issues.roles]\n" + body
    )


def test_roles_at_different_levels_or_without_overlap_may_share_words(tmp_path):
    declared = roles(
        tmp_path,
        'acceptance_criteria = { heading = "X" }\n'
        'steps = { heading = "X", level = 3 }\n',
    )
    assert [r.name for r in declared] == ["acceptance_criteria", "steps"]
    declared = roles(
        tmp_path,
        'acceptance_criteria = { heading = "Done" }\nsteps = { heading = "Do", match = "exact" }\n',
    )
    assert len(declared) == 2


def test_decisions_declare_no_field_by_default(tmp_path):
    (role,) = roles(tmp_path, 'decisions = { heading = "Decisions" }\n')
    assert (role.name, role.headings) == ("decisions", ("Decisions",))
    assert (role.prefix, role.level) == (False, 2)
    assert (role.decided, role.superseded_by) == ("", "")


def test_decisions_take_the_names_of_two_fields(tmp_path):
    (role,) = roles(
        tmp_path,
        'decisions = { heading = "決定", level = 5, '
        'fields = { decided = "日付", superseded_by = "置き換えられた" } }\n',
    )
    assert (role.level, role.decided, role.superseded_by) == (5, "日付", "置き換えられた")


def test_each_field_of_decisions_is_optional(tmp_path):
    (role,) = roles(tmp_path, 'decisions = { heading = "D", fields = {} }\n')
    assert (role.decided, role.superseded_by) == ("", "")
    (role,) = roles(tmp_path, 'decisions = { heading = "D", fields = { decided = "when:it" } }\n')
    assert (role.decided, role.superseded_by) == ("when:it", "")


def test_decisions_and_another_role_may_not_share_a_heading(tmp_path):
    body = 'decisions = { heading = "X" }\nsteps = { heading = "X" }\n'
    assert "can both be realized" in fail(
        tmp_path, "schema = 1\n[issues]\n[issues.roles]\n" + body
    )


@pytest.mark.parametrize(
    ("fields", "expected"),
    [('decided = ""', "欄の名前"), ('decided = "x", superseded_by = "x"', "同じ名前")],
)
def test_the_messages_on_the_fields_of_decisions_exist_in_japanese(tmp_path, fields, expected):
    text = (
        "schema = 1\nlang = 'ja'\n[issues]\n[issues.roles]\n"
        f'decisions = {{ heading = "D", fields = {{ {fields} }} }}\n'
    )
    assert expected in fail(tmp_path, text)


def test_the_message_on_the_prefix_of_a_parent_exists_in_japanese(tmp_path):
    text = (
        "schema = 1\nlang = 'ja'\n[issues]\n[issues.roles]\n"
        "parent = { key = 'parent', prefix = '' }\n"
    )
    assert "id の前" in fail(tmp_path, text)


def test_the_role_messages_exist_in_japanese(tmp_path):
    text = "schema = 1\nlang = 'ja'\n[issues]\n[issues.roles]\nsteps = { heading = '' }\n"
    assert "空文字列" in fail(tmp_path, text)
