---
id: 20261218_work-record-role-declaration-and-projection
title: "Issues: let a repository declare which heading realizes each role of an item, and read items by role"
type: task
status: closed
priority: medium
created: 2026-12-18
closed: 2026-12-20
labels: []
blocked_by: []
blocks: []
related: []
---

# Issues: let a repository declare which heading realizes each role of an item, and read items by role

## Summary

Trackers that use this tool now describe an item by roles rather than by headings: acceptance criteria, steps, decisions, a dated log, a parent. Each tracker realizes a role under its own heading or field, and the headings differ between trackers. Readers that show an item's plan and position want to read those roles without parsing each tracker's prose. Today a repository has nowhere to declare which heading realizes which role, and the tool has no command that reads an item by role. Decide whether the tool takes this on, and how.

## Context

Filed from outside the tool's own work. It states needs; whether to take it on, the design, the names and the order of releases are the maintainers'.

Read on 2026-12-18 against 807c465 (v0.3.0 plus five commits):

- `docs/design.md` 4: unknown keys and unknown tables in `mgtk-repo-utils.toml` are errors (exit 2). A repository that writes a declaration table today fails its own check, so no tracker can declare its roles in a form a machine reads.
- `docs/design.md` 6: the tools read frontmatter only; no body section is read.
- Goals: per-repository differences are configuration values (vocabularies, id shape, title source, language). A declaration of roles fits this.
- Non-goals: "Validating each repository's full issue schema" and "Repository-specific conventions". Reading body sections is a widening of scope; the optional heading check below is close to the first non-goal.

Validated on 2026-12-20 against 807c465f282835c8e0997cde9c7594f3c0fa4675 (no commit since the read above): every cited passage holds as described, and `uv run mgtk-repo-utils issues-view --check` with this repository's configuration plus an `[issues.roles]` table stops with "unknown table `[issues.roles]`" and exit 2 (release 0.3.0). Three facts the design will meet that the item does not state:

- Headings outside the frontmatter are already read, though no section's content is: `link-check` (section 9) slugs every heading of a Markdown file with the port of github-slugger in `mgtk_repo_utils.slug`, and `title = "field-or-h1"` reads the first `# ` line outside fenced code (section 7).
- Section 16 already defines when two URLs name one repository (URL comparison; `same_url` in the clone package). It keeps a port other than the scheme's default, compares the SSH user when both URLs name one (a correction from the 0.3.0 code review: two accounts on one host are two repositories), and keeps the path's case. The normalisation of point 4 drops port and user and folds case, so the design either reconciles the two or says why repository identity differs from URL equality.
- `resolve --format json` (section 14) is the one JSON output today, and it carries no schema number.

## Problem

Two trackers that both have the roles cannot be read alike. The same role sits under different headings, and a reader that maps headings to roles per tracker keeps a copy of each tracker's structure, which goes stale when the tracker changes. The human-readable names of the roles also differ between trackers, and one common word names different roles in different trackers ("statement" is the title and status in one, the body in another). So a reader cannot key on the names trackers use in their prose either: a machine needs one set of keys, published by one place that every tracker and every reader already depends on.

What the readers need (needs, not a design):

1. **Declaration.** A repository's configuration can say, for each role key, what realizes it: a frontmatter key, or a heading together with how its content is read (for example a checklist whose state marks the repository declares, dated entries, entries headed by an item-local id). A repository that declares nothing behaves exactly as today. An unknown role key stays an error.
2. **Role keys published by the tool.** The keys are the field names of the projection's output (point 3) and are versioned with its schema number. Each key is defined by one sentence saying what the part is for (for example "the conditions under which the item may close", "the plan toward them") together with its shape and lifetime (for example "a checklist, kept current", "dated entries, appended"). Shape and lifetime alone do not tell two parts apart: the closing conditions and the plan are both checklists kept current, and progress and verification entries are both dated. Rules on how to write a part (what counts as a decision, when an entry is written) stay in each tracker's own prose; the tool does not interpret the content. The tool holds no mapping from headings to roles. A word that common trackers use for different roles should not be a key.
3. **Projection.** A read-only command that prints, per item, JSON with a schema number: the declared roles under their keys. Parts of an item whose role is not declared are reported by shape only (a checklist exists, dated entries exist), in a section of their own, never under a role key and never with a guessed role name.
4. **Children by reverse parent.** Where a repository declares a part-of relation, list an item's children from the children's own declarations; nobody keeps the list by hand. A value may name an item in the same repository by its id, or an item in another repository by that repository's identity and the id. Matching needs one normalisation of repository identity, applied at read time to both the value and each repository's own remote (scheme, user, port, a trailing `.git`, the scp-like ssh form, case), so that two writers that spell a remote differently still match; a value that resolves to no item is reported, not dropped. Children in another repository can be found only among repositories the reader is pointed at; the tool does not survey the disk (a non-goal).
5. **Optional check.** A check that each declared heading exists in the items that should have it, at a severity the repository chooses.

