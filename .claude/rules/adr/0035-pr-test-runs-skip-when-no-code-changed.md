---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [ci, tests]
paths:
  - ".github/workflows/{tests,e2e}.yaml"
  - ".github/test-paths"
---

# ADR-0035: A pull request that changes no code skips the test runs, and the checks still pass

## Decision

- On `pull_request`, `tests.yaml` and `e2e.yaml` MUST run their test steps
  only when a changed file matches a pattern in `.github/test-paths`
  (integration code, tests, scripts, test dependencies, the HA image pin,
  these two workflows and the list itself). The `changes` step decides,
  from `git diff HEAD^1 HEAD` of the PR merge commit.
- Every other event (push to `main`, `schedule`, `workflow_dispatch`,
  `workflow_call` from `release.yaml`) MUST run everything.
- The skip MUST be per step (`if: steps.changes.outputs.run == 'true'`),
  never a workflow `paths:` filter or a job-level `if:`: the jobs `pytest`
  and `e2e (pinned)` are required checks (`.github/REPO_SETTINGS.md`) and
  must report success on a skipped PR.
- A file that a test reads MUST be covered by a pattern; add it to
  `.github/test-paths` when a test starts depending on a new path.

## Why

A docs-only PR spent about four minutes on tests of nothing it changed. Lint
still runs on every PR.

Background, before changing or contradicting this: `doc/adr/accepted/0035-pr-test-runs-skip-when-no-code-changed.md`
