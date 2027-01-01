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

## Context

None of the first 36 issues had a type. Bugs, wanted features and open
questions about the unit could only be told apart by label, and `enhancement`
stood both on features (#123) and on ideas that may never become code (#124).
Only forms for bugs and hardware reports existed, so questions were written
under the bug form's headings (#98).

## Considered options

- Labels only, as before: several can apply at once and none is required.
- A type "Question" or "Research": issue types cover what has to be done; the
  label `question` already marks a missing answer.
- A workflow that reports issues without a type: it acts only after the issue
  exists and needs a token that can write issues (ADR-0020).

## Consequences

- Good: bugs, features and research can be listed and filtered apart.
- Bad: the type has to be reviewed when an issue changes direction, and
  nothing enforces it for an issue opened outside the forms and the skill.

## Confirmation

```sh
for f in .github/ISSUE_TEMPLATE/*.yml; do
  case "$f" in */config.yml) continue ;; esac
  grep -qE "^type: (Bug|Feature|Task)$" "$f" || exit 1
done
grep -q "/issue" CLAUDE.md
```

`/issue check` lists issues without a type.

## More information

Bugs and their fix PRs: ADR-0037. Issue or `plans/todo.md`: ADR-0038.
