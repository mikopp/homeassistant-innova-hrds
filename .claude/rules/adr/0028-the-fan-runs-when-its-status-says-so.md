---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [fan, state]
paths:
  - "custom_components/innova_hrds/{const,climate,hub_readings}.py"
---

# ADR-0028: The fan runs when its status says so: On or the run-on Wait OFF

## Decision

- Whether the fan turns MUST come only from the unit's `SupplyFan_Status`
  (1119), through the single set `FAN_RUNNING_STATUSES = {"on",
  "wait_off"}` in `const.py`. No other code MUST judge it, and none MUST
  infer it from the output (639) or a threshold of ours.
- `binary_sensor.supply_fan_running` (`_compute_derived`), the airflow
  (`sensor.supply_fan_airflow`, ADR-0034) and the climate `hvac_action`
  *fan* MUST use it. Unknown status means unknown running and airflow
  (ADR-0005), never a guess.
- `binary_sensor.recirculation_active` stays damper open **and** status
  `on` (ADR-0033): during the run-on the damper is already closed.

## Why

Two places judged the fan by their own rules and disagreed in the Wait states.
In the handbook Wait ON is the delay before the fan starts and Wait OFF the
run-on; the tested unit's output read 40 % in Wait OFF. The status is the
unit's own word for on or off.

Background, before changing or contradicting this: `doc/adr/accepted/0028-the-fan-runs-when-its-status-says-so.md`
