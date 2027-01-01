# Background of ADR-0040: Register facts have one home, and every copy that remains is checked

The decision is in its [rules](../../../.claude/rules/adr/0040-register-facts-have-one-home-and-copies-are-checked.md) (ADR-0046).

## Context

Installer names existed four times and other names twice; 13 fallback names
in `const.py` had drifted, scales and ranges were missing on the page, and the
simulator reset the wrong alarms. Only "is the address documented" was checked.

## Considered options

- Scripts and simulator reading the page at run time: no second table, but
  programs then depend on the layout of a document. Rejected by the owner.
- The simulator using `registers.py`: a wrong address would be wrong on both
  sides of every test.
- The shared table in `scripts/`: HACS installs only the integration folder.
- Generating `const.py` or the page from the other: the page carries prose and
  sources, the code carries entity choices; a check is smaller.
- One child device per section, the only way to show the sections in Home
  Assistant (its device page has fixed panels): the owner chose one flat
  device; the codes in the names already sort by group.

## Consequences

- Good: a wrong address, scale or name fails lint, naming the place.
- Bad: a register change is two edits (page, `registers.py`), three if the
  simulator models it; an installer name is two (page, translation).

## Confirmation

- `tests/test_wiring.py::test_wiring_check`
- `tests/test_wiring.py::test_register_page_problems_are_found`

```sh
! grep -n '"NAME' custom_components/innova_hrds/const.py
! grep -nE '"(REG|FAKTOR)": [0-9]' custom_components/innova_hrds/const.py
! grep -rnE 'register_doc|open.*MODBUS_REGISTERS|read_registers\(' custom_components/innova_hrds/registers.py tests/sim scripts --include='*.py'
! grep -nE '^(from|import) .*(homeassistant|pymodbus)' custom_components/innova_hrds/registers.py
```

## More information

Extends ADR-0002 (entity table), ADR-0019 (simulator) and ADR-0027 (one home).
