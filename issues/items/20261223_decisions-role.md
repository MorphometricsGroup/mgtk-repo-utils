---
id: 20261223_decisions-role
title: "Issues: read an item's decisions by role, now that four trackers share one layout for an entry"
type: task
status: closed
priority: medium
created: 2026-12-23
closed: 2026-12-24
labels: []
blocked_by: []
blocks: []
related: [20261218_work-record-role-declaration-and-projection]
---

# Issues: read an item's decisions by role, now that four trackers share one layout for an entry

## Summary

`issues-roles` reads three roles and leaves decisions out until two repositories converge on one layout for an entry (`docs/design.md`, Open questions). Four trackers now write their decisions in one layout. Decide whether the tool reads decisions, and how.

## Context

Filed from outside the tool's own work. It states a need; whether to take it on, the design and the names are the maintainers'.

Issue 20261218_work-record-role-declaration-and-projection deferred decisions in its D1 and left the event that brings them back to the design's Open questions. This item reports that event.

Read on 2026-12-23 against d9c6b37:

- `docs/design.md`, Open questions: decisions wait for "when two repositories converge on one layout for an entry".
- `docs/design.md`, Background of role declarations (revision 7): on 2026-12-20, entries headed by an item-local id occurred in one repository, on 24 lines.
- `docs/design.md`, section 18: naming decisions in `[issues.roles]` is an unknown role key until a later revision adds it.

Counted on 2026-12-23 by a script over the trackers of the 37 repositories that configure the tool on the maintainer's machine, 1222 items in all. It read the headings outside fenced code whose text is `D<n>. <sentence>`, and the `- <name>: <value>` lines under each:

- 137 entries, in 23 items of 4 repositories (this one among them), have one layout: a level-3 heading `D<n>. <sentence>`, then a list of named fields whose first value begins with the date of the decision.
- 134 of them stand under a level-2 heading that is exactly `Decisions` (92) or `決定` (42), and 3 under another heading.
- The names of the fields differ. Three repositories write `decided`, `reason` and `rejected`; the fourth writes 日付, 決めた人, 比べた案 and 理由.
- No item uses one id for two of these entries.
- 2 entries are marked as replaced, both by a `superseded_by` field whose value begins with the later id.
- Another 118 headings have the form `D<n>. <sentence>` and no date in their first two fields. The form of the heading alone does not make a decision.

Validated on 2026-12-23 against d9c6b37 (the head of `main`, release 0.4.0). The cited passages hold as described, and `issues-roles` with `decisions` under `[issues.roles]` stops with "not a role key of this release" and exit 2. A second script, written for this check and reading headings and fences through `mgtk_repo_utils.markdown`, counted the working trees of the same 37 repositories (1223 items): 139 dated entries in 23 items of 4 repositories, 94 under `Decisions`, 42 under `決定` and 3 elsewhere, all at level 3 with the date first; no id is used twice in an item; 3 entries are marked as replaced; 117 headings of the form have no date. The small differences from the count above fit entries written the same day. Facts the design will meet that the item does not state:

- The field names differ for the replacement too. The tracker with Japanese field names declares `置き換えられた` for it and has not used it yet, so the name `superseded_by` alone would miss its first replaced entry. The one existing reader knows no field name: it takes an entry as replaced when a field's value begins with a higher id. That rule finds the 3 replaced entries and no other.
- The separator is not always `: `. In the same tracker the four field names are followed by a full-width colon on 156 lines and by an ASCII colon on 12.
- A date does not have to define an entry once the section is declared. Of the 117 headings without a date, 8 stand under a `Decisions` heading, all in one item written before the layout; the design has to say whether such a heading is an entry with no date or not an entry.
- A field's value can run over several lines (21 continuation lines in the 139 entries). No field holds a nested list.
- The layout is new: the earliest date of an entry is 2026-12-18.
- Of the four trackers, one has an `[issues.roles]` table today, and it declares `steps` only. A reader gets decisions from the tool only where the tracker declares them.
- By section 18's own rule, adding a role key or a field keeps the output's schema number at 1.

## Problem

