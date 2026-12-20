# SPDX-License-Identifier: Apache-2.0
import pytest

from mgtk_repo_utils.markdown import frontmatter_end, heading_level, outside_fences, scan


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
