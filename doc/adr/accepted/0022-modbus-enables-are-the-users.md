# Background of ADR-0022: The Modbus enables are the user's

The decision is in its [rules](../../../.claude/rules/adr/0022-modbus-enables-are-the-users.md) (ADR-0046).

## Context

The unit acts on a Modbus request only while its enable is on (handbook
6.1). Asserting the enables (ADR-0003) took the choice away from the user,
switched running display units off, and rested on a power-cycle loss the
reference unit does not show (`UNIT_BEHAVIOUR.md` §4.5, T7). With an enable
off the integration only observes that function, so it also works as a pure
monitor.

## Consequences

- Good: the user decides which functions Home Assistant may operate; adding
  the integration changes nothing on a running unit.
- Bad: after install, operating needs the enables switched on by hand (the
  README setup step 4 lists them).

## Confirmation

- `tests/ha/test_headless.py::test_modbus_enable_switched_off_stays_off`
- `tests/ha/test_headless.py::test_turning_ph02_off_is_a_start_while_modbus_holds_the_unit_off`
- `tests/ha/test_headless.py::test_dehumidify_enable_off_refuses_dry_and_observes`
- `tests/ha/test_headless.py::test_request_latched_while_disabled_does_not_count`
- `tests/ha/test_headless.py::test_on_off_enable_off_keeps_the_side_the_unit_is_on`
- `tests/ha/test_headless.py::test_power_cycle_loses_nothing_and_writes_nothing`

## More information

Issue #169 (turning PH02 off started the reference unit). PR #31 (PH27 is INT's enable, PG02 read-only), PR #41.
