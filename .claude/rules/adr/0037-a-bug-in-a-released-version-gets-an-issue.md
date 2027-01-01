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

## Context

The `DeviceInfo` deprecation warnings that released 0.9.7 logs on Home
Assistant 2026.12 were found by the nightly e2e run against the beta image
and fixed in PR #78 with no trace a user could find: nothing to search for,
subscribe to or link from the release. Released entries so far used a bare
`(#74)`, which is a link in the release body but plain text in
`CHANGELOG.md`.

## Considered options

- The fix PR alone (as before): the bug cannot be found from the issue
  tracker, users who hit it have nothing to follow, and the PR does not
  record which releases were affected.
- An issue for every fix, test and CI ones included: noise for users
  watching the tracker, for bugs no installation can hit.

## Consequences

- Good: every user-facing bug of a release is searchable, closes on merge,
  and is linked from the release that fixes it.
- Bad: one more step for each fix of a released bug.

## Confirmation

- `tests/test_release_script.py::test_lint_refuses_a_bare_or_mismatched_reference`
- `tests/test_release_script.py::test_lint_accepts_linked_references`

```sh
python3 scripts/release.py check
grep -q 'def check_references' scripts/release.py
```

## More information

First applied in PR #78. Changelog shape: ADR-0032 and
`.claude/rules/changelog.md`. Release notes: ADR-0031.
