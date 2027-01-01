---
status: accepted
date: 2026-10-19
decision-makers: mikopp
topics: [water]
paths:
  - "custom_components/innova_hrds/hub_{checks,state}.py"
  - "custom_components/innova_hrds/installer_params.py"
---

# ADR-0015: The unit runs its water circuit; the integration only watches

## Decision

- The water valve / pump output (1126, relay K5) and the condenser valve
  (1124, K4) MUST stay read-only diagnostics. The integration MUST NOT drive
  them, and MUST NOT write test-mode (PT) parameters to override them.
- Water problems MUST be reported (`sensor.water_check` from
  `_compute_water_issues`, setup issue `water_pump_output_not_configured`),
  never acted on. Temperature limits are judged only while water circulates, and PC07
  and PU08 only in summer, where the unit applies them.
- 1124 MUST NOT be used as evidence of what the unit does until its meaning
  is verified on hardware.

## Why

The unit sequences valve, pump and compressor itself; an override from outside
could run the compressor without water flow.

Background, before changing or contradicting this: `doc/adr/accepted/0015-the-unit-runs-its-water-circuit.md`
