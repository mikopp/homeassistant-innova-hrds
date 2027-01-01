# Background of ADR-0038: A plan holds open work only, shrinks as it goes and is deleted when done

The decision is in its [rules](../../../.claude/rules/adr/0038-plans-hold-open-work-only-and-are-deleted-when-done.md) (ADR-0046).

## Context

Plans kept finished work, results and reasoning next to the open steps. They
grow past what is worth loading to do one step, and a fact left in a plan has
a second home that goes stale.

## Considered options

- Keep finished plans as records: a second home for facts; git has them.
- Rules in the skill only: not loaded when a plan is just read or edited.

## Consequences

- Good: a plan shows what is left; its size stays bounded.
- Bad: closing takes a distilling step, and every pointer to the plan (other
  docs, ADRs, code comments) must be updated with it.

## Confirmation

`tests/plans_check.py` (lint workflow) checks Status, Close, master lines,
sizes and that every named plan exists:

- `tests/test_plans_check.py::test_plan_needs_status_and_close`
- `tests/test_plans_check.py::test_size_warns_then_fails`
- `tests/test_plans_check.py::test_sub_plan_needs_a_master_that_names_it`
- `tests/test_plans_check.py::test_todo_is_exempt_from_status_and_close`
- `tests/test_plans_check.py::test_a_named_plan_must_exist`

```sh
grep -q "python3 tests/plans_check.py" .github/workflows/lint.yaml
```

## More information

Workflow: the `/new-plan` skill (`.claude/skills/new-plan/SKILL.md`). Homes:
ADR-0027.
