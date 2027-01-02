---
status: accepted
date: 2026-12-26
decision-makers: mikopp
topics: [requests, state]
paths:
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_{const,polling,state,writes}.py"
  - "custom_components/innova_hrds/switch.py"
---

# ADR-0024: Request switches show the command until the unit confirms it

## Decision

- For `PENDING_KEYS` (unit on/off, dehumidify, integration request and the
  three Modbus enables) the hub MUST keep the commanded value in `hub.data`
  after a write (`_pending`), and keep showing it over polls that read the
  old value.
- It MUST re-read only the pending registers at `PENDING_RECHECK_SECONDS`
  (3, 6, 12, 25 s; `_async_verify_pending`, never a full cycle), drop the
  entry as soon as the read-back agrees, and after the last re-read let the
  unit's value stand and log a warning.
- Fan and climate MUST NOT be pending: they report what the unit does
  (ADR-0006, ADR-0034).
- Unload MUST cancel the pending re-reads.

## Why

The real unit confirms a request late: OFF read back as ON for several polls,
and the switch flicked back.

Background, before changing or contradicting this: `doc/adr/accepted/0024-request-switches-show-the-command-until-confirmed.md`
