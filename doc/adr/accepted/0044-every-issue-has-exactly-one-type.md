# Background of ADR-0044: Every issue has exactly one type: Bug, Feature or Task

The decision is in its [rules](../../../.claude/rules/adr/0044-every-issue-has-exactly-one-type.md) (ADR-0046).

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
