# SPDX-License-Identifier: Apache-2.0
import importlib.util
import sys
from pathlib import Path

import pytest

from support import Repo

SCRIPT = Path(__file__).resolve().parent / "conformance" / "frontmatter_vs_pyyaml.py"


@pytest.fixture(scope="module")
def conformance():
    pytest.importorskip("yaml")
    spec = importlib.util.spec_from_file_location("frontmatter_vs_pyyaml", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AGREEING = """\
---
id: 20260101_a
title: "Quoted | title"
status: open
priority: high
type: bug
created: 2026-01-01
closed:
closed_by:
blocked_by:
  - 20260102_b
  - "free text"
---
body
"""

FORMS = """\
---
id: 20260102_b
title: >-
  folded
  text
status: closed
created: 2026-01-02
closed: 2026-01-03
closed_by: 'someone'
blocked_by: [a, "b c"]
priority: 3
type: true
---
"""


def run(conformance, capsys, *dirs: Path) -> str:
    assert conformance.main([str(d) for d in dirs]) == 0
    return capsys.readouterr().out


def test_agreeing_files_report_no_mismatch(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/items/20260101_a.md", AGREEING)
    repo.write("issues/items/20260102_b.md", FORMS)
    repo.write("issues/README.md", "# not an issue\n")
    out = run(conformance, capsys, repo.root / "issues")
    assert out.splitlines()[:2] == ["files: 2", "mismatches: 0"]


def test_hash_truncation_is_a_rejection_not_a_mismatch(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/items/20260101_a.md", AGREEING.replace('"Quoted | title"', "X #7 more"))
    out = run(conformance, capsys, repo.root / "issues")
    assert "mismatches: 0" in out
    assert "rejections by rule: 1" in out
    assert "  plain-hash: 1" in out
    assert "20260101_a.md:3" in out


def test_colon_in_a_plain_scalar_is_a_pyyaml_error_and_a_rejection(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/items/20260101_a.md", AGREEING.replace('"Quoted | title"', "a: b"))
    out = run(conformance, capsys, repo.root / "issues")
    assert "pyyaml errors: 1" in out
    assert "  plain-colon: 1" in out


def test_a_real_disagreement_is_listed_per_key(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    # YAML 1.1 reads 0x10 as an integer; the reader keeps the text as written.
    repo.write("issues/items/20260101_a.md", AGREEING.replace("priority: high", "priority: 0x10"))
    out = run(conformance, capsys, repo.root / "issues")
    assert "mismatches: 1" in out
    assert "20260101_a.md:priority: reader '0x10' vs pyyaml '16'" in out


def test_flat_directories_are_read_too(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/20260101_a.md", AGREEING)
    assert "files: 1" in run(conformance, capsys, repo.root / "issues")


def test_leading_zeros_kept_by_the_reader_equal_the_pyyaml_integer(conformance, capsys, tmp_path):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/items/20260101_a.md", AGREEING.replace("id: 20260101_a", "id: 007"))
    out = run(conformance, capsys, repo.root / "issues")
    assert "mismatches: 0" in out


def test_an_integer_that_differs_from_the_reader_text_is_still_a_mismatch(conformance):
    assert conformance.same("001", 1, "1")
    assert not conformance.same("002", 1, "1")
    assert not conformance.same("1.0", 1, "1")
    assert not conformance.same("1", True, "true")  # a boolean is not an integer here
    assert not conformance.same("0x10", 16, "16")


def test_several_directories_are_read_together(conformance, capsys, tmp_path):
    first = Repo(tmp_path / "first", init=False)
    second = Repo(tmp_path / "second", init=False)
    first.write("issues/items/20260101_a.md", AGREEING)
    second.write("issues/20260102_b.md", FORMS)
    out = run(conformance, capsys, first.root / "issues", second.root / "issues")
    assert out.splitlines()[:2] == ["files: 2", "mismatches: 0"]


# --- the body reader against a CommonMark reference (design section 18) ----------------------

MARKDOWN_SCRIPT = Path(__file__).resolve().parent / "conformance" / "markdown_vs_reference.py"


@pytest.fixture(scope="module")
def body_conformance():
    pytest.importorskip("markdown_it")
    pytest.importorskip("mdit_py_plugins")
    spec = importlib.util.spec_from_file_location("markdown_vs_reference", MARKDOWN_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # the script's dataclasses resolve their annotations here
    spec.loader.exec_module(module)
    return module


def compared(body_conformance, text: str):
    return body_conformance.compare(text.split("\n"))


def test_an_agreeing_body_has_no_difference(body_conformance):
    text = (
        "# T\n\n## Steps ##\n\n- [ ] a\n  continued\n  - [x] b\n    - plain\n      - [X] c\n"
        "\n```\n## fenced\n- [ ] fenced\n```\n\n<!-- - [ ] example -->\n- [ ] d\n"
    )
    result = compared(body_conformance, text)
    assert result.mismatches == [] and result.permitted == {}


def test_setext_headings_are_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "Title\n=====\n\nSub\n---\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.SETEXT}
    assert len(result.permitted) == 2


def test_the_other_state_is_a_permitted_difference_and_its_children_keep_the_task_above(
    body_conformance,
):
    result = compared(body_conformance, "- [ ] a\n  - [~] b\n    - [x] c\n")
    assert result.mismatches == []
    assert list(result.permitted.values()) == [body_conformance.OTHER]


def test_a_fence_indented_four_spaces_is_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "    ```\n## inside\n- [ ] inside\n    ```\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.FENCE}
    assert sorted(e.kind for e in result.permitted) == ["heading", "item", "task"]


def test_an_html_block_other_than_a_comment_is_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "<div>\n## inside\n</div>\n\n- [ ] after\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.HTML}
    assert len(result.permitted) == 1


def test_task_items_and_headings_in_a_block_quote_are_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "> ## quoted\n> - [ ] a\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.QUOTE}
    assert len(result.permitted) == 2


def test_the_lines_of_top_level_list_items_are_compared(body_conformance):
    text = (
        "## Decisions\n\n### D1. x\n\n- decided: a\n  b\nlazy\n\n  - nested\n"
        "\n  ```\n  - c\n  ```\n\n- reason：d\n1. e\n\n### D2. y\n\n* f\n"
    )
    result = compared(body_conformance, text)
    assert result.mismatches == [] and result.permitted == {}
    mine, _ = body_conformance.reader_entries(text.split("\n"))
    items = sorted((e.line, *e.detail) for e in mine if e.kind == "item")
    assert items == [(4, 12), (14, 14), (15, 15), (19, 19)]


def test_a_heading_indented_inside_a_list_item_is_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "- a\n  ### x\n  - b\n- c\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.INDENTED_HEADING}


def test_a_comment_line_indented_less_than_its_item_is_a_permitted_difference(body_conformance):
    result = compared(body_conformance, "- a\n  <!-- one\ntwo -->\n- c\n")
    assert result.mismatches == []
    assert set(result.permitted.values()) == {body_conformance.LESS_INDENTED}


def test_fenced_code_that_reaches_the_content_of_its_item_permits_nothing(body_conformance):
    lines = "- a\n   ```\n  x\n   ```\n".split("\n")  # `x` is less indented than the fence only
    assert body_conformance.item_differences(lines, set()) == []


def test_a_difference_no_rule_permits_is_a_mismatch(body_conformance):
    # A heading inside a list item is read by the reference only, and no rule permits that.
    result = compared(body_conformance, "- ## heading in a list item\n")
    assert [e.kind for e in result.mismatches] == ["heading"]
    assert result.sides[result.mismatches[0]] == "reference only"


def test_the_report_lists_files_mismatches_and_permitted_differences_by_rule(
    body_conformance, capsys, tmp_path
):
    repo = Repo(tmp_path / "t", init=False)
    repo.write("issues/items/20260101_a.md", "---\nid: 20260101_a\n---\nTitle\n=====\n- [~] x\n")
    repo.write("issues/items/20260102_b.md", "---\nid: 20260102_b\n---\n- ## odd\n")
    assert body_conformance.main([str(repo.root / "issues")]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["files: 2", "mismatches: 1"]
    assert out[2].endswith("20260102_b.md:4: heading level 2 (reference only)")
    assert "permitted differences by rule: 2" in out
    assert "  setext heading: 1" in out
    assert "  task in the `other` state: 1" in out
