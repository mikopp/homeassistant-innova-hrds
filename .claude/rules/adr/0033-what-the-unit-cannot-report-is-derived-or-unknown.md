---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [state, entities, fan]
paths:
  - "custom_components/innova_hrds/hub_readings.py"
  - "custom_components/innova_hrds/const.py"
---

# ADR-0033: What the unit cannot report is derived or unknown, never a stand-in register

## Decision

- An entity whose register nothing on this installation feeds MUST read
  unknown (`None` in `hub.data`), not the register's value. The hub decides
  it once from the primed read-back in `update_hidden_keys` and applies it in
  `_blank_unfed_readings`, called from `_compute_derived` and at the end of
  `update_hidden_keys`.
- `supply_fan_rpm` (1117) MUST be unknown unless an input is allocated to the
  fan tachometer (`TACHOMETER_INPUT_CODES` 45/46 on one of
  `TACHOMETER_ALLOCATION_KEYS`: HA01, HA04–HA07, HB01, HB02).
  These are read at setup as `INSTALLER_LOGIC_KEYS` (ADR-0017), never
  polled. An allocation that was not read MUST count as a possible
  tachometer.
- `temp_probe_ok` / `humidity_probe_ok` MUST be unknown while
  `show_temperature_target` / `show_humidity_target` is false (no display,
  no room probe allocated; ADR-0011): AL28/AL34 have nothing to check.
- `recirculation_active` MUST be a `COMPUTED_BINARY_SENSORS` entry: on while
  the damper output (1134) is `on` and `supply_fan_status` (1119) is `on`,
  unknown while either is unknown, else off. `FanIntegration_Request`
  (1112) MUST NOT be presented as recirculation; it is
  `fan_integration_request` (diagnostic).
- The simulator MUST model 1117 as 0 without a tachometer allocation and
  MUST NOT drive 1112 from a request (ADR-0019).

## Why

On the tested unit the fan speed read 0 with the fan running, 1112 stayed 0
with the damper open and the fan running, and the probe sensors read OK without
a probe. A user would read each as a fact about the unit.

Background, before changing or contradicting this: `doc/adr/accepted/0033-what-the-unit-cannot-report-is-derived-or-unknown.md`
