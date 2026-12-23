# Issues

The work items of mgtk-repo-utils: defects, requests and tasks the
maintainers have taken on. This is a file-based tracker read and checked by
the tools of this repository; GitHub Issues stays open as the way to report
something from outside, and an accepted report becomes an item here.

## Layout

- `items/<id>.md` — one item per file. A file never moves, whatever its
  status.
- `README.md` (this file) — the conventions and the generated view.
- `_template.md` — the template for a new item.

Anything else directly under `issues/` fails `check`.

## Conventions

- The file name is `YYYYMMDD_slug.md`; the `id` in the frontmatter equals the
  stem.
- `status` is one of `open | in_progress | blocked | deferred | closed |
  wont_fix`; `priority` is `high | medium | low`; `type` is
  `bug | feature | task | question`.
- Closing an item sets `status: closed` and `closed:` (a date); the file
  stays where it is.
- Items point at each other by id (`blocked_by`, `blocks`, `related` in the
  frontmatter; `issue <id>` in the text), never by path.
- An item that takes a decision — a choice between alternatives that were
  compared, a departure from the design, an override of a recommendation —
  records it under `## Decisions`, after the problem: one
  `### D<n>. <the decision in one sentence>` heading per decision, with
  `decided` (date and who) and `reason`, and `rejected`, `design`, `revised`,
  `supersedes` or `superseded_by` where they apply. An id is never reused,
  and a replaced decision stays, marked. The dated line under `## Progress`
  that adds or changes a decision names it on a line of its own.
- `mgtk-repo-utils.toml` declares `## Acceptance criteria`, `## Decisions` and
  the fields `decided` and `superseded_by` as what `issues-roles` reads. Change
  a name in both places: one that no longer matches is left out without an
  error.
- Items are written in English and describe the tool, its design and its
  releases. They do not name the repositories that run the tool, the people
  who asked, or anything else that is not the tool's own concern; a
  consumer's own tracker records its side and may point here, never the
  other way round.
- To find items, search the frontmatter and the text (for example
  `rg -l '^status: open' issues/items`).

## View (generated)

The view below is generated from the frontmatter by `issues-view`
(configured in `mgtk-repo-utils.toml`). **Do not edit it by hand, and do not
keep another list or status table of the items anywhere.** The pre-commit
hook regenerates it when a status changes (`prek install` once per clone;
`pre-commit install` also works); CI verifies that it matches.

<!-- BEGIN GENERATED: issues-active -->
active 2 (in_progress 0, blocked 0, open 2) / deferred 0 / done 5 (closed 5, wont_fix 0)

### open

| issue | title | priority | created |
|---|---|---|---|
| [`20261224_consumer-version-choice`](items/20261224_consumer-version-choice.md) | Docs: show a consumer how to look at, try and choose a release, and name new settings in the changelog | medium | 2026-12-24 |
| [`20261224_parent-with-issue-prefix`](items/20261224_parent-with-issue-prefix.md) | Issues: resolve a parent written as `issue:<id>`, the form three trackers declare | medium | 2026-12-24 |
<!-- END GENERATED: issues-active -->
