# Background of ADR-0033: What the unit cannot report is derived or unknown, never a stand-in register

The decision is in its [rules](../../../.claude/rules/adr/0033-what-the-unit-cannot-report-is-derived-or-unknown.md) (ADR-0046).

## Context

The reference unit read 1117 = 0 with its fan running through two
dehumidify runs; its dump allocates no input to the tachometer
(`UNIT_BEHAVIOUR.md` §6.1, T16, T18, T21). 1112 stayed 0 while the damper was
open and the fan ran (T16, T18), so `recirculation_active` on 1112 never
turned on. The probe-OK sensors read "OK" on a headless unit with no probe,
where AL28/AL34 never fire (T4, T15). Each showed a value the user would
read as a fact about the unit.

## Considered options

- Hide the entities (as ADR-0011 does for setpoints): a reading that becomes
  real after an installer change would need a reload to appear; unknown is
  what an unwired probe already shows (ADR-0011).
- Judge recirculation with the running set of ADR-0028: counts the run-on
  Wait OFF, when the damper is already closed and no room air is drawn.

## Consequences

- Good: no entity claims a speed, a healthy probe or a recirculation state
  the unit did not report.
- Bad: wiring a tachometer or a probe later needs a reload; 7 more
  registers are read at setup.

## Confirmation

- `tests/ha/test_fan.py::test_fan_speed_unknown_without_a_tachometer_input`
- `tests/ha/test_fan.py::test_fan_speed_shown_with_a_tachometer_input`
- `tests/ha/test_fan.py::test_recirculation_is_damper_open_and_fan_running`
- `tests/ha/test_headless.py::test_probe_ok_is_unknown_without_a_probe`

```sh
! grep -n '"REG": 1112' -B3 custom_components/innova_hrds/const.py | grep -q 'C_RECIRCULATION_ACTIVE'
```

## More information

Evidence: `tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json`.
Related: ADR-0005 (unknown rather than stale), ADR-0011 (no probe, no
reading), ADR-0017 (logic keys read at setup), ADR-0028 (when the fan
runs).
