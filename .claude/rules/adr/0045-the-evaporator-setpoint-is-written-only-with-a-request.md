---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [modbus-writes, requests]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_writes.py"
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

## Why

One setpoint serves both requests, but the vendor suggests a low one for drying
and a higher one for cooling. Each write wears the EEPROM, so it is the user's
choice and happens only when the need changes.

Background, before changing or contradicting this: `doc/adr/accepted/0045-the-evaporator-setpoint-is-written-only-with-a-request.md`
