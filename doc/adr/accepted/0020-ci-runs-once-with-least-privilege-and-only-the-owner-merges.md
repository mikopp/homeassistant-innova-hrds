# Background of ADR-0020: CI runs once per change with least privilege; only the owner merges or releases

The decision is in its [rules](../../../.claude/rules/adr/0020-ci-runs-once-with-least-privilege-and-only-the-owner-merges.md) (ADR-0046).

## Context

A plain `push:` ran every workflow twice for a branch with an open PR.
Mutable action tags let a compromised upstream run code in CI. "Restrict
updates" forced a bypass on every merge (PR #29). A ruleset cannot stop an
installed app from merging a green PR, so the rule is the agent's. A draft
release creates no tag, so the draft job's token cannot release anything.

## Consequences

- Good: one run per change, minimal token scope, supply chain pinned.
- Bad: hassfest needs manual re-pinning.

## Confirmation

```sh
for f in .github/workflows/*.yaml; do grep -q '^permissions:' "$f"; done
! grep -hE '^\s*-?\s*uses: [^.]' .github/workflows/*.yaml | grep -vE '@[0-9a-f]{40}( |$)'
! grep -nE -A1 '^  push:' .github/workflows/*.yaml | grep -E -- '-[0-9]+-' | grep -v 'branches: \[main\]'
test "$(grep -l 'contents: write' .github/workflows/*.yaml | tr '\n' ' ')" = ".github/workflows/release-draft.yaml .github/workflows/release.yaml "
test "$(cat .github/workflows/*.yaml | grep -c 'uses: actions/checkout@')" = "$(cat .github/workflows/*.yaml | grep -c 'persist-credentials: false')"
```

## More information

`b8bafa8` (SHA pins), PR #16 (triggers), PR #27 (permissions, pins),
PR #29 (repository settings), the release-draft job (ADR-0031).
