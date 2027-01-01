---
status: accepted
date: 2026-12-05
decision-makers: mikopp
topics: [docs, ci]
paths:
  - "CHANGELOG.md"
  - ".claude/rules/changelog.md"
  - "scripts/release.py"
---

# ADR-0037: A bug in a released version gets an issue; its fix closes it and the notes link it

## Decision

- A bug found in a released version MUST get a GitHub issue (type Bug, ADR-0044)
  before or together with the PR that fixes it, unless an issue for it is
  already open. That covers anything the release ships or tells the user:
  `custom_components/innova_hrds` and the user documentation (README,
  `doc/entity-reference.md`). The issue MUST say which released versions are
  affected (and on which Home Assistant version, if that matters), what the
  user sees, and how it was found.
- A bug only in tests, CI or development tooling (`tests/`, `.github/`,
  `scripts/`) MAY go without an issue: no installation can hit it.
- The PR that fixes it MUST name the issue with a closing keyword in its
  description (`Fixes #N`), so merging the PR closes the issue.
- The PR's CHANGELOG entry for the fix MUST end with the issue as a link,
  `([#N](https://github.com/mikopp/homeassistant-innova-hrds/issues/N))`.
  The release notes are cut verbatim from that entry (ADR-0032), so they
  link it too.
- In `## Unreleased`, an issue or PR number MUST be a Markdown link whose
  text matches its target (`[#N](…/issues/N)` or `[#N](…/pull/N)`): GitHub
  does not link a bare `#N` in `CHANGELOG.md`. `release.py check`
  (`check_references`) MUST refuse a bare or mismatched one.

## Why

A bug that a release logged was fixed without a trace a user could find,
subscribe to or reach from the release notes.

Background, before changing or contradicting this: `doc/adr/accepted/0037-a-bug-in-a-released-version-gets-an-issue.md`
