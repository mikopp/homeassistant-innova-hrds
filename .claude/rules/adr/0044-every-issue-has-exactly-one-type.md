---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [docs]
paths:
  - ".github/ISSUE_TEMPLATE/*.yml"
  - ".claude/skills/issue/**"
  - ".github/REPO_SETTINGS.md"
---

# ADR-0044: Every issue has exactly one type: Bug, Feature or Task

## Decision

- Every GitHub issue MUST have one of the repository's issue types, set when
  it is created:
  - **Bug**: something released is wrong for users, or there is concrete
    evidence that it is. Released means the same as in ADR-0037: the
    integration and the user documentation.
  - **Feature**: it proposes something specific that the integration should
    gain. Details MAY be open.
  - **Task**: everything else: open questions, tests on the unit, reference
    documentation, tooling, and ideas where it is not decided that anything
    gets built.
- A label MUST NOT stand in for the type. Labels MAY add to it (`enhancement`
  on a Feature or a Task, `question`, `documentation`).
- The type MUST follow what the issue is about: a Task whose idea the owner
  decides to build becomes a Feature; a released bug found in a Task gets a
  Bug issue of its own, unless nothing else in the Task stays open.
- Every issue form MUST set `type`.
- An agent MUST create and retype issues with the `/issue` skill.

## Why

Bugs, wanted features and open questions about the unit could only be told
apart by label, and `enhancement` stood both on features and on ideas that may
never become code.

Background, before changing or contradicting this: `doc/adr/accepted/0044-every-issue-has-exactly-one-type.md`
