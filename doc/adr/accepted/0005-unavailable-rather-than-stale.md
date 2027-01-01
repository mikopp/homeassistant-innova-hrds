# Background of ADR-0005: An entity is unavailable or unknown rather than stale

The decision is in its [rules](../../../.claude/rules/adr/0005-unavailable-rather-than-stale.md) (ADR-0046).

## Context

A dead gateway used to be indistinguishable from a healthy one: the hub kept
the previous values and templates gating on `has_value()` saw stale readings.
The availability fix then made the composite climate and fan entities
permanently unavailable, and later a single silent register kept its value
forever. Entities also sat at unknown for a whole scan interval after setup.

## Consequences

- Good: automations can trust a value; a lost link is visible at once.
- Bad: a flaky gateway shows unavailable gaps in history.

## Confirmation

- `tests/ha/test_failures.py::test_offline_goes_unavailable_and_recovers`
- `tests/ha/test_failures.py::test_a_register_that_stops_answering_goes_unavailable`
- `tests/ha/test_restart.py::test_boot_before_the_unit_is_reachable`
- `tests/wiring_check.py` "composite entities resolve availability correctly"

## More information

`77f2aec`, `c169cda` (composite availability), PR #16 (primed read-back),
PR #24 (stale register). No reading from an unwired probe: ADR-0011.
