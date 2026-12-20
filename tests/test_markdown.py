# SPDX-License-Identifier: Apache-2.0
import pytest

from mgtk_repo_utils.markdown import (
    HeadingRule,
    frontmatter_end,
    heading_level,
    heading_text,
    outside_fences,
    read_lists,
    scan,
    sections,
)


def kept(text):
    return [line for _, line in outside_fences(text.split("\n"))]


def test_a_backtick_fence_hides_its_lines_and_the_fence_lines():
    assert kept("a\n```\nb\n```\nc") == ["a", "c"]


def test_a_tilde_fence_hides_its_lines():
    assert kept("a\n~~~\nb\n~~~\nc") == ["a", "c"]


def test_a_fence_may_be_indented_by_any_whitespace():
    assert kept("a\n    ```\nb\n  ```\nc") == ["a", "c"]


def test_an_info_string_may_follow_an_opening_fence():
    assert kept("```python\nb\n```\nc") == ["c"]


def test_a_backtick_fence_whose_rest_of_line_holds_a_backtick_does_not_open():
    assert kept("``` `x`\nb") == ["``` `x`", "b"]


def test_a_tilde_fence_may_hold_a_backtick_in_its_rest_of_line():
    assert kept("~~~ `x`\nb\n~~~\nc") == ["c"]


def test_a_fence_does_not_close_at_the_other_character():
    assert kept("```\nb\n~~~\nc\n```\nd") == ["d"]


def test_a_fence_does_not_close_at_a_shorter_run():
    assert kept("````\nb\n```\nc\n````\nd") == ["d"]


def test_a_fence_closes_at_a_longer_run():
    assert kept("```\nb\n`````\nc") == ["c"]


def test_a_closing_fence_may_be_followed_by_whitespace():
    assert kept("```\nb\n```  \t\nc") == ["c"]


def test_a_line_that_repeats_the_marker_with_text_does_not_close():
    assert kept("```\nb\n``` text\nc\n```\nd") == ["d"]


def test_a_fence_left_open_runs_to_the_end():
    assert kept("a\n```\nb\nc") == ["a"]


def test_scan_marks_fence_lines_and_their_content_as_fenced():
    flags = [(line.index, line.fenced) for line in scan(["a", "```", "b", "```", "c"])]
    assert flags == [(0, False), (1, True), (2, True), (3, True), (4, False)]


def test_outside_fences_keeps_the_original_indexes():
    assert outside_fences(["```", "x", "```", "y"]) == [(3, "y")]


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5, 6])
def test_one_to_six_hashes_make_a_heading_of_that_level(level):
    assert heading_level("#" * level + " Title") == level


def test_seven_hashes_are_not_a_heading():
    assert heading_level("####### Title") is None


@pytest.mark.parametrize("line", ["#", "# ", "#\tTitle", "###"])
def test_a_heading_may_end_after_the_hashes_or_continue_after_a_tab(line):
    assert heading_level(line) == len(line.split("\t")[0].rstrip())


@pytest.mark.parametrize("line", ["#Title", "#hashtag", "#\u00a0Title"])
def test_hashes_without_a_following_space_are_not_a_heading(line):
    assert heading_level(line) is None


def test_up_to_three_leading_spaces_are_allowed():
    assert heading_level("   ## Title") == 2


def test_four_leading_spaces_are_not_a_heading():
    assert heading_level("    ## Title") is None


def test_a_tab_before_the_hashes_is_not_a_heading():
    assert heading_level("\t# Title") is None


def test_setext_headings_are_not_recognised():
    assert heading_level("Title") is None
    assert heading_level("=====") is None
    assert heading_level("-----") is None


def test_frontmatter_end_is_the_index_after_the_closing_rule():
    assert frontmatter_end(["---", "a: 1", "---", "body"]) == 3


def test_frontmatter_end_is_zero_without_a_block():
    assert frontmatter_end(["body", "---", "x", "---"]) == 0
    assert frontmatter_end(["---", "a: 1"]) == 0
    assert frontmatter_end([]) == 0


# --- heading text -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("line", "text"),
    [
        ("## Steps", "Steps"),
        ("##   Steps   ", "Steps"),
        ("## Steps ##", "Steps"),
        ("## Steps #", "Steps"),
        ("## Steps ##  ", "Steps"),
        ("## C#", "C#"),
        ("## C# ##", "C#"),
        ("## Steps\\##", "Steps\\##"),
        ("## #", ""),
        ("##", ""),
        ("#\tTitle\t", "Title"),
        ("   ### Indented", "Indented"),
        ("## Steps (2026-10-01)", "Steps (2026-10-01)"),
        ("## **Bold** `code`", "**Bold** `code`"),
    ],
)
def test_heading_text_drops_the_opening_and_the_closing_sequence(line, text):
    assert heading_text(line) == text


# --- HTML comments ----------------------------------------------------------------------------


