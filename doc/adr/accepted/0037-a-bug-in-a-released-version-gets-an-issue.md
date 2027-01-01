# Background of ADR-0037: A bug in a released version gets an issue; its fix closes it and the notes link it

The decision is in its [rules](../../../.claude/rules/adr/0037-a-bug-in-a-released-version-gets-an-issue.md) (ADR-0046).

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
