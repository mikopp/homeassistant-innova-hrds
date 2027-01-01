---
status: accepted
date: 2026-10-22
decision-makers: mikopp
topics: [ci]
paths:
  - ".github/**"
---

# ADR-0020: CI runs once per change with least privilege; only the owner merges or releases

## Decision

- Workflows MUST trigger on `pull_request` and on `push` to `main` only
  (plus `workflow_dispatch`; hacs also daily, e2e also nightly with the
  `beta` image allowed to fail). MUST NOT use a plain `push:` trigger.
  tests and e2e MUST cancel a superseded PR run (`concurrency`).
- Every workflow MUST set `permissions: contents: read` at the top; only
  `release.yaml`'s `package` job and `release-draft.yaml`'s `draft` job MAY
  raise it to `contents: write`. Every `actions/checkout` MUST set
  `persist-credentials: false`; a job that needs the token uses `gh` with
  `GH_TOKEN`, so no token is left in `.git/config` for later steps.
- Actions MUST be pinned to commit SHAs with a version comment (Dependabot
  bumps them). hassfest has no release tags: it is pinned to a `master`
  commit and re-pinned by hand.
- Branch protection is a GitHub setting recorded in
  `.github/REPO_SETTINGS.md`. MUST NOT add "Restrict updates" on the default
  branch, nor an app to any bypass list.
- Agents MUST NOT merge pull requests or publish releases; they open PRs
  and leave merging and releasing to the owner. A workflow MAY create a
  draft release (ADR-0031); only the owner publishes it, and publishing
  creates the tag, which the tag ruleset limits to the admin.

## Why

A plain `push:` ran every workflow twice for a branch with an open PR. Mutable
action tags would let a compromised upstream run code in CI. "Restrict updates"
forced a bypass on every merge. No ruleset stops an installed app from merging
a green PR, so agents must not.

Background, before changing or contradicting this: `doc/adr/accepted/0020-ci-runs-once-with-least-privilege-and-only-the-owner-merges.md`
