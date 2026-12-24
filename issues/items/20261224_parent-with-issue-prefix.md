---
id: 20261224_parent-with-issue-prefix
title: "Issues: resolve a parent written as `issue:<id>`, the form three trackers declare"
type: feature
status: closed
priority: medium
created: 2026-12-24
closed: 2026-12-24
labels: []
blocked_by: []
blocks: []
related: [20261218_work-record-role-declaration-and-projection]
---

# Issues: resolve a parent written as `issue:<id>`, the form three trackers declare

## Summary

`issues-roles` reads a `parent` as one bare item id. Three trackers declare another form for the same relation, `issue:<id>`, which the tool reports as resolving to no item. Decide whether the tool resolves that form too, and how.

## Context

Filed from outside the tool's own work. It states a need; whether to take it on, the design and the names are the maintainers'.

Read on 2026-12-24 against 4cf402f (release 0.5.0):

- `docs/design.md`, section 18, Children: "A `parent` value is one bare item id of the same tracker". A value that resolves to no item is reported with a reason, never dropped.
- The conventions of three trackers, two of them written before 0.4.0 fixed that shape, declare `parent: issue:<id>` for a parent in the same tracker, and `<host>/<owner>/<repo> issue:<id>` for one elsewhere. The prefix is the one their `related` lists use, where values of several kinds stand together (an issue, a document's path). One of the three is a template's, so each repository rendered from it gets the same convention, with a check that refuses a bare id.
- No item writes a `parent` in either form yet: a search of the trackers cloned on one machine found none. A change of what is read therefore touches no existing item.

Tried on 2026-12-24 with 0.5.0, on a scratch tracker that declares `parent = { key = "parent" }` and holds one parent and three children:

| `parent` as written | `issues-roles` | in the parent's `children` |
|---|---|---|
| `20261224_the-parent` | resolved | yes |
| `issue:20261224_the-parent` | `no-item` | no |
| `github.com/o/r issue:20261224_the-parent` | `no-item` | no |

`issues-view` exits 0 on this tracker and does not mention the two unresolved values.

## Problem

A tracker that follows one of these conventions gets no children from the tool: every parent is reported as `no-item`, the reason a typo also gets, and only a reader who looks at `issues-roles` sees it. The tracker can then give up its declared form, or keep it and go without the lists of children.

What the trackers need (needs, not a design):

1. A parent written `issue:<id>` resolves to the item with that id in the same tracker, and the child is listed under it.
2. A bare id resolves as it does today.

Points for the design to settle: whether the prefix is read everywhere or declared by a repository, given that the tool names no tracker's vocabulary; and whether `value` stays as written, since a reader may compare it with an id.

Not asked: a parent in another repository. Its trigger in Open questions, the first value that names an item elsewhere, has not occurred.

## Decisions

### D1. Let a repository declare the prefix it writes before the id of a `parent`, and read a bare id under that declaration too

- decided: 2026-12-24 (user)
- reason: The design leaves a reference syntax to the repository that holds it, as it leaves the names of headings and fields, so the prefix is a value in `[issues.roles]` and not a word the tool knows. A release that does not know the key stops on it, where one that did not know a built-in prefix would report every parent as missing and pass `issues-view --check`. A bare id resolves as well, as the request asks: the tool reads the relation, and which form a tracker's items must take is for its own check.
- rejected: declining, so that the trackers write bare ids (three conventions and a check that a template ships would change to fit one reader); `issue:` read in every tracker (the tool would fix a word of some trackers' syntax, and an older release would fail without an error); the id found at the end of the value (a parent in another repository would resolve to an item of this one); a pattern or a template for the value (it cannot be checked for what it will match, and nothing written after an id was found).
- design: `docs/design.md`, revision 9 (Background of the parent's prefix, alternatives W to Y, section 18)

### D2. Print the id read from a `parent` value in a field of its own, `id`, beside the value as written

- decided: 2026-12-24 (user)
- reason: `value` stays as written, so with a prefix it no longer equals an item's id, and each reader would have to remove the prefix itself. The `id` is there whether or not the parent resolves, as in `superseded_by` of a decision, and null when what was read does not have the form of an id. Adding a field keeps the schema number.
- rejected: `value` without the prefix (a published field would change its meaning, and a report of a value that does not resolve would not show what the item says); `id` only when the parent resolves (another rule than that of `superseded_by` in the same output).
- design: `docs/design.md`, revision 9 (section 18)

## Acceptance criteria

- [x] Decide whether the tool resolves `issue:<id>`, and record the decision here and in `docs/design.md`, section 18
- [x] If taken: a parent in that form resolves and is listed among the children, a bare id still does, and tests hold both
- [x] If taken: released

## Progress

- 2026-12-24: validated against 0773afd, where the tool's code is that of 0.5.0. The premises hold: a value written `issue:<id>` is reported as `no-item` and a bare id resolves; three trackers declare the prefixed form, and the check one of them ships refuses a bare id; no item of the three writes a `parent` yet. An id the default `id_pattern` accepts holds no colon, so the two forms cannot be confused there. Whether the tool takes the form was still open.
- 2026-12-24: `docs/design.md` revision 9 written: the background, alternatives W to Y, `prefix` in the declaration of `parent` and `id` in the output (section 18). The rules were tried in a throwaway copy of the tool on a tracker with 10 values of `parent`, with the prefix declared and without it, and gave what the design says. An independent review was applied. The implementation, for 0.6.0, is design rollout step 18.
  - decision D1 (Let a repository declare the prefix it writes before the id of a `parent`, and read a bare id under that declaration too): added
  - decision D2 (Print the id read from a `parent` value in a field of its own, `id`, beside the value as written): added
- 2026-12-24: implemented on a feature branch, for 0.6.0 (design rollout step 18): `prefix` in the declaration of `parent`, `id` in the output, and the tests the design lists. Checked on 38 trackers: without `parent` declared, the output of every one is the same as that of 0.5.0; with a prefixed `parent` declared, their 1218 items are read without an error, and none writes a parent yet. An independent review found nothing that had to change in the code.
- 2026-12-24: released in 0.6.0 (the release pull request #22); the item is closed. The published version, run on a scratch tracker that declares `prefix = "issue:"`, resolves `issue:<id>` and a bare id and lists both children; an id that names no item, and an item of another repository, are reported as `no-item`. Release 0.5.0 stops on the same configuration.

## References

- `docs/design.md`: section 18 (Children), Open questions
- Issue 20261218_work-record-role-declaration-and-projection, D1
- Release 0.5.0
