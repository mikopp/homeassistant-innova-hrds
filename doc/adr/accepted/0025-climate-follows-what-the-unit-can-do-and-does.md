# Background of ADR-0025: The climate mode says what can make the unit act; the action says what it does

The decision is in its [rules](../../../.claude/rules/adr/0025-climate-follows-what-the-unit-can-do-and-does.md) (ADR-0046).

## Context

The unit ORs its request sources (its own room logic, the DEU/INT digital
inputs, Modbus; handbook 6.1). A headless unit switched on with nothing
requested never acts, yet was shown as Dry; any winter INT was shown as
Heating although the unit has no heat source and only warm water heats. A
refused Dry used to clear a running Cool before being refused.

## Consequences

- Good: the card is honest about what the unit will and does do.
- Bad: Auto is verified only on the derived `display_cnu2` overlay, not on a
  real display unit (README banner).

## Confirmation

- `tests/ha/test_headless.py::test_unit_on_without_request_is_standby`
- `tests/ha/test_headless.py::test_turn_on_goes_to_standby_and_turn_off_switches_off`
- `tests/ha/test_headless.py::test_dehumidify_request_from_another_source_shows_dry`
- `tests/ha/test_headless.py::test_heating_needs_warm_water`
- `tests/ha/test_headless.py::test_summer_int_blocked_by_al03_is_drying`
- `tests/ha/test_headless.py::test_refused_dry_leaves_a_running_cool_alone`
- `tests/ha/test_failures.py::test_off_switches_the_unit_off_when_a_request_cannot_be_cleared`
- `tests/ha/test_display.py::test_auto_lets_the_unit_dehumidify_on_its_own`
- `tests/ha/test_display.py::test_target_temperature_range_follows_the_season`
- `tests/ha/test_fan.py::test_no_fan_control_and_nothing_written_to_pm20`

```sh
! grep -nE "FAN_MODE|fan_mode" custom_components/innova_hrds/climate.py
```

## More information

PR #34 (Off/Auto, evidence), PR #36 / #37 (precheck, Standby, Off is off),
PR #41 (enables trim modes).
