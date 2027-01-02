---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [entities]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/entity_common.py"
  - "custom_components/innova_hrds/{sensor,binary_sensor,switch,number,select,button}.py"
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub_readings.py"
---

# ADR-0002: One register table drives every entity

## Decision

- MUST declare every Modbus-backed entity once, in `ENTITIES_DICT`
  (`const.py`). `init()` classifies the entries into the typed dicts
  (`SENSOR_TYPES`, `BINARY_TYPES`, ...); platform modules MUST build their
  entities from those dicts via `setup_platform_from_types()` and MUST NOT
  keep register lists of their own.
- MUST use the Modbus manual's `Addr DEC` (the PDU address) as `REG`;
  MUST NOT subtract 1.
- MUST use only `C_REG_TYPE_INPUT_REGISTERS` (FC 04) and
  `C_REG_TYPE_HOLDING_REGISTERS` (FC 03/06/16): the unit has no coils or
  discrete inputs, even 0/1 flags are analog registers.
- The composite climate entity is declared in `init()`
  (`CLIMATE_TYPES`); values not backed by a register go in
  `COMPUTED_SENSORS` / `COMPUTED_BINARY_SENSORS` and are written by the hub
  in `_compute_derived()`.
- A new platform MUST have both a module and an entry in `PLATFORMS`.
- Every `REG` MUST have a row in `doc/references/MODBUS_REGISTERS.md` and
  every key `en` and `de` translations.
- Per-entry state MUST live in `entry.runtime_data`, never in `hass.data`.

## Why

One table keeps the platforms generic. A `select` platform declared without its
module created no entities at all, and a hub stored under the user-chosen name
let two entries overwrite each other.

Background, before changing or contradicting this: `doc/adr/accepted/0002-one-register-table-drives-every-entity.md`
