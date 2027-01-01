# Background of ADR-0032: PRs record changes under Unreleased in release-notes shape and never set a version

The decision is in its [rules](../../../.claude/rules/adr/0032-prs-record-changes-under-unreleased-and-never-set-a-version.md) (ADR-0046).

## Context

PRs guessed the next version (`## 0.9.4`, manifest and banner on main
before any release), and the CHANGELOG was developer prose that the owner
rewrote by hand into the v0.9.3 release notes (Breaking, themed sections,
docs, tests). Writing the entries in release-notes shape when the change is
made lets the notes be cut from the file without an LLM, so the same
script works locally, for an agent and in CI.

## Consequences

- Good: the release notes cost nothing at release time; a PR cannot break
  the versioning; Breaking changes are always at the top.
- Bad: PR authors write the entry a little more carefully.

## Confirmation

- `tests/test_release_script.py::test_lint_refuses_a_guessed_version`
- `tests/test_release_script.py::test_lint_refuses_a_broken_structure`
- `tests/test_release_script.py::test_notes_keep_user_parts_and_fold_docs`

```sh
python3 scripts/release.py check
grep -q 'scripts/release.py check' .github/workflows/lint.yaml
```

## More information

Release side: ADR-0031. Format of the v0.9.3 notes this mirrors: the
GitHub release v0.9.3.