Declaration (1, 2) unblocks every tracker, since today the table is an error; the projection and reverse parent (3, 4) use the same keys, so the keys are best designed together with them even if the releases are separate.

Points for the design to settle: the case of owner and repository names in the normalisation; a repository with no remote or with several; a renamed repository; whether the check in point 5 reads items written before a repository declared its roles.

## Decisions

### D1. Take on role declarations and a read-only projection of items by role, starting with acceptance criteria and steps read as checklists and the parent read from the frontmatter, with children listed within one repository; defer the other parts until a named trigger occurs

- decided: 2026-12-20 (user)
- reason: One reader, which finds the acceptance-criteria section by a heading regex and counts its checkboxes (fenced code included), is copied byte-identical into 18 of the 33 consumer repositories found on the maintainer's machine; one implementation in the tool removes the copies, which is why the tool stopped shipping as a copy (design revision 5). Steps share the checklist reading and the parent is one frontmatter key, so both cost little beyond acceptance criteria and give readers an item's plan and position, which acceptance criteria alone would not. The other parts have little or no data in those trackers (measured 2026-12-20 over their 867 items: no parent key, no relation value naming an item in another repository, decisions mostly in dated sections of free bullets, id-headed decision entries in one repository, dated entries in two layouts), so a schema fixed for them now would freeze guesses.
- rejected: declining (the copies stay and the next reader copies again); acceptance criteria only (readers gain nothing the copied reader does not already give them); the whole item now (cross-repository parents and their repository identity, decisions, dated entries and the heading check designed against no data); declaring roles in the tracker's own files (a second configuration source outside the unknown-key rule); publishing parse kinds only and letting a repository name its sections freely (a misspelt name silently yields a missing role, and readers lose one key across trackers).
- design: `docs/design.md`, revision 7

### D2. Leave a section's verbatim text out of the first release of `issues-roles`, and add it when a reader asks for it

- decided: 2026-12-20 (user)
- reason: No reader needs what lies in a role's section beyond its task items yet. A field added later keeps the output's schema number, while a field removed after release would change it, so publishing it before it is needed costs more than waiting.
- rejected: printing each section's text verbatim, as revision 7 designed (a published field no reader uses, removable only with a schema change).
- design: `docs/design.md`, revision 7.1 (section 18, Open questions)

## Acceptance criteria

- [x] Decide whether the tool takes role declarations and the projection, and record the decision and any change to Goals and Non-goals in `docs/design.md`
- [x] If taken: the role keys, the parse kinds, the projection's schema and its number, and the identity normalisation are written in `docs/design.md` (the identity normalisation is deferred by D1; its principle is under the design's Open questions)
- [x] If taken: declaration, projection and reverse parent within one repository are released (D1; design rollout step 14); the parts D1 defers wait under the design's Open questions for the events named there

## Progress

- 2026-12-20: validated against 807c465 (Context); scope decided; `docs/design.md` revision 7 written — the background of role declarations with its measurements, alternatives N to S, section 18 (the role keys `acceptance_criteria`, `steps` and `parent`, `[issues.roles]`, the body reader and its conformance criterion, `issues-roles` and its schema number), the deferred parts and the principle for repository identity under Open questions, and a dated correction to section 12; an independent review applied before commit.
  - decision D1 (Take on role declarations and a read-only projection of items by role, starting with acceptance criteria and steps read as checklists and the parent read from the frontmatter, with children listed within one repository; defer the other parts until a named trigger occurs): added
- 2026-12-20: the implementation of design rollout step 14 planned; the design's section 18 follows D2 (revision 7.1), and the reference parser for the conformance check is markdown-it-py with its task list plugin, as a development dependency.
  - decision D2 (Leave a section's verbatim text out of the first release of `issues-roles`, and add it when a reader asks for it): added
- 2026-12-20: design rollout step 14 implemented on a feature branch, for 0.4.0 — fence and heading recognition moved into core's `markdown.py` and shared by `link-check` and the `field-or-h1` title (two edge cases of the title change), `[issues.roles]` with its configuration errors, the declared parent read by `issues-view`, and `issues-roles`. 1118 tests pass. The conformance report over the 867 items of the 33 consumer trackers on the maintainer's machine found no mismatch with markdown-it-py and 10 permitted differences, all tasks marked `[~]`. Not released yet.
- 2026-12-20: released in 0.4.0 (the release pull request #13); the item is closed. The release's CHANGELOG entry shows the title fallback's fix by its subject only, without the body that named its two edge cases; design revision 7.2 corrects section 12 to put such a mark in the subject.

## References

- `docs/design.md` Goals, Non-goals, 4 (configuration), 6 (frontmatter reader), 7 (issues-view), 14 (resolve)
- `docs/design.md` revision 7: Background of role declarations, alternatives N to S, 18 (item roles and `issues-roles`), Open questions
