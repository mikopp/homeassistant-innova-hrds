---
status: accepted
date: 2026-12-28
decision-makers: mikopp
topics: [modbus-writes]
paths:
  - "scripts/{hrds_load,hrds_parameters,hrds_registers}.py"
  - "custom_components/innova_hrds/installer_params.py"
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

## Why

A list typed by hand is more likely wrong: the vendor's table counts registers
one higher than the addresses here, and some values fit one firmware only. If a
refused entry were only skipped, the owner would believe it written.

Background, before changing or contradicting this: `doc/adr/accepted/0041-a-load-program-writes-only-allowed-configuration-parameters.md`
