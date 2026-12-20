# SPDX-License-Identifier: Apache-2.0
import json

from support import Repo, basic_repo

ROLES = """\
[issues.roles]
acceptance_criteria = { heading = "Acceptance Criteria" }
steps = { heading = ["手順", "Steps"], match = "prefix" }
parent = { key = "parent" }
"""
CONFIG = 'schema = 1\n\n[issues]\n\n' + ROLES
NO_ROLES = "schema = 1\n\n[issues]\n"


def item(stem: str, body: str = "", status: str = "open", **extra: str) -> str:
    lines = ["---", f"id: {stem}", f"title: Title of {stem}", f"status: {status}", "created: 2026-01-01"]
    lines += [f"{key}: {value}" for key, value in extra.items()]
    return "\n".join([*lines, "---", body])


def tracker(tmp_path, items: dict[str, str], config: str = CONFIG) -> Repo:
    repo = basic_repo(tmp_path, config, "# Issues\n")
    for stem, text in items.items():
        repo.write(f"issues/items/{stem}.md", text)
    repo.stage()
    return repo


def roles_of(repo: Repo, *ids: str) -> dict:
    result = repo.run("issues-roles", *ids)
    assert result.code == 0, result.err
    return json.loads(result.out)


def only(tmp_path, body: str, config: str = CONFIG, **extra: str) -> dict:
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", body, **extra)}, config)
    (entry,) = roles_of(repo)["items"]
    return entry


# --- output shape -----------------------------------------------------------------------------


def test_the_design_example_is_printed_with_every_declared_role(tmp_path):
    body = (
        "\n## Acceptance Criteria\n\n- [x] The first condition\n- [ ] The second condition\n"
        "\n## Steps\n"
    )
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", body)})
    data = roles_of(repo)
    assert data["schema"] == 1
    assert data["declared"] == ["acceptance_criteria", "parent", "steps"]
    (entry,) = data["items"]
    assert entry["id"] == "20260101_a"
    assert entry["path"] == "issues/items/20260101_a.md"
    assert entry["title"] == "Title of 20260101_a"
    assert entry["status"] == "open"
    assert entry["roles"]["acceptance_criteria"] == [
        {
            "line": 8,
            "heading": "Acceptance Criteria",
            "tasks": [
                {"line": 10, "state": "done", "mark": "x", "text": "The first condition", "tasks": []},
                {"line": 11, "state": "open", "mark": " ", "text": "The second condition", "tasks": []},
            ],
        }
    ]
    assert entry["roles"]["steps"] == [{"line": 13, "heading": "Steps", "tasks": []}]
    assert entry["roles"]["parent"] is None
    assert entry["children"] == []
    assert entry["undeclared"] == []


def test_the_line_numbers_count_from_one_in_the_file(tmp_path):
    entry = only(tmp_path, "## Acceptance Criteria\n- [ ] a\n")
    section = entry["roles"]["acceptance_criteria"][0]
    assert (section["line"], section["tasks"][0]["line"]) == (7, 8)


def test_a_configuration_without_roles_still_runs_and_reports_every_shaped_section(tmp_path):
    body = "## Acceptance Criteria\n- [ ] a\n\n## Log\n- 2026-01-02 did it\n\n## Prose\ntext\n"
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", body)}, NO_ROLES)
    data = roles_of(repo)
    assert data["declared"] == []
    (entry,) = data["items"]
    assert entry["roles"] == {}
    assert "children" not in entry
    assert entry["undeclared"] == [
        {"line": 7, "shapes": ["checklist"]},
        {"line": 10, "shapes": ["dated-entries"]},
    ]


def test_children_is_present_only_when_parent_is_declared(tmp_path):
    config = 'schema = 1\n[issues]\n[issues.roles]\nsteps = { heading = "Steps" }\n'
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")}, config)
    data = roles_of(repo)
    assert data["declared"] == ["steps"]
    assert set(data["items"][0]["roles"]) == {"steps"}
    assert "children" not in data["items"][0]


