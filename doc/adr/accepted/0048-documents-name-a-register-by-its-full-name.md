# Background of ADR-0048: Documents name a register by its full name, as a link

The decision is in its [rules](../../../.claude/rules/adr/0048-documents-name-a-register-by-its-full-name.md) (ADR-0046).

## Context

Only parameters have a code, so the old rule (code, else address, name in code
font) gave three styles on one page. The owner asked for one on PR #170. Of 496
registers 44 had no usable name: 41 with a bare code (HA01), three with the code
behind it (`T/H Probe Source` (HA00), HB03, HB04). The manual itself names HA02
`HA02_AI2_Allocation`; our names follow that pattern.

## Considered options

- The full name at every mention: a sentence with three PF12 becomes unreadable,
  and the name was given a few words before.
- Full names in a range: two of them without a break are hard to read and made the
  range column wider than the screen. What is limited stands beside the range.
- The full name only once per page: readers arrive by a link in the middle.
- Name plus address: the address is in the row the link opens.
- Full names in the diagrams: they ran out of their boxes and hid the plain words.
- A mark at each of our names ("here"): noise in 44 rows, and nobody needs it there.
- Our names in `registers.py`: its names are the manual's, and backups and
  `.map` keys are resolved with them.

## Consequences

- Good: a reader sees what a register is without following the link; PH02 and
  the request can no longer be confused.
- Bad: lines and table cells get longer. A search for an address finds only the
  register pages and `VENDOR_PARAMETERS.md`.
- Good: the vendor's list stays readable: its second column is the description
  from his parameter files, and the full name beside it would repeat it.
- Bad: the check cannot tell whether a sentence is about an entity.

## Confirmation

- `tests/test_wiring.py::test_naming_problems_are_found`
- `tests/test_wiring.py::test_naming_problems_in_a_register_row_are_found`
- `tests/test_wiring.py::test_naming_that_follows_the_rule_has_no_problem`
- `tests/test_wiring.py::test_diagram_problems_are_found`
- `tests/test_wiring.py::test_wiring_check`

## More information

Adds to ADR-0040 (the page is the home of register facts) and ADR-0027. How to
refer to a register: the start of `MODBUS_REGISTERS.md`.
