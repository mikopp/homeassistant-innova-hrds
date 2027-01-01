---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [entities, docs, config]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/installer_params.py"
  - "doc/references/MODBUS_REGISTERS*.md"
  - "custom_components/innova_hrds/__init__.py"
---

# ADR-0042: Registers the HRDS+ does not use are documented apart and are no entities

## Decision

- A register the HRDS+ does not use MUST have its row in
  `doc/references/MODBUS_REGISTERS_UNUSED.md`, under the section number it would
  have in `MODBUS_REGISTERS.md`, and its reason in that page's first table.
- Unused are the parameters greyed out in the handbook's list (HB 5.3), the live
  values of the same missing hardware, and those the vendor names as unused. A
  greyed-out parameter MUST stay on the main page if a used function, an optional
  probe or contact, or the integration depends on it; the main page's §3 lists
  these with the reason.
- An entity MUST NOT use a register of the sub page. A greyed-out parameter that
  stays MUST be disabled by default if it is an installer row.
- An entity dropped for this reason MUST be removed from the registry at setup
  (`async_setup_entry` does it for every `inst_` key without a row, and for
  `air_quality`, `supply_temperature`, `exhaust_temperature`, `outdoor_temperature`
  and `enable_free_cooling`). The same holds for `machine_type` (PG01): the register
  is used, but the handbook greys out its only other value.
- `registers.py` MUST keep the unused registers, last in their section: backup,
  restore, load and the diagnostic script cover them (ADR-0039, ADR-0041).

## Why

The controller is a general one. The vendor asked that parameters the HRDS+
does not use are not open to every user, and sensors for parts it lacks could
only show unknown.

Background, before changing or contradicting this: `doc/adr/accepted/0042-registers-the-hrds-does-not-use-are-documented-apart-and-are-no-entities.md`
