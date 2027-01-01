---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [modbus-writes, requests]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/{switch,number,climate,entity_common}.py"
---

# ADR-0045: The evaporator setpoint is written only with a request, when the user turned that on

## Decision

- The integration MAY write PU11 (1873) by itself only as part of a DEU or INT
  request raised through Home Assistant, and only while a setup switch allows
  it. The switch MUST default to off; with it off the integration MUST NOT
  write PU11 except when the user sets the installer number.
- The value MUST follow from the requests as they are after this one. A
  latched INT the unit does not act on (PH27 or PG02 off) does not count:
  - INT in summer, with or without DEU: the cooling setting;
  - DEU without INT, or with INT in winter: the dehumidify setting;
  - INT without DEU in winter, or in summer with PU05 off: PU11 MUST NOT be
    touched, the compressor stays off.

  The season is `hub.active_season`, unknown counts as not summer (ADR-0013);
  an unknown PU05 counts as on.
- The two settings MUST be numbers the integration holds: dehumidify 5 to
  10 °C (default 6), cooling 8 to 12 °C (default 11). The range MUST be checked
  again before a write; for a stored value outside it the default is used and
  a warning logged. Switch and numbers MUST restore only a state stored with
  their own unique id, as ADR-0012 demands of the gate.
- PU11 MUST be written before the request, through `write_entity_value`
  (ADR-0006), and only after the request passed `check_write_allowed`. A
  refused request MUST NOT change PU11. The guards MUST be judged again after
  the PU11 step, which can take seconds; a request refused only then leaves
  the PU11 already written.
- The live register MUST be read first and written only if it differs. A
  failed read MUST count as a failed write: nothing is written to PU11,
  unlike other writes in `_write_registers`.
- A PU11 read or write that fails MUST be logged as a warning and MUST NOT
  stop the request. No value of PU11 MAY refuse a request.
- PU11 MUST NOT be set back: not when a request ends, at a restart, or when
  the switch is turned on or off.
- After the write PU11 MUST be pending like a request (ADR-0024) until it
  reads back. The settings MUST be restored before the gate can open.
- Mode changes MUST run one at a time, and a mode MUST change PU11 at most once:
  COOL raises INT before DEU, DRY clears INT before it raises DEU, HEAT clears
  DEU before it raises INT.

## Context

The unit has one evaporator setpoint for both requests, while the vendor
suggests a low one for dehumidifying and a higher one for cooling
(`UNIT_BEHAVIOUR.md` §2.1). It only steers the compressor, which does not run
when INT heats (§3.6). ADR-0023 says installer parameters SHOULD NOT be toggled
per operating cycle, because the EEPROM's write limit is not documented. This
is a deliberate exception: the user opts in, and PU11 is written only when the
need changes between dehumidifying and cooling, not in every cycle.

## Considered options

- Refuse INT at a low PU11: it is 6.0 °C as delivered, so cooling would be
  blocked on every new unit.
- Set PU11 back when a request ends: more writes for the same effect.
- Compare with `hub.data`: PU11 is not polled (ADR-0017), and someone may have
  changed it on the unit.

## Consequences

- Good: each request runs at a setpoint that suits it, with few writes.
- Bad: after cooling, PU11 stays high. A dehumidify request that does not come
  from Home Assistant then dries little.
- Bad: an automation that alternates between drying and cooling writes the
  EEPROM at every change; a PU11 set by hand is overwritten by the next request.

## Confirmation

- Which value, and few writes: `tests/ha/test_evaporator_setpoint.py::test_pu11_is_written_before_the_request_and_only_on_a_change`, `tests/ha/test_evaporator_setpoint.py::test_cool_dry_cool_writes_once_each`, `tests/ha/test_evaporator_setpoint.py::test_heating_alone_needs_no_pu11_but_dehumidifying_does`, `tests/ha/test_evaporator_setpoint.py::test_without_forced_dehumidifying_int_alone_leaves_pu11`, `tests/ha/test_evaporator_setpoint.py::test_the_live_register_decides_not_the_last_read`, `tests/ha/test_evaporator_setpoint.py::test_nothing_but_a_request_writes_pu11`, `tests/ha/test_evaporator_setpoint.py::test_switch_off_never_writes_and_refuses_nothing`
- Failures and guards: `tests/ha/test_evaporator_setpoint.py::test_a_pu11_failure_does_not_stop_the_request`, `tests/ha/test_evaporator_setpoint.py::test_a_refused_request_writes_no_pu11`, `tests/ha/test_evaporator_scenarios.py::test_gate_closed_by_the_user_during_the_pu11_write`, `tests/ha/test_evaporator_setpoint.py::test_a_stored_setting_outside_the_range_is_not_written`
- Own stored state only: `tests/ha/test_restart.py::test_evaporator_settings_are_restored_only_from_their_own_state`
- Late read-back, restore order, overlapping modes: `tests/ha/test_evaporator_scenarios.py::test_late_pu11_is_written_once`, `tests/ha/test_evaporator_scenarios.py::test_automation_on_reload_finds_the_settings_restored`, `tests/ha/test_evaporator_scenarios.py::test_the_later_of_two_overlapping_modes_wins`
- Water check after a write: `tests/ha/test_failures.py::test_evaporator_judged_at_the_setpoint_a_request_wrote`
- The write rules it builds on: `tests/ha/test_headless.py::test_same_value_again_writes_nothing`, `tests/ha/test_headless.py::test_gate_refuses_requests_and_starts_nothing`, `tests/ha/test_restart.py::test_restart_leaves_a_running_unit_alone`

## More information

Origin: issue #101, approved by the owner on 2027-01-01. ADR-0010 and ADR-0034
still hold: PU11 is written with a user's request, and shows the read-back.