def commented(text):
    return [line.commented for line in scan(text.split("\n"), comments=True)]


def test_comments_are_not_skipped_unless_asked():
    assert not any(line.commented for line in scan(["<!--", "x", "-->"]))
    assert kept("<!--\nx\n-->") == ["<!--", "x", "-->"]


def test_a_comment_runs_to_the_line_that_holds_the_closer():
    assert commented("a\n<!--\nb\n-->\nc") == [False, True, True, True, False]


def test_a_comment_may_open_and_close_on_one_line():
    assert commented("<!-- x -->\nb") == [True, False]


def test_a_comment_may_be_indented_and_its_closer_may_share_a_line_with_text():
    assert commented("  <!-- x\ny --> tail\nb") == [True, True, False]


def test_a_comment_left_open_runs_to_the_end():
    assert commented("<!--\nx\ny") == [True, True, True]


def test_a_comment_opener_inside_a_fence_or_after_text_opens_nothing():
    assert commented("```\n<!--\n```\nb") == [False, False, False, False]
    assert commented("text <!--\nb") == [False, False]


def test_a_fence_inside_a_comment_opens_nothing():
    assert [line.fenced for line in scan(["<!--", "```", "-->", "x"], comments=True)] == [
        False,
        False,
        False,
        False,
    ]


# --- sections ---------------------------------------------------------------------------------


def sects(text, rules=None):
    scanned = scan(text.split("\n"), comments=True)
    return [
        (s.role, s.index, s.level, s.heading, s.end) for s in sections(scanned, rules or {})
    ]


STEPS = {"steps": HeadingRule(2, ("Steps",)), "acceptance_criteria": HeadingRule(2, ("AC",))}


def test_a_section_runs_to_the_next_heading_of_the_same_or_a_lower_level_number():
    text = "## A\nx\n### B\ny\n## C\nz"
    assert sects(text) == [
        (None, 0, 2, "A", 4),
        (None, 2, 3, "B", 4),
        (None, 4, 2, "C", 6),
    ]


def test_a_section_holds_sub_headings_that_realize_no_role():
    (first, *_) = sects("## Steps\n### Sub\nx\n## Other", STEPS)
    assert first == ("steps", 0, 2, "Steps", 3)


def test_a_section_ends_at_a_heading_that_realizes_another_role():
    rules = {"steps": HeadingRule(2, ("Steps",)), "acceptance_criteria": HeadingRule(3, ("AC",))}
    found = sects("## Steps\nx\n### AC\ny\n## Z", rules)
    assert found[0] == ("steps", 0, 2, "Steps", 2)
    assert found[1] == ("acceptance_criteria", 2, 3, "AC", 4)


def test_a_role_may_be_realized_by_several_sections():
    found = sects("## Steps\nx\n## Steps\ny", STEPS)
    assert [(s[0], s[1]) for s in found] == [("steps", 0), ("steps", 2)]


def test_prefix_and_exact_matching():
    rules = {"steps": HeadingRule(2, ("手順", "Steps"), prefix=True)}
    found = sects("## 手順（2026-10-01）\n## Steps\n## My Steps\n## Stepsx", rules)
    assert [s[0] for s in found] == ["steps", "steps", None, "steps"]
    exact = sects("## Steps\n## Stepsx", {"steps": HeadingRule(2, ("Steps",))})
    assert [s[0] for s in exact] == ["steps", None]


def test_a_heading_of_another_level_does_not_realize_the_role():
    assert sects("### Steps", STEPS)[0][0] is None


def test_headings_in_fences_and_comments_and_setext_headings_are_not_sections():
    assert sects("```\n## A\n```\n<!--\n## B\n-->\nTitle\n=====\n") == []


def test_a_heading_with_a_closing_sequence_matches_without_it():
    assert sects("## Steps ##", STEPS)[0][0] == "steps"
    assert sects("## C#", {"c": HeadingRule(2, ("C#",))})[0][0] == "c"


# --- task items -------------------------------------------------------------------------------


def tasks(text):
    def plain(items):
        return [(t.index, t.state, t.mark, t.text, plain(t.tasks)) for t in items]

    return plain(read_lists(scan(text.split("\n"), comments=True)).tasks)


@pytest.mark.parametrize(
    ("mark", "state"),
    [(" ", "open"), ("x", "done"), ("X", "done"), ("~", "other"), ("-", "other"), ("/", "other")],
)
def test_a_task_mark_gives_the_state(mark, state):
    assert tasks(f"- [{mark}] a") == [(0, state, mark, "a", [])]


@pytest.mark.parametrize("line", ["- [1] a", "- [ab] a", "- [] a", "- [y] a", "- [é] a", "- [ ]a"])
def test_a_bracket_that_is_not_a_mark_is_not_a_task(line):
    assert tasks(line) == []


