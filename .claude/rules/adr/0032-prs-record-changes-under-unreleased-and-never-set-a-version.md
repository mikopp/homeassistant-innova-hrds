---
status: accepted
date: 2026-10-22
decision-makers: mikopp
topics: [docs, ci]
paths:
  - "CHANGELOG.md"
  - ".claude/rules/changelog.md"
  - "scripts/release.py"
  - ".claude/skills/release-prep/**"
---

# ADR-0032: PRs record changes under Unreleased in release-notes shape and never set a version

## Decision

- A PR with a user-visible change MUST add its entries under
  `## Unreleased`, the first section of `CHANGELOG.md` (created if missing).
- Entries MUST sit only under these subsections, in this order, empty ones
  left out (`SUBSECTIONS` in `scripts/release.py`): `### ⚠️ Breaking
  changes`, `### ✨ Highlights`, `### 🛠️ Fixes and other changes`,
  `### 📚 Documentation`, `### 🧪 Tests and CI`.
- Entries MUST be written for a user: one bullet per change, a bold lead
  sentence and at most two more lines; sub-bullets only for steps the user
  must take; renamed ids as an old → new table under Breaking. Details:
  `.claude/rules/changelog.md`.
- A PR MUST NOT add a version heading or change the version in
  `manifest.json` or the README banners; only the release script does
  (ADR-0031).
- `scripts/release.py check` MUST run in `lint.yaml` on every PR.
- Sections released before 0.9.4 MAY keep their free-form style; only the
  top section is checked.

## Why

PRs guessed the next version, and the owner rewrote developer prose into
release notes by hand.

Background, before changing or contradicting this: `doc/adr/accepted/0032-prs-record-changes-under-unreleased-and-never-set-a-version.md`
