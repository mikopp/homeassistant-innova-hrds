---
name: release-prep
description: Prepares a vX.Y.Z release of the integration for the owner to publish, with scripts/release.py (version, changelog heading, README banners) plus a review of plans/todo.md. Use only when asked to prepare a release.
disable-model-invocation: true
argument-hint: "[X.Y.Z | patch | minor | major]"
---

# Prepare release $ARGUMENTS

Rules: ADR-0031 (how a release is made), ADR-0032 (the CHANGELOG), ADR-0020
(only the owner merges and publishes). The script does the same as when the
owner runs it locally; this skill adds the parts that need judgement.

```
- [ ] 1. Version: $ARGUMENTS if it is X.Y.Z; otherwise bump the manifest
        version (`patch` by default; propose `minor` when Unreleased has
        Breaking changes, and ask). `python3 scripts/release.py check` first.
- [ ] 2. Always check for pre-releases that were never fully released:
        gh api "repos/{owner}/{repo}/releases?per_page=100"
        Take each published release with `prerelease: true` whose version is
        above the newest normal (not draft, not pre-release) one. For each,
        ask the user, naming the version: "Fold vA.B.C into vX.Y.Z?" Yes
        means vA.B.C is never fully released: fold it in (step 6). No leaves
        its section as it is. Ask even if the request already hints at an
        answer for another version. If the list cannot be read, say so and
        stop.
- [ ] 3. Read `## Unreleased` in CHANGELOG.md, and the section of each
        version to fold. Tighten bullets that break
        .claude/rules/changelog.md (user-facing, bold lead, short); do not
        drop content. Pick a short title (a few words naming the main
        changes, like the existing headings) that covers the folded versions
        too.
- [ ] 4. plans/todo.md against the same entries:
        * remove items this release resolves (with the evidence
          the item asks for: a T row in UNIT_EVIDENCE.md, ADR-0027);
        * note items this release makes possible or more urgent;
        * in notes that name a folded version, name X.Y.Z instead;
        * change nothing that is not backed by an entry or evidence.
        List every change for the PR body.
- [ ] 5. python3 scripts/release.py <X.Y.Z> --no-git --title "<title>"
        (it runs ruff, wiring_check and adr_check; fix any failure)
- [ ] 6. Fold, only after step 5 (the script refuses a CHANGELOG whose
        folded heading is already gone). Move every entry of each folded
        section into the `## X.Y.Z` section and delete the old heading:
        * same subsections, in the order of .claude/rules/changelog.md;
        * the notes describe the change since the last normal release: merge
          bullets about the same thing into one, and rewrite or drop what a
          later change undid. Keep every Breaking step the user must take;
        * then run `python3 scripts/release.py check`.
- [ ] 7. python3 scripts/release.py notes <X.Y.Z>: read it as a user would.
- [ ] 8. Commit, push, open a PR "Release vX.Y.Z: <title>" whose body has
        the todo changes, the folded versions (and what was merged or
        dropped) and the notes preview. Tell the owner: merge it;
        release-draft.yaml then drafts vX.Y.Z with these notes; review the
        draft and Publish it (normal release, not a pre-release); check
        that innova_hrds.zip is attached, re-run `package` if not. For a
        folded version, also: never promote that pre-release. Do not delete
        or edit its release or tag.
```

The README's "Road to 1.0" is information for users, not a release step.
Never publish the release or merge the PR yourself.
