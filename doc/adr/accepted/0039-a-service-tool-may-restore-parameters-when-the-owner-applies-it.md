# Background of ADR-0039: A service tool outside the integration may restore parameters, only when the owner applies it

The decision is in its [rules](../../../.claude/rules/adr/0039-a-service-tool-may-restore-parameters-when-the-owner-applies-it.md) (ADR-0046).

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
