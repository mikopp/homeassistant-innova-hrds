# Background of ADR-0043: The behaviour page explains the HRDS+, and what is seen but not understood stays marked

The decision is in its [rules](../../../.claude/rules/adr/0043-the-behaviour-page-explains-the-unit-and-marks-what-is-not-understood.md) (ADR-0046).

## Context

Up to PR #133 one page held the behaviour, the test log, the forum posts and one unit's
factory values. Findings from the reference unit read like general facts, and register
responses without a known meaning stood next to the handbook's logic. Only one unit has
been tested; evidence from other sizes and variants has to fit in without a rebuild.

## Considered options

- A box for everything seen on one unit only: what is understood and always works would
  look doubtful just because a second unit is missing. Rejected by the owner.
- Evidence at the end of the same page: a quarter of the page, in the reader's way.
- Photos from the forum: they belong to their authors.

## Consequences

- Good: a reader sees what the HRDS+ does and what is still open; a second unit is a row.
- Bad: a test result is two edits (evidence, behaviour); a diagram has to be kept in step.

## Confirmation

- `tests/test_wiring.py::test_wiring_check` ("unit tests and diagrams are linked",
  "vendor posts are linked")

```sh
grep -q "Observed, not yet explained" doc/references/UNIT_BEHAVIOUR.md
! grep -n "reference unit" doc/references/UNIT_BEHAVIOUR.md
```

## More information

Extends ADR-0027 (sources and tags) and ADR-0042 (unused registers).
