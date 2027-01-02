---
status: accepted
date: 2026-10-21
decision-makers: mikopp
topics: [requests, water, season]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/{const,hub}.py"
  - "custom_components/innova_hrds/hub_{checks,const,guards,polling,readings,state}.py"
  - "custom_components/innova_hrds/{config_flow,binary_sensor,climate}.py"
---

# ADR-0014: On brine nothing heats, and a guard gates every start

## Decision

- With `water_circuit = brine`, winter INT MUST always be refused and
  `allow_winter_heating` is forced off; the flows MUST refuse the two
  together (`winter_heating_on_brine`).
- On brine without a passing guard, these MUST be refused: winter DEU,
  switching the unit on in winter when it would dehumidify by itself (room
  probe logic, PU02) or on a digital-input request (1121 on, neither of
  ours), and a season change to winter in that state.
- The brine guard (options `brine_temperature_entity`,
  `brine_min_temperature`, default 8 °C), when configured, MUST pass for
  every start in every season: DEU/INT on, unit on with a request latched or
  with `auto_capable`, and enabling an enable whose request is latched. It
  passes when the sensor reads ≥ minimum (converted to °C) and its
  `last_reported` is within `BRINE_GUARD_MAX_AGE_HOURS` (24 h); unavailable,
  non-numeric or non-temperature readings block.
- The guard MUST only gate starts; it MUST NOT stop a running request.
- `update_brine_guard()` runs on the event loop before each poll, on the
  sensor's state events and inside `_check_request_allowed`.
- Once options exist they override data for these keys as a whole, so
  clearing the sensor sticks.
- `binary_sensor.brine_temperature_guard` (problem class, always available)
  is hidden when no sensor is set; clearing the sensor removes the entity.

## Why

A brine circuit cannot heat, and cold brine can freeze the unit's water coil.
The 8 °C default is above the unit's frost alarm (3 °C) and below PU08 (10 °C),
so early-summer brine can still cool passively. Only starts are gated, so a
sensor hiccup never cuts a running cycle.

Background, before changing or contradicting this: `doc/adr/accepted/0014-brine-guard-gates-starts-and-brine-never-heats.md`
