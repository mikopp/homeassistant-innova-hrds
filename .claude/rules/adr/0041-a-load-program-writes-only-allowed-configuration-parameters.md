---
status: accepted
date: 2026-12-28
decision-makers: mikopp
topics: [modbus-writes]
paths:
  - "scripts/{hrds_load,hrds_parameters,hrds_registers}.py"
---

# ADR-0041: A load program writes only allowed configuration parameters

## Decision

- `scripts/hrds_load.py` MAY write a hand-picked set of parameters from a JSON
  file in the backup format. Everything ADR-0039 demands of `restore` MUST hold
  for it too: device check first, dry run by default, a confirmed firmware
  question, only differing registers, read-back.
- What it may write MUST be a list of what is allowed (`hrds_registers.loadable`:
  `LOAD_GROUPS` and `LOAD_EXTRA` without `LOAD_NEVER`), by parameter code. It
  MUST NOT include commands, passwords, serial settings, operational values
  (temperature and humidity setpoints and their offsets, schedule, holiday),
  the on/off, request and scheduler enables, season selection, hardware setup
  (input/output allocation, machine type, CAN, pressure ranges, refrigerant),
  or values the vendor fixed (PE27, PE28, PE29).
- Any other parameter of the vendor's files is plain configuration and SHOULD
  be allowed; what a particular list needs is no criterion.
- One entry that is not allowed, or a value outside `VENDOR_LIMITS`, MUST
  refuse the whole file before anything is written. No option MAY lift this.
- The file MUST name its firmware, and it MUST equal the unit's; `--yes` MUST
  NOT override that. Only when the unit's firmware cannot be read does the
  question decide.
- MUST save the old values of the parameters about to change to a new file
  before the first write, and write nothing if that fails.
- MUST share the client, checks and writes with `hrds_parameters.py`; MUST NOT
  be imported or called by the integration.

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
