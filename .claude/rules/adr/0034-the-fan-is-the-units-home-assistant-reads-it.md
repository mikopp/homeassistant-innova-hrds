---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [fan, climate, state, config, modbus-writes]
supersedes: [ADR-0008]
paths:
  - "custom_components/innova_hrds/climate.py"
  - "custom_components/innova_hrds/config_flow.py"
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub_{const,readings}.py"
  - "custom_components/innova_hrds/const.py"
  - "tests/sim/device.py"
---

# ADR-0034: The fan is the unit's; Home Assistant shows it and sets only the band

## Decision

- MUST NOT create a `fan` entity: Modbus can neither switch the fan nor set
  its speed. The fan is shown by `binary_sensor.supply_fan_running`
  (ADR-0028) and the status, output (639), PM20, rpm and airflow sensors.
  The climate entity MUST NOT offer `FAN_MODE`.
- MUST NOT write `PM20_SupplyFan_Manual` (1614) from any path.
  `fan_manual_speed` MUST be a read-only sensor (`RW: 0`), not in
  `OPERATIONAL_KEYS`. Setup removes the old fan entity and PM20 number.
- The band registers (PF28/PF10 dehumidify, PF27/PF09 cooling, PF07) MUST
  stay ordinary `number` entities, written only when the user sets them;
  MUST NOT be written per cycle or by a control loop (ADR-0023).
- MUST NOT add a config option that shadows a device register. Options hold
  only what no register holds: connection settings, installation facts
  (model, `airflow_max_m3h`, `has_display`, `water_circuit`, the brine
  sensor) and the integration's own policies.
- `sensor.supply_fan_airflow` MUST be `output% / 100 × airflow_max_m3h`
  while the fan runs (ADR-0028), else 0; unknown when either is unknown.
- On a unit without the R option (`hub.has_fan` false) the `FAN_KEYS`
  entities MUST NOT be created.
- The simulator MUST model the observed fan: the unit owns PM20, clamps it
  into the active band and drives the output at it; a PM20 write is
  acknowledged and not kept, one outside the band answers exception 04.

## Why

The unit sets PM20 itself: a write inside the band was acknowledged but not
kept, one below it refused. Even a read-only `fan` entity is a control to
dashboards and voice assistants. Setting speed through the band costs two
EEPROM writes per change, lost when the request ends.

Background, before changing or contradicting this: `doc/adr/accepted/0034-the-fan-is-the-units-home-assistant-reads-it.md`
