---
id: 20261224_consumer-version-choice
title: "Docs: show a consumer how to look at, try and choose a release, and name new settings in the changelog"
type: feature
status: closed
priority: medium
created: 2026-12-24
closed: 2026-12-24
labels: []
blocked_by: []
blocks: []
related: [20261223_decisions-role]
---

# Docs: show a consumer how to look at, try and choose a release, and name new settings in the changelog

## Summary

A consumer chooses its own release, and the newest is not always the one it wants. The README says how the pin is written, but not how to see whether a newer release exists, how to pin one that is not the newest, or how to try a candidate on the repository first. The changelog does not name the settings a release adds.

## Context

Filed from outside the tool's own work. It states a need; whether to take it on, and the wording, are the maintainers'.

Read on 2026-12-24 in the README at 2c1b288, merged the same day in pull request 23, and in `CHANGELOG.md`:

- "Using it from hooks" gives `prek update --freeze`, which moves the pin to the newest release. No command that only looks is given, nor one that selects another release.
- "Declaring the roles of a tracker" already shows how to run a candidate before moving the pin, for `issues-roles` only.
- The entry for 0.4.0 reads "print items by declared role as JSON". It names neither the table `[issues.roles]` nor the `requires` value it needs. The entry for 0.5.0 mentions the role `decisions` only under Documentation, as a design revision.

Tried on 2026-12-24 with prek, on a consumer pinned at 0.1.1:

| Command | Result |
|---|---|
| `prek update --dry-run --freeze` | names the newest release, writes nothing, exits 0 |
| `prek update --freeze --repo-include-tag '<url>=v0.4.0'` | pins 0.4.0, not the newest |
| `uvx --from "git+https://…@v0.5.0" mgtk-repo-utils check` | runs the candidate on the repository, pin untouched |

`pre-commit autoupdate` has no option that only looks.

## Problem

A consumer that wants to decide has to work out these commands alone, and to learn what a release would let it declare it has to read the design or run the release.

What a consumer needs (needs, not a design):

1. One place that shows how to look, how to try a candidate, how to pin the release chosen, and that staying on the pinned one is fine.
2. For each release, the names of the tables and keys it adds and the `requires` value they need, readable without running it.

Not asked: a command that detects newer releases. The design leaves that to `prek update`, and that is enough here.

The changelog is generated from commit subjects, so the second need touches how a commit that adds a setting is worded, or where else the names are kept.

## Decisions

### D1. List the settings each release adds in a table in the README, with the `requires` value each needs, and hold the table to the parsers with a test

- decided: 2026-12-24 (user)
- reason: A consumer reads the README without running anything, and one table also covers the releases already out. An entry of `CHANGELOG.md` shows a commit's subject only, at most 72 characters, which cannot hold the names and the `requires` value of what a release adds; the head of the file points to the table instead. A test finds a setting that has no row, since a rule about what a commit says has gone unkept before.
- rejected: naming the settings in the commit's subject (too short, and it does not reach the releases already out).
- design: `docs/design.md`, revision 9 (section 12)

### D2. Show in the README, beside the pin, how to look for a release, try one, pin the one chosen or stay

- decided: 2026-12-24 (user)
- reason: The README is what a consumer has at hand whether or not a template made it, and the pin is explained there. The steps come with 0.6.0, together with the table of D1, since both serve a consumer that is choosing a release. They name existing commands of the hook runner and of uv, so the tool gains no command, and detecting a newer release stays outside the design.

## Acceptance criteria

- [x] Decide whether to document the steps to look, try, choose or stay, and where
- [x] Decide where a release names the settings it adds, and record how in `docs/design.md` if the release procedure changes

## Progress

- 2026-12-24: where a release names the settings it adds was decided with the design of issue 20261224_parent-with-issue-prefix, which adds one; the table comes with its implementation (design rollout step 18). Documenting the steps to look, try, choose or stay is still open.
  - decision D1 (List the settings each release adds in a table in the README, with the `requires` value each needs, and hold the table to the parsers with a test): added
- 2026-12-24: the README has both, on the feature branch for 0.6.0: "Choosing a release" under the pin, and "Settings by release" under the configuration, with the rows for 0.2, 0.4, 0.5 and 0.6 taken from the keys the parsers of each release accept (0.3 added none). The commands were run as the README gives them, with prek 0.6.2, on a scratch repository pinned to an older release. `prek update` without `--repo` moves the other hooks of the file as well, so the commands name the repository. A test fails when a setting is missing from the table; the head of `CHANGELOG.md` points to it.
  - decision D2 (Show in the README, beside the pin, how to look for a release, try one, pin the one chosen or stay): added
- 2026-12-24: released in 0.6.0 (the release pull request #22); the item is closed. The changelog's entry for 0.6.0 says what changed, without the full name of the setting or its `requires` value, as D1 expects; the head of the file points to the table that has both.

## References

- `README.md`: Using it from hooks (the pin); Declaring the roles of a tracker
- `docs/design.md`: Non-goals (detecting a newer release)
- Pull request 23
