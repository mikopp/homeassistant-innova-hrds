---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [entities, docs, config]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/installer_params.py"
  - "doc/references/MODBUS_REGISTERS*.md"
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

## Context

The controller is a general one. The vendor asked that parameters the HRDS+ does
not use are not open to every user ([V#203] in `UNIT_BEHAVIOUR.md`). 130 of the 237
installer rows were greyed out, 42 of them enabled by default. Of the 151 greyed-out
parameters 21 turned out to matter (PH19 is the size code, PF07 and PF08
limit PF26). The air quality reading (506) belongs to units with an
extract fan ([V#202]); its sensor on the main device could only show unknown. So could
*Supply air temperature* (503) and *Exhaust air temperature* (502): the handbook describes
no such probes for the HRDS+ (HB 6.7). The outdoor temperature (500) only serves free
cooling (PG03), which needs an air bypass the HRDS+ does not have; the handbook marks it
"N/A" (HB 5.2.4).

## Considered options

- Keep the rows disabled by default: still one click from a write.
- Drop every greyed-out parameter: loses the 21 above.
- Drop the registers from the documentation: backups and dumps contain them.

## Consequences

- Good: the installer device holds only what matters, about half as many registers
  are read at setup.
- Bad: hardware added to free inputs (a flow switch) is set up at the display only.

## Confirmation

- `tests/test_wiring.py::test_wiring_check` ("no entity uses a register the HRDS+
  does not use")
- `tests/ha/test_installer.py::test_entities_of_unused_parameters_are_removed`
- `tests/ha/test_installer.py::test_greyed_out_rows_that_stay_are_disabled_by_default`

## More information

Extends ADR-0017 and ADR-0040.
