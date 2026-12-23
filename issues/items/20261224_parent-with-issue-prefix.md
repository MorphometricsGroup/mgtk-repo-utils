---
id: 20261224_parent-with-issue-prefix
title: "Issues: resolve a parent written as `issue:<id>`, the form three trackers declare"
type: feature
status: open
priority: medium
created: 2026-12-24
closed:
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

## Acceptance criteria

- [ ] Decide whether the tool resolves `issue:<id>`, and record the decision here and in `docs/design.md`, section 18
- [ ] If taken: a parent in that form resolves and is listed among the children, a bare id still does, and tests hold both
- [ ] If taken: released

## References

- `docs/design.md`: section 18 (Children), Open questions
- Issue 20261218_work-record-role-declaration-and-projection, D1
- Release 0.5.0