def test_the_output_is_one_json_object_on_standard_output(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")})
    result = repo.run("issues-roles")
    assert result.out.count("\n") == 1 and result.err == ""


# --- sections and task items ------------------------------------------------------------------


def test_headings_match_exactly_by_prefix_at_their_level_and_not_by_containing(tmp_path):
    body = (
        "## Acceptance Criteria\n## Acceptance Criteria (old)\n### Acceptance Criteria\n"
        "## Decision: Acceptance Criteria\n## 手順（2026-10-01）\n## Steps ##\n## Steps and notes\n"
    )
    entry = only(tmp_path, body)
    assert [s["heading"] for s in entry["roles"]["acceptance_criteria"]] == ["Acceptance Criteria"]
    assert [s["heading"] for s in entry["roles"]["steps"]] == [
        "手順（2026-10-01）",
        "Steps",
        "Steps and notes",
    ]


def test_a_heading_that_only_contains_the_words_is_not_the_role(tmp_path):
    entry = only(tmp_path, "## Decision about Steps\n- [ ] a\n")
    assert entry["roles"]["steps"] == []


def test_a_role_with_two_sections_reports_both_in_document_order(tmp_path):
    entry = only(tmp_path, "## Steps\n- [ ] a\n## Other\n## Steps\n- [x] b\n")
    assert [(s["line"], [t["text"] for t in s["tasks"]]) for s in entry["roles"]["steps"]] == [
        (7, ["a"]),
        (10, ["b"]),
    ]


def test_a_sub_heading_belongs_to_the_section_with_its_tasks(tmp_path):
    entry = only(tmp_path, "## Steps\n- [ ] a\n### Phase\n- [ ] b\n## Next\n- [ ] c\n")
    (section,) = entry["roles"]["steps"]
    assert [t["text"] for t in section["tasks"]] == ["a", "b"]


def test_a_declared_heading_nested_in_another_section_ends_it(tmp_path):
    config = CONFIG.replace('heading = "Acceptance Criteria" }', 'heading = "Acceptance Criteria", level = 3 }')
    body = "## Steps\n- [ ] a\n### Acceptance Criteria\n- [ ] b\n"
    (entry,) = roles_of(tracker(tmp_path, {"20260101_a": item("20260101_a", body)}, config))["items"]
    assert [t["text"] for t in entry["roles"]["steps"][0]["tasks"]] == ["a"]
    assert [t["text"] for t in entry["roles"]["acceptance_criteria"][0]["tasks"]] == ["b"]


def test_a_closing_sequence_is_not_part_of_the_heading_and_c_sharp_keeps_its_hash(tmp_path):
    config = 'schema = 1\n[issues]\n[issues.roles]\nsteps = { heading = "C#" }\n'
    body = "## C#\n- [ ] a\n## C# ##\n- [ ] b\n"
    (entry,) = roles_of(tracker(tmp_path, {"20260101_a": item("20260101_a", body)}, config))["items"]
    assert [s["heading"] for s in entry["roles"]["steps"]] == ["C#", "C#"]


def test_task_states_marks_and_what_is_not_a_task(tmp_path):
    body = "## Steps\n- [x] a\n- [X] b\n- [ ] c\n- [~] d\n- [1] e\n- [ab] f\n- plain\n"
    (section,) = only(tmp_path, body)["roles"]["steps"]
    assert [(t["state"], t["mark"], t["text"]) for t in section["tasks"]] == [
        ("done", "x", "a"),
        ("done", "X", "b"),
        ("open", " ", "c"),
        ("other", "~", "d"),
    ]


def test_tasks_nest_by_spaces_and_by_tabs_and_through_plain_items(tmp_path):
    body = "## Steps\n- [ ] a\n  - [ ] b\n\t- [x] c\n  - plain\n    - [ ] d\n- [ ] e\n"
    (section,) = only(tmp_path, body)["roles"]["steps"]

    def shape(tasks):
        return [(t["text"], shape(t["tasks"])) for t in tasks]

    assert shape(section["tasks"]) == [
        ("a", [("b", [("c", [])]), ("d", [])]),
        ("e", []),
    ]


def test_text_joins_continuation_and_lazy_lines_and_leaves_out_a_second_paragraph(tmp_path):
    body = "## Steps\n- [ ] first\n  second\nlazy\n\n  other paragraph\n- [ ] next\n"
    (section,) = only(tmp_path, body)["roles"]["steps"]
    assert [t["text"] for t in section["tasks"]] == ["first second lazy", "next"]


def test_tasks_inside_fences_and_html_comments_are_not_read(tmp_path):
    body = (
        "## Steps\n```\n- [ ] fenced\n```\n<!--\n- [ ] example\n-->\n<!-- - [ ] one line -->\n"
        "- [ ] real\n"
    )
    (section,) = only(tmp_path, body)["roles"]["steps"]
    assert [t["text"] for t in section["tasks"]] == ["real"]


def test_a_heading_inside_a_fence_or_a_comment_is_not_a_section(tmp_path):
    entry = only(tmp_path, "```\n## Steps\n```\n<!--\n## Acceptance Criteria\n-->\n")
    assert entry["roles"]["steps"] == [] and entry["roles"]["acceptance_criteria"] == []


def test_a_crlf_body_is_read_as_lf(tmp_path):
    body = "## Steps\r\n- [ ] a\r\n  continued\r\n"
    text = item("20260101_a", body).replace("\n---\n", "\r\n---\r\n").replace("\n", "\r\n")
    repo = tracker(tmp_path, {"20260101_a": text.replace("\r\r", "\r")})
    (section,) = roles_of(repo)["items"][0]["roles"]["steps"]
    assert section["tasks"][0]["text"] == "a continued"


# --- undeclared sections ----------------------------------------------------------------------


def test_undeclared_reports_each_shape_in_order(tmp_path):
    body = (
        "## Both\n- [ ] a\n- 2026-01-02 entry\n\n## Dated\n"
        "- **2026-01-03** x\n- *2026-01-04* y\n- __2026-01-05__ z\n- _2026-01-06_ w\n\n"
        "## Sub dated\n### 2026-02-01 first\n\n## None\ntext\n"
    )
    entry = only(tmp_path, body)
    assert entry["undeclared"] == [
        {"line": 7, "shapes": ["checklist", "dated-entries"]},
        {"line": 11, "shapes": ["dated-entries"]},
        {"line": 17, "shapes": ["dated-entries"]},
    ]


def test_an_invalid_date_is_not_a_dated_entry(tmp_path):
    entry = only(tmp_path, "## Log\n- 2026-02-30 nope\n- 2026-13-01 nope\n- 12026-01-01 nope\n")
    assert entry["undeclared"] == []


def test_only_other_tasks_do_not_make_a_checklist(tmp_path):
    entry = only(tmp_path, "## Plan\n- [~] a\n- [-] b\n")
    assert entry["undeclared"] == []


def test_a_task_in_a_sub_heading_counts_for_the_level_two_section(tmp_path):
    entry = only(tmp_path, "## Plan\n### Part\n- [ ] a\n")
    assert entry["undeclared"] == [{"line": 7, "shapes": ["checklist"]}]


def test_text_before_the_first_level_two_heading_and_level_one_sections_are_never_reported(tmp_path):
    entry = only(tmp_path, "- [ ] before\n\n# Title\n- [ ] under the title\n\n### Deep\n- [ ] x\n")
    assert entry["undeclared"] == []


def test_a_declared_section_is_not_reported_as_undeclared(tmp_path):
    entry = only(tmp_path, "## Steps\n- [ ] a\n")
    assert entry["undeclared"] == []


def test_a_declared_level_three_heading_ends_an_undeclared_section(tmp_path):
    config = CONFIG.replace('heading = "Acceptance Criteria" }', 'heading = "Acceptance Criteria", level = 3 }')
    body = "## Plan\n### Acceptance Criteria\n- [ ] a\n"
    (entry,) = roles_of(tracker(tmp_path, {"20260101_a": item("20260101_a", body)}, config))["items"]
    assert entry["undeclared"] == []


# --- parent and children ----------------------------------------------------------------------


def family(tmp_path, **parents: str) -> Repo:
    return tracker(
        tmp_path,
        {
            "20260101_a": item("20260101_a", status="open", **parents.get("a", {})),
            "20260102_b": item("20260102_b", status="closed", **parents.get("b", {})),
            "20260103_c": item("20260103_c", status="deferred", **parents.get("c", {})),
        },
    )


def by_id(repo: Repo) -> dict[str, dict]:
    return {entry["id"]: entry for entry in roles_of(repo)["items"]}


def test_a_parent_that_resolves_lists_the_child_in_id_order_across_statuses(tmp_path):
    repo = family(
        tmp_path,
        b={"parent": "20260101_a"},
        c={"parent": "20260101_a"},
    )
    entries = by_id(repo)
    assert entries["20260101_a"]["children"] == ["20260102_b", "20260103_c"]
    assert entries["20260102_b"]["roles"]["parent"] == {"value": "20260101_a", "resolved": True}


def test_a_parent_naming_the_item_itself_does_not_resolve(tmp_path):
    entries = by_id(family(tmp_path, a={"parent": "20260101_a"}))
    assert entries["20260101_a"]["roles"]["parent"] == {
        "value": "20260101_a",
        "resolved": False,
        "reason": "self",
    }
    assert entries["20260101_a"]["children"] == []


def test_a_parent_naming_no_item_is_reported_as_written(tmp_path):
    entries = by_id(family(tmp_path, a={"parent": "20250101_gone"}))
    assert entries["20260101_a"]["roles"]["parent"] == {
        "value": "20250101_gone",
        "resolved": False,
        "reason": "no-item",
    }


def test_an_empty_null_or_absent_parent_means_no_parent(tmp_path):
    entries = by_id(family(tmp_path, a={"parent": '""'}, b={"parent": "null"}))
    assert [entries[i]["roles"]["parent"] for i in sorted(entries)] == [None, None, None]


def test_a_cycle_is_printed_as_written(tmp_path):
    repo = family(tmp_path, a={"parent": "20260102_b"}, b={"parent": "20260101_a"})
    entries = by_id(repo)
    assert entries["20260101_a"]["children"] == ["20260102_b"]
    assert entries["20260102_b"]["children"] == ["20260101_a"]


def test_a_parent_value_the_reader_rejects_is_a_problem_of_both_tools(tmp_path):
    repo = family(tmp_path, a={"parent": "a: b"})
    result = repo.run("issues-roles")
    assert result.code == 1 and result.out == ""
    assert "20260101_a.md" in result.err and "parent" in result.err
    checked = repo.run("issues-view", "--check")
    assert checked.code == 1 and "parent" in checked.out


def test_the_parent_key_is_not_read_without_the_role(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", parent="a: b")}, NO_ROLES)
    assert repo.run("issues-view", "--check").code == 0


def test_a_key_a_view_also_names_is_read_as_that_scalar(tmp_path):
    config = (
        "schema = 1\n[issues]\n[issues.roles]\nparent = { key = \"up\" }\n"
        '[issues.views."README.md"]\nmarker = "issues-active"\ncolumns = ["issue", "up"]\n'
    )
    repo = basic_repo(tmp_path, config)
    repo.write("issues/items/20260101_a.md", item("20260101_a", up="- x"))
    repo.stage()
    assert repo.run("issues-view", "--check").code == 1


def test_an_untracked_parent_is_absent_under_tracked_reading(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", parent="20260102_b")})
    repo.write("issues/items/20260102_b.md", item("20260102_b"))
    result = repo.run("issues-roles")
    assert result.code == 0 and "20260102_b" in result.err
    data = json.loads(result.out)
    assert [e["id"] for e in data["items"]] == ["20260101_a"]
    assert data["items"][0]["roles"]["parent"]["reason"] == "no-item"


def test_an_untracked_item_with_a_demoted_problem_is_absent_under_worktree_reading(tmp_path):
    config = CONFIG.replace("[issues]\n", '[issues]\nread = "worktree"\n', 1)
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a", parent="20260102_b")}, config)
    repo.write("issues/items/20260102_b.md", item("20260102_b").replace("status: open\n", ""))
    result = repo.run("issues-roles")
    assert result.code == 0, result.err
    assert "20260102_b" in result.err
    data = json.loads(result.out)
    assert [e["id"] for e in data["items"]] == ["20260101_a"]
    assert data["items"][0]["roles"]["parent"]["reason"] == "no-item"


def test_a_clean_untracked_item_is_read_under_worktree_reading(tmp_path):
    config = CONFIG.replace("[issues]\n", '[issues]\nread = "worktree"\n', 1)
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")}, config)
    repo.write("issues/items/20260102_b.md", item("20260102_b", parent="20260101_a"))
    data = json.loads(repo.run("issues-roles").out)
    assert data["items"][0]["children"] == ["20260102_b"]


# --- selecting ids, exit codes ----------------------------------------------------------------


def test_ids_select_the_output_in_the_order_given_while_every_item_is_read(tmp_path):
    repo = family(tmp_path, b={"parent": "20260101_a"})
    data = roles_of(repo, "20260103_c", "20260101_a")
    assert [e["id"] for e in data["items"]] == ["20260103_c", "20260101_a"]
    assert data["items"][1]["children"] == ["20260102_b"]


def test_with_no_ids_every_item_is_printed_in_id_order(tmp_path):
    repo = tracker(
        tmp_path, {"20260102_b": item("20260102_b"), "20260101_a": item("20260101_a")}
    )
    assert [e["id"] for e in roles_of(repo)["items"]] == ["20260101_a", "20260102_b"]


def test_an_id_that_names_no_item_is_a_usage_error(tmp_path):
    repo = family(tmp_path)
    result = repo.run("issues-roles", "20260101_a", "20269999_nope")
    assert result.code == 2 and result.out == ""
    assert "20269999_nope" in result.err


def test_an_id_given_twice_is_a_usage_error(tmp_path):
    result = family(tmp_path).run("issues-roles", "20260101_a", "20260101_a")
    assert result.code == 2 and result.out == ""
    assert "more than once" in result.err


def test_a_frontmatter_problem_in_an_item_not_asked_for_is_exit_one_with_nothing_on_stdout(tmp_path):
    repo = tracker(
        tmp_path,
        {
            "20260101_a": item("20260101_a"),
            "20260102_b": item("20260102_b").replace("created: 2026-01-01\n", ""),
        },
    )
    result = repo.run("issues-roles", "20260101_a")
    assert result.code == 1 and result.out == ""
    assert "issues/items/20260102_b.md: `created` is required" in result.err
    assert result.err.startswith("issues-roles: 1 problem(s)")


def test_a_layout_problem_is_exit_one(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")})
    repo.write("issues/items/bad name.md", "x")
    repo.stage()
    result = repo.run("issues-roles")
    assert result.code == 1 and result.out == ""


def test_a_stale_view_does_not_count(tmp_path):
    config = CONFIG + (
        '\n[issues.views."README.md"]\nmarker = "issues-active"\n'
    )
    repo = basic_repo(
        tmp_path,
        config,
        "# Issues\n<!-- BEGIN GENERATED: issues-active -->\nstale\n<!-- END GENERATED: issues-active -->\n",
    )
    repo.write("issues/items/20260101_a.md", item("20260101_a"))
    repo.stage()
    assert repo.run("issues-view", "--check").code == 1
    assert repo.run("issues-roles").code == 0


def test_a_configuration_error_is_exit_two(tmp_path):
    repo = tracker(
        tmp_path, {"20260101_a": item("20260101_a")}, "schema = 1\n[issues]\n[issues.roles]\nlog = { heading = 'L' }\n"
    )
    result = repo.run("issues-roles")
    assert result.code == 2 and result.out == ""
    assert "is not a role key" in result.err


def test_without_the_issues_table_the_tool_is_disabled(tmp_path):
    repo = Repo(tmp_path / "repo")
    repo.write("mgtk-repo-utils.toml", "schema = 1\n")
    result = repo.run("issues-roles")
    assert result.code == 2 and "[issues] is absent" in result.err


def test_warnings_go_to_standard_error_and_leave_the_exit_code(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")})
    repo.write("issues/items/20260102_b.md", item("20260102_b"))
    result = repo.run("issues-roles")
    assert result.code == 0
    assert result.err.startswith("issues-roles: 1 warning(s)")
    json.loads(result.out)


def test_issues_roles_is_not_a_step_of_check(tmp_path):
    repo = tracker(tmp_path, {"20260101_a": item("20260101_a")})
    assert "issues-roles" not in repo.run("check").out
