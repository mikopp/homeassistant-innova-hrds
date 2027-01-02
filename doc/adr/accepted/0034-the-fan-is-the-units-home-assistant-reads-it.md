# Background of ADR-0034: The fan is the unit's; Home Assistant shows it and sets only the band

The decision is in its [rules](../../../.claude/rules/adr/0034-the-fan-is-the-units-home-assistant-reads-it.md) (ADR-0046).

## Context

The unit takes no fan-speed request over Modbus. PM20 is the display's
setpoint ("via Display (read only)", handbook PM20); the unit sets it itself
(`UNIT_BEHAVIOUR.md` §6.1, T22). Without a display a write inside the band was
acknowledged and never seen at a 0.5 s read (T23, T28), one below the band was
refused with exception 04 (T27). Raising the band minimum raises a running
fan, lowering it does not (T24–T26). The fan starts and stops with the DEU /
INT requests and no register switches it by itself (§9.2–9.3), so a read-only
`fan` entity was still a control to dashboards and voice assistants.

## Considered options

- Set a speed by writing the band (minimum to raise, maximum to lower): two
  EEPROM writes per change, lost at the end of each request, and lowering
  through the maximum is untested (`plans/fan-speed-tests.md` test G). May be
  proposed once G is run.
- Keep writing PM20 in case a display unit takes it: on the tested unit every
  write did nothing or failed, which the entity cannot tell the user.
- A read-only `fan` entity (`FanEntityFeature(0)`): Home Assistant still
  treats it as switchable, and hides `percentage` without `SET_SPEED`.

## Consequences

- Good: no entity offers a control that does nothing; what is shown is what
  the unit does.
- Bad: breaking for users of `fan.hrds_supply_fan`, `climate.set_fan_mode`
  or `number.fan_manual_speed`; the speed can only be raised, through the
  band numbers.

## Confirmation

- `tests/ha/test_fan.py::test_fan_follows_the_band_during_dehumidify`
- `tests/ha/test_fan.py::test_no_fan_control_and_nothing_written_to_pm20`
- `tests/ha/test_fan.py::test_old_fan_entity_and_manual_speed_number_are_removed`
- `tests/ha/test_headless.py::test_non_r_unit_has_no_fan_entities`
- `tests/sim/test_device.py::test_fan_starts_at_the_band_minimum_and_follows_a_raised_one`
- `tests/sim/test_device.py::test_pm20_write_is_not_kept_and_outside_the_band_refused`

```sh
test ! -e custom_components/innova_hrds/fan.py
! grep -nE '^ *Platform\.FAN,$' custom_components/innova_hrds/__init__.py
! grep -n "write_entity_value(C_FAN_MANUAL" custom_components/innova_hrds/*.py
```

## More information

Evidence: `tests/devices/runs/hrds_30+_fan_band_2026-10-23.json`, T19,
T22–T28. Origin: ADR-0008 (`b1ca765`, `bb829ec`). Related: ADR-0006,
ADR-0023 (EEPROM), ADR-0028 (when the fan runs).
