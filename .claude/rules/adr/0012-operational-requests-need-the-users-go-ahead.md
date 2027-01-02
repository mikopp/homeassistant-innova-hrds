---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [requests]
paths:
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_{const,guards,writes}.py"
  - "custom_components/innova_hrds/{switch,climate}.py"
---

# ADR-0012: Operational requests need the user's go-ahead

## Decision

- A non-zero write to an `OPERATIONAL_KEYS` register (unit on/off,
  dehumidify, integration request) MUST be refused until
  `switch.allow_operational_requests` (`hub.operation_allowed`) is on. The
  gate never refuses switching something off (a disabled Modbus enable
  still can, ADR-0022).
- The gate MUST default to off. It is a `RestoreEntity` and MUST restore
  only a state stored with its own unique id (a re-added entry reuses the
  entity id); a state without an owner closes the gate once.
- Every request MUST go through `write_entity_value` → `check_write_allowed`
  (Modbus enables, request guards, gate). MUST NOT add a request path that
  skips it. A change that writes several registers MUST check every write
  before the first (ADR-0025).

## Why

After install the unit's setup is unknown. A request before the user has
reviewed it can start a compressor on a misconfigured installation.

Background, before changing or contradicting this: `doc/adr/accepted/0012-operational-requests-need-the-users-go-ahead.md`
