---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [climate, requests, fan]
paths:
  - "custom_components/innova_hrds/climate.py"
  - "custom_components/innova_hrds/hub_state.py"
---

# ADR-0025: The climate mode says what can make the unit act; the action says what it does

## Decision

- `hvac_mode` MUST be derived in this order (`_derive_mode`): unit not
  running → OFF; `hub.int_effect` cool/heat → COOL/HEAT; DEU active → DRY;
  `hub.auto_capable` → AUTO; `dehumidify_request` (1121) on from another
  source → DRY; else FAN_ONLY, labelled "Standby". OFF MUST only ever mean
  the unit is off, so the mode never contradicts `switch.unit_on_off`. A
  request that cannot act (PG02 off, enable off, winter INT on brine) MUST
  NOT decide the mode.
- Offered modes (`_modes_for`): AUTO only while `auto_capable`, else
  FAN_ONLY; no DRY without PH28; COOL in summer and HEAT in winter only with
  PG02 and PH27 (HEAT with `allow_winter_heating` or while a winter INT
  heats); without PH02 only the modes on the side of on/off the unit is on.
  The current mode is always listed.
- `hvac_action` MUST come from evidence, not from the request: HEATING only
  if `hub.is_heating` (heating INT, valve/pump on, no AL04, compressor off,
  water ≥ PC08); COOLING only if `hub.is_cooling` (cooling INT, compressor
  on, no AL03); else DRYING (compressor or 1121 on); else FAN (R unit, fan
  running, ADR-0028); else IDLE. The condenser valve (1124) MUST NOT be evidence (ADR-0015).
- Setting a mode MUST check every write (`check_write_allowed`) before the
  first, then write the requests before `unit_on_off`. OFF clears both
  requests and switches the unit off (offered only where PH02 allows it);
  if clearing fails it still switches off and re-raises the first error. AUTO and FAN_ONLY clear both
  requests and switch on; COOL sets INT and DEU, HEAT sets INT and clears
  DEU, DRY sets DEU and clears INT. `turn_on` = AUTO if `auto_capable` else FAN_ONLY; `turn_off` = OFF.
  `_usable` drops writes a disabled enable makes pointless.
- The climate entity MUST NOT show a fan: no `FAN_MODE` feature, no
  `fan_mode` / `fan_modes`, now or later, because the unit takes no
  fan-speed request over Modbus, so a fan mode could never be set
  (ADR-0034). FAN_ONLY is only Standby renamed and MUST NOT write any fan
  register. The FAN action stays: it reports what the unit does.
- Targets: humidity ← `humidity_setpoint` within PH29/PH30; temperature ←
  SEtC within PH07..PH08 in summer, SEtH within PH09..PH10 in winter (the
  unit's own clamps), inside 15–35 °C and 5–35 °C. The limits are configuration
  numbers on the main device, created with the setpoints (ADR-0011).

## Why

A headless unit with nothing requested was shown as Dry, and any winter INT as
Heating although only warm water heats. A refused Dry cleared a running Cool.

Background, before changing or contradicting this: `doc/adr/accepted/0025-climate-follows-what-the-unit-can-do-and-does.md`
