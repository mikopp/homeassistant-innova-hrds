---
name: issue
description: Creates, retypes, splits and checks GitHub issues of this repository with the right issue type (Bug, Feature or Task), labels and content. Use before every issue an agent opens, whatever the reason (a bug, an idea, an open question about the unit, a documentation gap, a source conflict, an item moved out of plans/), when asked to log, raise, file or retype a ticket, and when a finding changes what an open issue is about.
argument-hint: "new <subject> | retype <N> | check"
---

# Issues: $ARGUMENTS

Rules: ADR-0044 (types), ADR-0037 (bugs in a released version), ADR-0038
(issue or `plans/todo.md`, never both). `gh issue` does not work in every
session; `gh api` does.

## Choose the type

Ask in this order and stop at the first yes:

1. Is something released wrong for users, or is there concrete evidence that
   it is? → **Bug**. Released means the integration or the user
   documentation. A wrong value that still needs a test is a Bug too.
2. Does the issue propose something specific the integration should gain, so
   that closing it as completed means it was built? → **Feature**. Details
   may be open.
3. Otherwise → **Task**: an open question, a test on the unit, work on the
   reference documentation or tooling, an idea where it is not decided that
   anything gets built.

| Example | Type | Why |
|---|---|---|
| #130 PM88 probably has the wrong scale | Bug | a released entity writes a wrong value, if confirmed |
| #123 warn when the supply air gets too cold | Feature | a specific new check; only its limit is open |
| #124 free cooling without the compressor | Task | may end as a how-to without code |
| #122 brine may flow through the idle unit | Task | a check is proposed only if the suspicion is confirmed |
| #95 which parameter delays the compressor start | Task | an open question about the unit |

The title does not decide: "Suspected" can be a Bug (#130) or a Task (#122).

## When not to open one

* **The answer changes nothing.** An open detail of a register that no entity,
  guard, program or user guide uses is not an issue, even if a source
  conflict or an unconfirmed scale is real. Example: #140, the scale of the
  test mode values PT02, PT03, PT04 and PT11. Say so in the register page instead.
* **It was closed as not planned.** Do not open it again, or reopen it, without
  new evidence that it affects users. Ask the owner first.

## Labels

They add to the type and never replace it: `bug` on a Bug, `enhancement` on a
Feature or on a Task that may improve the integration, `documentation`,
`question` while an answer or a test is missing, `hardware-report`. Use only
labels that exist.

## new

```
- [ ] 1. Search open and closed issues for the subject, and plans/todo.md:
        gh api "repos/mikopp/homeassistant-innova-hrds/issues?state=all&per_page=100&page=1" \
          --jq '.[] | select(.pull_request == null) | "#\(.number) \(.state) \(.title)"'
        → extend an open issue instead of adding a second one
        → closed as not planned, or the answer changes nothing: stop (above)
- [ ] 2. One subject per issue. A bug found while answering a question is its
        own issue
- [ ] 3. Choose the type and labels (above)
- [ ] 4. Write the body to a file outside the repository (below)
- [ ] 5. Create it, with the type:
        gh api -X POST repos/mikopp/homeassistant-innova-hrds/issues \
          -f title="..." -f type=Task -f "labels[]=question" -F body=@<file> \
          --jq '"#\(.number) \(.type.name) \(.html_url)"'
- [ ] 6. Read the output: a type of null was dropped; set it with retype
- [ ] 7. An item of plans/todo.md the issue now tracks: remove it there
        (ADR-0038)
```

Title: what is wrong, wanted or asked, in words a user understands. A
suspicion starts with `Suspected:`, a question with `Open question:`.

Body, in plain language, with proven and suspected facts kept apart and each
source linked. Use only the sections that apply; do not copy the bug form's
headings into a Feature or Task:

| Type | Sections |
|---|---|
| Bug | Affected versions (ADR-0037) · What the user sees and what is expected · Evidence, how it was found · Fix, or how to confirm it |
| Feature | What the user gets · Evidence · Proposal · To decide · Done when · Plan, if there is one |
| Task | The question or the work · What is known · How to settle it · What changes for each outcome |

Never include private data: gateway addresses, names, email addresses.

## retype

When a finding changes what an issue is about:

```
gh api -X PATCH repos/mikopp/homeassistant-innova-hrds/issues/<N> -f type=Feature --jq '.type.name'
```

* A Task whose idea the owner decides to build becomes a Feature.
* A Task that uncovers a bug in a released version: open a Bug for it and link
  both. Retype the Task instead if nothing else in it stays open.
* A suspected Bug that turns out to be right as shipped: close it as not
  planned with the evidence, or retype it if other work stays.

Change the labels and the title with it. Do not change the type of an issue
somebody else opened without the owner's agreement, except to set a missing one.

## check

List issues without a type (repeat with `page=2`, ... until nothing comes):

```
gh api "repos/mikopp/homeassistant-innova-hrds/issues?state=all&per_page=100&page=1" \
  --jq '.[] | select(.pull_request == null and .type == null) | "#\(.number) \(.title)"'
```

Read each issue with its comments, then set the type.
