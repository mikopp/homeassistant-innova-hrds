---
status: accepted
date: 2026-12-27
decision-makers: mikopp
topics: [modbus-writes]
paths:
  - "scripts/{diagnose_hrds,hrds_load,hrds_parameters,hrds_registers}.py"
---

# ADR-0039: A service tool outside the integration may restore parameters, only when the owner applies it

## Decision

- `scripts/hrds_parameters.py` backs up and restores the unit's parameters
  over Modbus TCP. It is a standalone service tool: the integration's write
  rules (ADR-0010, ADR-0022, ADR-0023) do not govern it, and it MAY write any
  parameter the file holds, PH01, HA00 and the Modbus enables included,
  except as below.
- The integration MUST NOT import or call the tool or its shared module
  `scripts/hrds_registers.py`.
- `restore` MUST be a dry run by default. It MUST write only with `--apply`
  and after the owner confirmed that the values fit the unit's firmware;
  `--yes` MAY answer that question, anything but yes MUST write nothing.
- MUST verify the device with `identity.verify_device` before any backup or
  restore, and stop when it fails.
- MUST write only registers that differ from the unit's current value, read
  each back and report a mismatch.
- Command registers (`COMMAND_KEYS`: PH15, PH18, the holiday start, PT01 to
  PT11) MUST NOT be read into a backup or written; no option may change that.
- Passwords (`PASSWORD_KEYS`: PSd1 to PSd4, PSdM) MUST be saved or restored
  only with `--include-passwords`, and their values MUST NOT be printed.
- Serial settings (`SERIAL_KEYS`: PH11 to PH14) MUST be restored only with
  `--include-serial`, and last.
- A backup MUST be JSON; a `.map` file is written in addition only with
  `--map`.
- The mapping from key to register MUST come from the integration's
  `registers.py` (ADR-0040); MUST NOT add a second table.

## Context

A firmware update resets every parameter (`VENDOR_PARAMETERS.md`, "Firmware
updates"), and the only way back was the vendor's Parameters Manager over
USB. The integration must not do this: it never writes settings unasked. A
restore is the opposite, a one-off bulk write the owner starts. Command
registers act when written (factory reset, history reset, test mode), and
changing the serial settings cuts the connection.

## Considered options

- A restore in the integration: needs exceptions to its write rules, and puts
  a bulk write one click or automation away.
- `.map` as the only format: not well-formed XML and holds no firmware.

## Consequences

- Good: parameters come back after an update without the vendor's software;
  the integration's write rules stay as strict as they are.
- Bad: a wrong file can misconfigure the unit; the dry run's table and the
  firmware question are the guard, and `--yes` skips the question.

## Confirmation

- `tests/test_hrds_parameters.py::test_restore_is_a_dry_run_by_default`
- `tests/test_hrds_parameters.py::test_no_yes_to_the_firmware_question_writes_nothing`
- `tests/test_hrds_parameters.py::test_yes_option_answers_the_firmware_question`
- `tests/test_hrds_parameters.py::test_wrong_device_stops_before_any_backup_or_write`
- `tests/test_hrds_parameters.py::test_apply_writes_only_differing_registers_and_reads_them_back`
- `tests/test_hrds_parameters.py::test_command_registers_are_never_read_or_written`
- `tests/test_hrds_parameters.py::test_passwords_only_with_include_passwords_and_never_printed`
- `tests/test_hrds_parameters.py::test_serial_settings_only_with_include_serial_and_last`
- `tests/test_hrds_parameters.py::test_map_is_written_only_with_map`
- `tests/wiring_check.py` "parameter files resolve against the registers"
  (mapping, `COMMAND_KEYS`, `PASSWORD_KEYS`)

The integration does not use the tool:

```sh
! grep -rnE "hrds_parameters|hrds_registers|hrds_load" --include="*.py" custom_components/
```

## More information

Related: ADR-0009 (device check), ADR-0018 (read block size), ADR-0027 (one
home per topic).
