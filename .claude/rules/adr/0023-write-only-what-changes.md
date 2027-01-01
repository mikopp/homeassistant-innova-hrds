---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [modbus-writes]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/{climate,switch,number,select}.py"
  - "custom_components/innova_hrds/const.py"
---

# ADR-0023: Write only what changes (EEPROM)

## Decision

- MUST NOT add a periodic or unconditional write. The only automatic write
  is the conditional, capped headless sync of ADR-0010.
- `_write_registers` MUST read the register first and skip a write the unit
  already holds. The exception is a `PENDING_KEYS` request that is still
  pending: its read-back may lag the last command, so it is written.
- A restart, a reload or a power cycle of a unit that kept its settings
  MUST write nothing.
- SHOULD NOT toggle installer or I/O parameters (HC/HD/HA) per operating
  cycle from automations or code.

## Why

The unit keeps its parameters in EEPROM, which wears with every write, and no
write limit is documented. Once, every service call and every setup rewrote
registers that already held the value.

Background, before changing or contradicting this: `doc/adr/accepted/0023-write-only-what-changes.md`
