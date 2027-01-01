# Background of ADR-0031: Release from a prepared commit: one script prepares, CI verifies, the owner publishes a draft

The decision is in its [rules](../../../.claude/rules/adr/0031-release-from-a-prepared-commit.md) (ADR-0046).

## Context

ADR-0021 stamped the tag into the zip only, so main never held the
released version and PRs guessed it (0.9.4 on main, unreleased). Writing
it back needs a bypass ADR-0020 forbids. Home Assistant 2026.3+ prefers
brand images in the integration over the brands CDN.

## Considered options

- Stamp on publish and push back to main: needs a bypass; the tag would
  still point at the unstamped commit.
- A workflow that opens the release PR: PRs opened by `GITHUB_TOKEN` start
  no CI, so the required checks never run.

## Consequences

- Good: repo, tag and zip agree; releasing is merge plus Publish; a
  mismatched tag fails in seconds, before the long test jobs.
- Bad: one release PR per release.

## Confirmation

- `tests/test_release_script.py::test_prepare_writes_every_version_place`
- `tests/test_release_script.py::test_release_gate_refuses_a_wrong_tag`
- `tests/wiring_check.py` "manifest and brand images" (sizes, no `==` pin)

```sh
grep -q 'release.py check "$TAG"' .github/workflows/release.yaml
! grep -q 'update_hacs_manifest' .github/workflows/release.yaml
grep -q -- '--draft' .github/workflows/release-draft.yaml
grep -q '"zip_release": true' hacs.json
grep -q 'innova_hrds.zip' .github/workflows/release.yaml
! grep -q 'ignore: brands' .github/workflows/*.yaml
```

## More information

Supersedes ADR-0021 (PR #17 packaging and brand images, PR #25). How PRs
record changes: ADR-0032. Steps: the `release-prep` skill.
