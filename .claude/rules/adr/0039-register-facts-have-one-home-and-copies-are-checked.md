---
status: accepted
date: 2026-12-27
decision-makers: mikopp
topics: [entities, docs, tests]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/installer_params.py"
  - "doc/references/MODBUS_REGISTERS.md"
  - "tests/register_doc.py"
  - "tests/wiring_check.py"
  - "tests/sim/registers.py"
  - "tests/diagnose_hrds.py"
---

# ADR-0039: Register facts have one home, and every copy that remains is checked

## Decision

- `doc/references/MODBUS_REGISTERS.md` MUST be the home of a register's
  address, code, access, scale, range, values, meaning and section;
  `translations/*.json` MUST be the only home of entity names (no `NAME` in
  `ENTITIES_DICT`, no name in an `INSTALLER_PARAMS` row or comment).
- Repository code that is not shipped (`tests/sim/registers.py`,
  `tests/diagnose_hrds.py`) MUST look addresses up through
  `tests/register_doc.py` by code or register name and MUST NOT repeat them.
- The shipped integration cannot read the page, so `const.py` and
  `installer_params.py` hold addresses, scales and ranges.
  `tests/wiring_check.py` (`check_registers`) MUST fail when they differ from
  the page.
- `INSTALLER_PARAMS` MUST follow the page's order under comments naming its
  sections (`# --- §7.2 Fans (PF) ---`), and the entity reference MUST list
  the installer device by the same sections. In Home Assistant it stays one
  device.
- The meaning of an installer register MUST start with the English entity
  name without its code. A range narrower than the page's MUST be that row's
  "vendor advice: X to Y".
- Every link to a register, and every code written next to an address, in a
  document or a code comment MUST agree with the page. A new place that
  needs register facts MUST look them up or be added to `check_registers`.

## Context

Installer names existed four times and other names twice; 13 fallback names
in `const.py` had drifted from what Home Assistant shows, scales and ranges
were missing on the page, and the simulator reset the wrong alarms
(779 to 794 do not follow the alarm numbers). Only "is the address
documented" was checked.

## Considered options

- Generating `const.py` or the page from the other: the page carries prose and
  sources, the code carries entity choices; a check is smaller.
- One child device per section, the only way to show the sections in Home
  Assistant (its device page has fixed panels): the owner chose one flat
  device; the codes in the names already sort by group.
- Comparing every entity description with the page: outside the installer menu
  the entity reference explains an entity to a user, the page a register.

## Consequences

- Good: a wrong address, scale or name fails lint, naming the place.
- Bad: a wording change of an installer name is two edits (page, translation).

## Confirmation

- `tests/test_wiring.py::test_wiring_check`
- `tests/test_wiring.py::test_register_page_problems_are_found`

```sh
! grep -n '"NAME' custom_components/innova_hrds/const.py
! grep -nE '= [0-9]{4}\b' tests/sim/registers.py
```

## More information

Extends ADR-0002 (the entity table), ADR-0019 (the simulator reads the page,
not the integration) and ADR-0027 (one home per topic).
