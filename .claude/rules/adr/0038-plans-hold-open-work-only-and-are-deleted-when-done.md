---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [docs]
paths:
  - "plans/*.md"
  - ".claude/skills/new-plan/**"
  - "tests/plans_check.py"
---

# ADR-0038: A plan holds open work only, shrinks as it goes and is deleted when done

## Decision

- Feature work MUST have a plan `plans/<feature>.md`; a small change the owner
  asks for directly needs none. Implementation MUST NOT start before the owner
  approves the plan.
- A plan MUST hold open work and hypotheses only, hypotheses marked as such.
  A confirmed fact MUST move to its home (ADR-0027: `UNIT_BEHAVIOUR.md` with
  a `T` row, `MODBUS_REGISTERS.md`, an ADR, the entity reference, ...).
- Steps MUST be numbered and marked `[TODO]`, `[IN_PROGRESS]` or `[DONE]`.
  Every plan MUST have a `## Status` section, updated after each step.
- A finished step or phase MUST be reduced: move its facts to their home, then
  collapse it to one line (result and pointer or PR). Open work and a fact not
  yet in its home MUST NOT be dropped.
- A plan over 25,000 characters (`WARN_CHARS`) SHOULD be collapsed first, then
  split into a master and sub-plans. It MUST NOT exceed 40,000 (`MAX_CHARS`).
- A sub-plan MUST carry the line `Master: plans/<master>.md`, and its master
  MUST name each sub-plan's file.
- The last step MUST be `Close:`: check the plan's whole change against the
  ADRs of its topics (`/adr check`) and settle what it finds, distil the
  results into their homes, update the pointers to the plan (grep for its
  filename), check the sizes, then DELETE the plan file. Git history is the archive.
- `plans/todo.md` is the standing backlog of open hardware questions, not a
  plan: it needs no Status or Close and MUST NOT be closed; only the size
  limits apply. An answered item is removed, as its introduction says. Where a
  plan and `todo.md` cover the same item, `todo.md` MUST only point to the
  plan.
- `todo.md` MUST NOT hold an item that an open GitHub issue tracks; the issue
  is its home, and docs link the issue. An item the issue covers only in part
  keeps the rest. An item MAY name an issue it waits for. When an issue is
  opened for an item, first make sure the issue has its content, then remove
  the item.

## Why

Finished work makes a plan grow past what is worth loading to do one step, and
a fact left in a plan has a second home that goes stale.

Background, before changing or contradicting this: `doc/adr/accepted/0038-plans-hold-open-work-only-and-are-deleted-when-done.md`