A reader that shows what was decided in an item, and why, has to find the entries by itself. One reader does so today with parsing code of its own, beside the plan it takes from `issues-roles`. The next reader will write that code again, and two copies can disagree on what an entry is. This is the reason the tool took on acceptance criteria.

What the reader needs, per item (needs, not a design):

1. The entries of the section that the repository declares for its decisions, each with its id, its sentence, its line and the date it was decided.
2. Which entries are replaced, and by which id, so that a decision no longer in force is not shown as one that is.
3. The fields of an entry as written, name and value, since the reader shows the reason on request. The names stay the tracker's own. D2 of the issue above left the text of a section out until a reader asks for it; for decision entries, a reader now does.

## Decisions

### D1. Take on the role `decisions`: read the entries of the section a repository declares, with the names of the date field and the replacement field declared too, and every field printed as written

- decided: 2026-12-23 (user)
- reason: The event that the design named for decisions has occurred, and a second reader would write the parsing again. What differs between the trackers, the names of the fields, is declared by each repository or printed as written, so the output does not fix it; the form of the heading and the fields as list items, on which the entries agree, it does fix. Within the role: an entry without a date is kept, with a null date, since the declared section already says that it is a decision; both an ASCII colon and a full-width colon separate a name from its value, since one tracker writes the second; a value keeps its line breaks and runs to the end of its list item, since cutting it now and extending it later would change the schema number.
- rejected: waiting for a second reader (it would write the parsing again, and two readers can disagree on which decisions are in force); recognising an entry by its date and a replacement by a value that begins with a higher id, as the existing reader does (a decision without a date disappears, and an earlier decision whose corrected field begins with a later id is taken as replaced while it is in force); field names fixed by the tool (one tracker writes its own); lines of a value joined by a space (the space would stand inside Japanese sentences).
- design: `docs/design.md`, revision 8 (Background of decisions, alternatives T to V, section 18)

## Acceptance criteria

- [x] Check the count above against the trackers, decide whether the tool reads decisions, and record the decision in `docs/design.md`, where Open questions holds the deferral
- [x] If taken: the role key, what counts as an entry, the printed fields and their effect on the schema number are written in `docs/design.md`, section 18
- [x] If taken: released

## Progress

- 2026-12-23: validated against d9c6b37 (Context); the count holds, and the event that the design's Open questions name for decisions has occurred. Whether the tool takes the role was still open.
- 2026-12-23: `docs/design.md` revision 8 written: the background with its measurements, alternatives T to V, the role in section 18, and the parts left out under Open questions. The rules were tried on the four trackers with a script: 144 entries read, 8 of them without a date, the 3 replaced ones resolved, and the same list items under every entry as markdown-it-py finds. An independent review was applied: it left the decision as it is, and made exact where a value and a list item end, which field gives the replacement, and what the output does not detect.
  - decision D1 (Take on the role `decisions`: read the entries of the section a repository declares, with the names of the date field and the replacement field declared too, and every field printed as written): added
- 2026-12-24: the role `decisions` implemented on a feature branch, for 0.5.0 (design rollout step 16): `fields` in the declaration, a reader of top-level list items and the lines they span in core's `markdown.py`, the entries in the output of `issues-roles`, and the tests the design lists. Checked on the 37 trackers: without `decisions` declared the output of every one is byte-identical to that of 0.4.0; with it declared for the four that write entries, 146 entries are read (this item's D1 among them), 8 without a date, and the 3 replaced ones resolve. The conformance report over their 1223 items, extended to the lines of every top-level list item, finds no mismatch with markdown-it-py. An independent code review found no departure from the design. Not released yet.
- 2026-12-24: released in 0.5.0 (the release pull request #18); the item is closed. The published version, run on this tracker with the role declared in a temporary configuration, prints its three entries. This repository declares the role in its own configuration when its pin reaches 0.5.0 (design rollout step 17).

## References

- `docs/design.md`: Background of role declarations (revision 7), 18 (item roles and `issues-roles`), Open questions
- Issue 20261218_work-record-role-declaration-and-projection, D1 and D2
- Release 0.4.0
