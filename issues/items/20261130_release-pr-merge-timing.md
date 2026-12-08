---
id: 20261130_release-pr-merge-timing
title: "Releases: state when the release pull request is merged"
type: task
status: closed
priority: medium
created: 2026-11-30
closed: 2026-12-08
labels: []
blocked_by: []
blocks: []
related: []
---

# Releases: state when the release pull request is merged

## Summary

The design says how a release is cut (merging the release-please pull request creates the tag and the GitHub release) but not when that pull request is merged. The practice so far is to merge it only when a change should reach consumers, and to leave open a release pull request that holds only `docs:` or `chore:` commits. Decide whether to write that down.

## Context

Filed from outside the tool's own work. The practice is visible in the tool's own history (read 2026-11-29): release pull request #9 was opened on 2026-10-11, right after v0.2.0; it stayed open and was merged on 2026-10-19 as v0.3.0, once a feature had arrived. There is no v0.2.1 tag. Release pull request #13 (0.3.1) has been open since 2026-10-19.

Validated on 2026-12-08 against cd20e801a791f3de52d46d08184e36fd973ecb1a: neither section 12 of `docs/design.md` nor the release paragraph of `README.md` says when the release pull request is merged. #9 was opened on 2026-10-11 when #8 was merged, and was merged on 2026-10-19 after #10 brought a `feat:`; there is no v0.2.1 tag. #13 is still open and lists only 72de234 (`docs(design):`) under Documentation; the `chore:` commit dc89707 is not listed. With `release-type: python` and no `changelog-sections`, one `docs:` commit is enough for release-please to open a release pull request.

## Problem

Design 12 ("Releases", revision 5.3) covers the branch flow, the ruleset on `main`, Conventional Commits, plain-sentence pull request titles and what release-please updates, but says nothing about when to merge the release pull request. Without it, every merge of a documentation change invites a release, and every release prompts each pin to be reconsidered with no change in behaviour to gain.

## Acceptance criteria

- [x] Decide whether design 12 states when the release pull request is merged (for example: only when it carries a `feat:`, a `fix:` or a breaking change, and otherwise it stays open), and write it if so

## Progress

- 2026-12-08: written down — section 12 of `docs/design.md` (revision 6.3) and the release paragraph of `README.md` say that the release pull request is merged only when it carries a `feat:` or a `fix:`, and otherwise stays open.

## References

- `docs/design.md` 12 (Releases, revision 5.3)
- `release-please-config.json`
- tags v0.2.0 and v0.3.0
