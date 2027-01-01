# Background of ADR-0041: A load program writes only allowed configuration parameters

The decision is in its [rules](../../../.claude/rules/adr/0041-a-load-program-writes-only-allowed-configuration-parameters.md) (ADR-0046).

## Context

The vendor hands out short lists of values to change. `restore` can load a
partial file, but it is made for a unit's own full backup, so it writes
allocations and enables and skips what it does not write. A list typed by hand
is more likely wrong: hej.luft's table counts registers from 1, one higher than
the addresses here, and some values fit one firmware only (Pb01).

## Considered options

- `restore` for this too: works, but its limits fit a backup, not a typed list.
- A list of what is refused: a register added later would be writable unseen.
- Skipping entries that are not allowed: the owner would believe them written.

## Consequences

- Good: a wrong list cannot switch the unit, reset it or change its wiring.
- Bad: allocations and enables need `restore`, the display or the integration.

## Confirmation

- `tests/test_hrds_load.py::test_dry_run_by_default`
- `tests/test_hrds_load.py::test_apply_writes_only_what_differs`
- `tests/test_hrds_load.py::test_one_forbidden_entry_refuses_the_file`
- `tests/test_hrds_load.py::test_value_outside_the_vendor_limits_is_refused`
- `tests/test_hrds_load.py::test_other_or_missing_firmware_is_refused`
- `tests/test_hrds_load.py::test_undo_file_is_saved_first_and_restores`
- `tests/test_hrds_load.py::test_no_undo_file_no_write`
- `tests/test_hrds_registers.py::test_loadable_parameters`

```sh
! grep -rn "hrds_load" --include="*.py" custom_components/
```

## More information

Related: ADR-0039 (restore), ADR-0009 (device check), ADR-0040 (registers).
