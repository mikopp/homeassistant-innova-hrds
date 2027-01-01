---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [entities, docs, tests]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/installer_params.py"
  - "custom_components/innova_hrds/registers.py"
  - "doc/references/MODBUS_REGISTERS*.md"
  - "tests/register_doc.py"
  - "tests/wiring_check.py"
  - "tests/sim/registers.py"
  - "scripts/{diagnose_hrds,hrds_load,hrds_parameters,hrds_registers}.py"
---

# ADR-0040: Register facts have one home, and every copy that remains is checked

## Decision

- `doc/references/MODBUS_REGISTERS.md` MUST be the home of a register's
  address, code, access, scale, range, values, meaning and section
  (with its sub page `MODBUS_REGISTERS_UNUSED.md` for those the HRDS+ does not use, ADR-0042);
  `translations/*.json` MUST be the only home of entity names (no `NAME` in
  `ENTITIES_DICT`, no name in an `INSTALLER_PARAMS` row or comment).
- `custom_components/innova_hrds/registers.py` MUST be the only Python table of
  registers (address, name, access, scale, sign, range, unit, names of raw
  values), complete and in the page's order. The integration and the service scripts
  (`scripts/diagnose_hrds.py`, `scripts/hrds_parameters.py`, later ones) MUST take registers from it by code
  or name and MUST NOT repeat an address. It MUST stay free of Home Assistant
  and pymodbus imports. Being in it does not make a register an entity.
- Programs MUST NOT read `MODBUS_REGISTERS.md` for their registers; only
  `tests/wiring_check.py` (through `tests/register_doc.py`) parses it, and
  MUST fail when `registers.py` differs from it.
- `tests/sim/registers.py` MUST keep its own addresses, each followed by its
  register name, compared with the page the same way (ADR-0019).
- `INSTALLER_PARAMS` MUST follow the page's order under comments naming its
  sections (`# --- §7.2 Fans (PF) ---`), and the entity reference MUST list
  the installer device by the same sections. In Home Assistant it stays one
  device.
- The meaning of an installer register MUST start with the English entity
  name without its code.
- The page MUST show hej.luft's HRDS+ range where there is one (footnote ¹, then
  the controller's), else the controller's (²). `VENDOR_LIMITS` MUST hold the
  first for installer rows, `registers.py` the controller's (backup, restore).
- Every link to a register, and every code written next to an address, in a
  document or a code comment MUST agree with the page. A new place that
  needs register facts MUST use `registers.py` or be added to `check_registers`.

## Why

Entity names existed in up to four copies, and 13 in `const.py` had drifted;
scales and ranges were missing on the page. Programs that read the page would
depend on a document's layout, and a simulator using `registers.py` would be
wrong wherever the integration is.

Background, before changing or contradicting this: `doc/adr/accepted/0040-register-facts-have-one-home-and-copies-are-checked.md`
