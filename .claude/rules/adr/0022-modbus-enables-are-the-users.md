---
status: accepted
date: 2027-01-02
decision-makers: mikopp
topics: [requests, modbus-writes]
supersedes: [ADR-0003]
paths:
  - "custom_components/innova_hrds/hub_{checks,const,guards,state,writes}.py"
  - "custom_components/innova_hrds/{climate,switch}.py"
---

# ADR-0022: The Modbus enables are the user's

## Decision

- The integration MUST NOT write PH02 (1778, on/off), PH28 (1870, DEU) or
  PH27 (1869, INT; key `enable_integration_bms`) on its own: not at setup,
  not on a poll. They are ordinary switches on the setup device.
- A request register counts only while its enable is on. Derived state
  (climate mode, `int_effect`, guards) MUST use `hub.modbus_enabled`,
  `hub.request_active` and `hub.unit_running`, never the raw request.
- `check_write_allowed` MUST refuse a write to a request whose enable is
  off, with the message in `MODBUS_DISABLED_MESSAGES` naming the switch.
- Turning on an enable while its request is latched MUST pass the same
  checks as starting that request (gate, brine guard, season).
- Turning PH02 off while only the Modbus OFF holds the unit off
  (`_only_modbus_holds_off`) MUST pass the same checks as switching the unit
  on: the unit then starts.
- The enables are `PENDING_KEYS` (ADR-0024), so modes and checks follow a
  toggle at once.
- PG02 (1798) says whether the unit has INT at all; it MUST be shown
  read-only (`integration_available`), never written.
- Nothing is re-asserted after a power cycle: the unit keeps its settings.

## Why

Asserting the enables took the choice away from the user and switched running
display units off. The unit acts on a Modbus request only while its enable is
on; with it off the integration only observes that function, so it also works
as a pure monitor.

Background, before changing or contradicting this: `doc/adr/accepted/0022-modbus-enables-are-the-users.md`
