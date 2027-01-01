# Background of ADR-0011: No probe means no reading and no target

The decision is in its [rules](../../../.claude/rules/adr/0011-no-probe-means-no-reading-and-no-target.md) (ADR-0046).

## Context

The Modbus manual: setpoints act only with a display or external probes.
Headless without probes, Home Assistant decides when to request, so an
editable target would mislead. The real unit reports unwired analog inputs
as a sentinel, not 0.

## Consequences

- Good: no fake temperatures, no target that does nothing.
- Bad: wiring a probe later needs a reload to show its setpoints.

## Confirmation

- `tests/ha/test_failures.py::test_unplugged_probe_is_unknown_not_stale`
- `tests/ha/test_failures.py::test_probe_alarm_blanks_climate_reading`
- `tests/ha/test_headless.py::test_setpoints_hidden_without_room_probe`
- `tests/ha/test_display.py::test_real_room_readings`

## More information

`191763b` (probe alarms blank climate), PR #15 (sentinel, hidden setpoints).
