---
status: accepted
date: 2026-10-23
decision-makers: mikopp
topics: [modbus-writes, state]
paths:
  - "custom_components/innova_hrds/hub_writes.py"
  - "custom_components/innova_hrds/entity_common.py"
  - "custom_components/innova_hrds/{switch,number,select,climate}.py"
---

# ADR-0006: A write takes or raises, and state is the unit's read-back

## Decision

- Every write MUST go through `hub.write_entity_value()` (entities via
  `setter_function_callback`). The only other write is the headless sync of
  ADR-0010, in `_sync_required_settings_locked`.
- `write_entity_value` MUST raise `HomeAssistantError` when the unit does not
  acknowledge a write, and `ServiceValidationError` for a read-only register
  or a refused request. A refused write MUST NOT look like success.
- After a write the hub MUST schedule the debounced refresh
  (`async_schedule_refresh`), or for an installer register read back just
  that register (ADR-0017); never an immediate full poll.
- Entity state MUST come from the read-back. Entities MUST NOT set
  optimistic state; the only exception is the pending request command of
  ADR-0024.

## Why

A rejected write once looked like success. An immediate poll after a write read
the value from before it. The unit does not always take a value as sent, so an
optimistic state would show numbers it never took.

Background, before changing or contradicting this: `doc/adr/accepted/0006-a-write-takes-or-raises-and-state-is-the-read-back.md`