def test_a_mark_needs_a_space_or_tab_after_it_and_a_list_marker_before_it():
    assert tasks("- [x]\tdone") == [(0, "done", "x", "done", [])]
    assert tasks("[x] a") == []
    assert tasks("- [x]") == []


@pytest.mark.parametrize("marker", ["-", "*", "+", "1.", "1)", "12."])
def test_every_list_marker_makes_a_task(marker):
    assert tasks(f"{marker} [ ] a") == [(0, "open", " ", "a", [])]


def test_a_number_run_longer_than_nine_digits_is_not_a_marker():
    assert tasks("1234567890. [ ] a") == []


def test_tasks_nest_by_content_column():
    text = "- [ ] a\n  - [ ] b\n    - [ ] c\n  - [ ] d\n- [ ] e"
    assert tasks(text) == [
        (0, "open", " ", "a", [(1, "open", " ", "b", [(2, "open", " ", "c", [])]), (3, "open", " ", "d", [])]),
        (4, "open", " ", "e", []),
    ]


def test_an_item_indented_less_than_the_content_column_is_a_sibling():
    assert [t[0] for t in tasks("- [ ] a\n - [ ] b")] == [0, 1]
    assert [t[0] for t in tasks("1. [ ] a\n  - [ ] b")] == [0, 1]
    assert [t[0] for t in tasks("1. [ ] a\n   - [ ] b")] == [0]


def test_a_wide_gap_after_the_marker_moves_the_content_column():
    assert [t[0] for t in tasks("-   [ ] a\n  - [ ] b")] == [0, 1]
    assert [t[0] for t in tasks("-   [ ] a\n    - [ ] b")] == [0]


def test_five_spaces_after_the_marker_make_indented_code_and_no_task():
    assert tasks("-     [ ] a") == []


def test_tabs_advance_to_the_next_multiple_of_four():
    assert tasks("- [ ] a\n\t- [ ] b") == [
        (0, "open", " ", "a", [(1, "open", " ", "b", [])])
    ]
    assert tasks("-\t[ ] a\n    - [ ] b") == [
        (0, "open", " ", "a", [(1, "open", " ", "b", [])])
    ]
    assert [t[0] for t in tasks("- [ ] a\n  \t- [ ] b")] == [0]


def test_a_task_under_a_plain_item_belongs_to_the_nearest_task_ancestor():
    text = "- [ ] a\n  - plain\n    - [x] b\n- plain\n  - [ ] c"
    assert tasks(text) == [
        (0, "open", " ", "a", [(2, "done", "x", "b", [])]),
        (4, "open", " ", "c", []),
    ]


def test_the_text_joins_continuation_and_lazy_lines_with_single_spaces():
    text = "- [ ] first\n  second  \nlazy\n\n  new paragraph\n- [ ] next"
    assert tasks(text) == [
        (0, "open", " ", "first second lazy", []),
        (5, "open", " ", "next", []),
    ]


def test_the_text_stops_at_a_list_item_a_heading_and_a_blank_line():
    assert tasks("- [ ] a\n  - plain\n  more")[0][3] == "a"
    assert tasks("- [ ] a\n# H\nb")[0][3] == "a"
    assert tasks("- [ ] a\n\nb")[0][3] == "a"


def test_a_second_paragraph_and_a_plain_item_under_a_task_are_not_its_text():
    text = "- [ ] a\n\n  second\n  - plain item\n"
    assert tasks(text) == [(0, "open", " ", "a", [])]


def test_a_block_quote_or_a_thematic_break_ends_the_text():
    assert tasks("- [ ] a\n> quote")[0][3] == "a"
    assert tasks("- [ ] a\n***")[0][3] == "a"


def test_task_items_in_a_block_quote_are_not_read():
    assert tasks("> - [ ] a") == []


def test_an_ordered_item_that_does_not_start_at_one_does_not_interrupt_a_paragraph():
    assert tasks("- [ ] a\n2. [ ] b") == [(0, "open", " ", "a 2. [ ] b", [])]
    assert [t[0] for t in tasks("1. [ ] a\n2. [ ] b")] == [0, 1]
    assert [t[0] for t in tasks("text\n1. [ ] a")] == [1]


def test_a_heading_ends_every_list():
    assert [t[0] for t in tasks("- [ ] a\n## H\n  - [ ] b")] == [0, 2]


def test_an_indented_line_without_a_list_is_not_a_task():
    assert tasks("    - [ ] a") == []


def test_task_items_in_fences_and_comments_are_not_read():
    assert tasks("```\n- [ ] a\n```\n<!--\n- [ ] b\n-->\n- [ ] c") == [
        (6, "open", " ", "c", [])
    ]


def test_every_list_item_text_is_collected_after_its_marker():
    lists = read_lists(scan(["- plain", "  1. [x] done", "-", "* * *"]))
    assert lists.texts == ["plain", "[x] done", ""]
