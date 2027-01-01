---
status: accepted
date: 2026-10-22
decision-makers: mikopp
topics: [ci]
supersedes: [ADR-0021]
paths:
  - "scripts/release.py"
  - ".github/workflows/release.yaml"
  - ".github/workflows/release-draft.yaml"
  - ".claude/skills/release-prep/**"
  - "hacs.json"
  - "custom_components/innova_hrds/manifest.json"
  - "custom_components/innova_hrds/brand/**"
---

# ADR-0031: Release from a prepared commit: one script prepares, CI verifies, the owner publishes a draft

## Decision

- A release MUST be a normal GitHub release (not a pre-release: HACS hides
  those) whose tag is `vX.Y.Z`.
- A release MUST be prepared by `scripts/release.py <X.Y.Z | --bump …>` in
  a release PR, before the tag exists. The owner runs it locally (it
  branches, commits, pushes and opens the PR), or an agent runs it through
  the `release-prep` skill (`--no-git`). It is the only code that writes the
  version: `manifest.json`, `## Unreleased` → `## X.Y.Z (date): title` in
  `CHANGELOG.md`, the `## Release X.Y.Z` banners in `README.md` and
  `README.de.md`, and links to the English banner's anchor.
- The release process MUST NOT depend on README prose beyond the version
  banner, so it works the same before and after 1.0.
- An agent-prepared release MUST review `plans/todo.md` against the
  release's entries and carry any updates in the release PR; the local
  script reminds the owner to do the same.
- Merging a release PR MUST lead to a draft release (`release-draft.yaml`):
  title `vX.Y.Z: <changelog title>`, body `release.py notes X.Y.Z`. Only the
  owner publishes it (ADR-0020).
- `release.yaml` MUST first run `verify` (`release.py check "$TAG"`): the
  tag, the manifest, the top CHANGELOG heading and both banners name one
  version and no Unreleased section is left. hassfest, hacs, tests and e2e
  run after it, `package` only after all of them.
- `package` MUST NOT change any file: the zip of
  `custom_components/innova_hrds` equals the tagged commit. It attaches
  `innova_hrds.zip` (`hacs.json`: `zip_release`, `filename`) and fills an
  empty release body from `release.py notes`. A release without the zip
  MUST be fixed by re-running `package`, not left.
- Brand images MUST ship in `custom_components/innova_hrds/brand/` (`icon`,
  `logo`, `@2x`, `dark_*`; the Innova mark `#00643e`, white for dark), not
  Home Assistant branded images. The HACS checks MUST NOT ignore `brands`.

## Why

When the tag was stamped into the zip only, main never held the released
version and PRs guessed it. Writing it back to main needs a bypass that
ADR-0020 forbids.

Background, before changing or contradicting this: `doc/adr/accepted/0031-release-from-a-prepared-commit.md`
