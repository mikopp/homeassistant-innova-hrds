---
status: accepted
date: 2027-01-02
decision-makers: mikopp
topics: [docs, entities]
paths:
  - "doc/*.md"
  - "doc/references/*.md"
  - "plans/*.md"
  - "README.md"
  - "README.de.md"
  - "CHANGELOG.md"
  - "tests/register_doc.py"
  - "tests/wiring_check.py"
---

# ADR-0048: Documents name a register by its full name, as a link

## Decision

- Every register MUST have exactly one full name, unique, in its row of
  `MODBUS_REGISTERS.md` or its sub page (`Register.full_name` in
  `tests/register_doc.py`): the Modbus manual's name without spelling variants
  ("(also …)"). For a parameter it MUST start with the code:
  `PH02_Enable_OnOffByBMS`. The low word of a 32-bit value stands for the value
  and loses "(Low)".
- Where the manual gives only a code, or a name without the code in front (inputs
  and outputs), the row MUST have our name: the code, then the manual's name or the
  handbook's term (`HA01_AI1_Allocation`). Rows do not mark it; the start of
  `MODBUS_REGISTERS.md` MUST say which codes have such names.
- `registers.py`, entity keys, unique ids, parameter files and scripts MUST keep
  the manual's names; the full name is for documents and texts.
- A document MUST name a register as a link with the full name as its text, to
  the anchor of the code, else of the address:
  `[Status_OnOff_byBMS](…#reg-1105)`. It MUST NOT use an address, and a name or
  code MUST NOT stand without a link.
- After the full name, the code alone (linked) MAY be used in the same
  paragraph, list item or table row. A register without a code has no short form.
- A range of parameters MUST give both ends as the linked code alone, with spaces so
  that it can wrap: `[PH07](#ph07) – [PH08](#ph08)`; what lies between is not listed,
  and this does not count as the full name for what follows. Without a code the names
  stay, and the address map (§9) has full names. Value lists (`0=Off`) need no links.
- In a register row of the register pages only the cells that define it
  (address, name, access, scale) are exempt. In the meaning every other register
  MUST be a link; the row's own needs none and MUST NOT start the meaning.
- In the range column of a register row a parameter MUST be its linked code alone.
- In a table whose first column is `Address` (the list of hej.luft's values in
  `VENDOR_PARAMETERS.md`) the linked address names the register: the row need not
  give the full name, and a linked code may stand alone.
- Exempt: code blocks, entity names (ADR-0047), ranges of plain addresses,
  ADRs, `CLAUDE.md`, code comments and released CHANGELOG sections.
- A diagram cannot link: it MUST say in plain words what each thing is, with the
  code second ("start speed PE28"), and what a condition does ("ignored while
  PH02 = 0"). It MUST NOT show an address, and a register without a code goes by its
  name. Text MUST fit its box in a wide font too (check with Verdana).
- Below a diagram with registers a paragraph "In the picture: …" MUST link each of
  them by its full name and say what it is.
- What is about an entity MUST name the entity, not the register (ADR-0047).
- `naming_problems` (`tests/wiring_check.py`) MUST fail on a wrong or missing
  name, a name without a link, an address as link text, a link to another
  anchor, and an address that stands for a register; `diagram_problems` on a register
  in a diagram that the paragraph below it does not link, or the reverse.

## Why

A reference was a code, an address or a name, linked or not. PH02, which only
permits on/off over Modbus, stood as a link beside the unlinked request
`Status_OnOff_byBMS`, and readers took PH02 for the request.

Background, before changing or contradicting this: `doc/adr/accepted/0048-documents-name-a-register-by-its-full-name.md`
