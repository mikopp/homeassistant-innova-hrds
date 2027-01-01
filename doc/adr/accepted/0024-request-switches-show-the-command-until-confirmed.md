# Background of ADR-0024: Request switches show the command until the unit confirms it

The decision is in its [rules](../../../.claude/rules/adr/0024-request-switches-show-the-command-until-confirmed.md) (ADR-0046).

## Context

A real unit mirrored a request into its register late: OFF read back as ON
for several polls and the switch flicked back. The enables are pending too
so that the offered climate modes and the write checks follow a toggle at
once (ADR-0022).

## Consequences

- Good: a switch does not flick back while the unit catches up.
- Bad: for up to 25 s a switch can show a command the unit then refuses;
  the warning and the fall-back to the unit's value cover it.

## Confirmation

- `tests/ha/test_write_lag.py::test_switch_follows_the_command_while_the_unit_lags`
- `tests/ha/test_write_lag.py::test_unconfirmed_request_falls_back_to_the_units_value`
- `tests/ha/test_write_lag.py::test_fan_is_not_pending_but_enables_are`
- `tests/ha/test_write_lag.py::test_unload_drops_a_pending_request`

## More information

PR #32; enables added in PR #41. Sizing the schedule from real lag:
`plans/todo.md` "Exact read-back lag per register".
