# Load a subset of parameters: implementation plan

A second service program, `scripts/hrds_load.py`, sets a hand-picked list of
configuration parameters in one go, from a JSON file in the format of
`scripts/hrds_parameters.py`. It accepts only plain configuration values and is
stricter than `restore`. First use: hej.luft's 14 values for the HRDS+ 30 on
firmware 9.2.

## Status

2026-12-28: not started; no code, no ADR. Waiting for the owner's approval and
the decisions below.

What exists already: `restore` accepts a JSON file with only some parameters.
The 14-value file was run through it against the simulator seeded with the
reference unit's factory dump: 13 of 14 differed (Pb01 is already 30 s), all 13
were written and read back, and a second run found nothing to write. The new
program is therefore about safety and convenience, not a missing function.

Decisions for the owner:

1. **The refused list** (Behaviour, point 3). Recommended: also refuse the
   input/output allocation, the machine type and the enables. `restore` writes
   all of these.
2. **The start-delay test of
   [#95](https://github.com/mikopp/homeassistant-innova-hrds/issues/95)** wants
   PE04 and PS01 unchanged until it is done, and needs summer. Recommended:
   load the other 12 now and these two after the test.

## Behaviour

```
python3 scripts/hrds_load.py <gateway-ip> values.json            # dry run
python3 scripts/hrds_load.py <gateway-ip> values.json --apply
```

1. **File.** The same JSON format and version as a backup; `parameters` holds
   only what is to change. An optional `device.model` ("HRDS+ 30") and
   `comment` are shown; `restore` ignores them. No `.map` files: they always
   hold the full set.
2. **Same rules as `restore`** (ADR-0039): device check first, dry run by
   default, firmware question before writing, only differing registers written,
   each read back, key and register number must agree, ranges checked. The
   agreement check matters here: hej.luft's table counts registers from 1, so
   its numbers are one higher than ours, and typed in as they stand they would
   hit the neighbouring parameter.
3. **Stricter than `restore`.** One forbidden entry refuses the whole file
   before anything is written; no option lifts this:

   | Refused | Parameters |
   |---|---|
   | Commands | `COMMAND_KEYS`: factory and history reset, holiday start, test mode |
   | Passwords, serial settings | `PASSWORD_KEYS`, `SERIAL_KEYS` |
   | Read-only registers | operating mode in effect (1583) |
   | Operational values | setpoints and their offsets (SEtC, SEtH, PU01, SCC to SDH), fan speeds per mode (FSC to FRN), time slots, holiday settings, PH03, PH04 |
   | On/off and request enables | PH01, PH02, PH27, PH28 |
   | Season selection | PC05, PC06 (HB04 is under allocation) |
   | Allocation and machine type | HA, HB, HC, HCF, HD, PG |
   | Anything else not allowed below | PM (hour counters and limits), CAN settings, display settings, … |
   | Fixed by the vendor | PE27, PE28, PE29 (`UNIT_BEHAVIOUR.md` §10) |

   In code it is a list of what is **allowed**: the groups PF, PE, Pb, PS, PU,
   PA, PC and Pr without the parameters above, and PH19. Anything new is
   refused until someone allows it. A value outside the vendor's advised
   range (`VENDOR_LIMITS`) is refused too.
4. **Firmware must match.** A file without a firmware, or for another one than
   the unit reports, is refused; `--yes` does not help. If the gateway cannot
   report the firmware, the question decides. Reason: Pb01 differs between 9.2
   and 9.3.
5. **Undo file.** Before the first write, `--apply` saves the old values of
   the parameters about to change as `HRDS_undo_<date>_<time>.json`, same
   format, so loading that file puts them back. No undo file, no writes.

Not in scope: writing from Home Assistant, a `.map` input, generating a file.

## Design

* `hrds_load.py` imports `hrds_parameters` and reuses `Catalogue`, `Link`,
  `parse_json`, `check_settings`, `check_device`, `print_differences`,
  `confirmed`, `render_json`, `write_new` and `Restore`. The second half of
  `restore()` (read, compare, ask, write, report) becomes a function both call,
  with a hook before the first write for the undo file. `restore` behaves as
  before; its tests must pass unchanged.
* The allowed list lives in `scripts/hrds_registers.py` next to the other key
  lists, by code, never by address (ADR-0040).

## ADRs

* **ADR-0039** covers only `hrds_parameters.py` and lets it write enables.
  Nothing here contradicts it, but a second program that writes is a new
  decision: a new ADR ("a load program writes only allowed configuration
  parameters") that names ADR-0039 as related. ADR-0039's check that the
  integration imports none of the scripts is extended to `hrds_load`.
* **ADR-0040**: registers by code from `registers.py`; the stored JSON file is a
  copy of register facts, so the wiring check covers it.
* **ADR-0019**: tests run the real program and client against `tests/sim`.
* **ADR-0027**: the values' home stays `VENDOR_PARAMETERS.md`.

## The value file

`doc/references/parameter-files/fw9.2/HRDS+30_vendor_values_FW9.2.json`, from
hej.luft's table "agreed on February 25, 2026":

| Parameter | Value | Reference unit as shipped |
|---|---|---|
| PF01 | 10 s | 60 s |
| PF03 | 0 s | 30 s |
| PE04 | 120 s | 180 s |
| PE07, PE22 | 55 % | 50 % |
| Pb01 | 30 s | 30 s |
| Pb02 | 60 s | 360 s |
| PS01 | 20 s | 90 s |
| PA11 | 3 | 5 |
| PA16 | 600 s | 900 s |
| PH19 | 16 | 15 |
| Pb08 | 99 min | 60 min |
| PU12 | 1.0 °C | 1.5 °C |
| PE32 | 255 min | 90 min |

All 14 equal the stored `HRDS+30_noDisplay_FW9.2.map`. hej.luft says size codes
15 and 16 mean the same model and that PH19 should be 16.

## Homes to update

`VENDOR_PARAMETERS.md` (the JSON file, the 1-based numbering of hej.luft's
table, PH19 15 = 16 [VC]), `doc/parameter-backup.md` (a section "Load a few
values"), `CLAUDE.md` (code map, invariant, test command), `tests/CLAUDE.md`,
`.github/workflows/tests.yaml`, CHANGELOG, the new ADR.

## Steps

1. [TODO] New ADR via `/adr new`. Depends on approval and decision 1.
2. [TODO] Split `restore()` in `hrds_parameters.py` into the shared function;
   existing tests unchanged. Depends on 1.
3. [TODO] Allowed list in `hrds_registers.py`; the wiring check reports any
   key of the vendor's files that is neither allowed nor refused. Depends on 1.
4. [TODO] `scripts/hrds_load.py`. Depends on 2 and 3.
5. [TODO] Add the value file; the wiring check compares each entry's register,
   raw value and text with the `.map` of the same size and firmware. Depends
   on 3.
6. [TODO] `tests/test_hrds_load.py` against the simulator: dry run writes
   nothing; apply writes only the differing values; every refused group, one
   case each, writes nothing even when mixed with good entries; a 1-based
   register number is refused; firmware mismatch or missing is refused also
   with `--yes`; the undo file is saved first and loading it restores the old
   values; no undo file, no write. Depends on 4 and 5.
7. [TODO] Documents and CHANGELOG as listed above. Depends on 4 and 5.
8. [TODO] Hardware, owner: backup, dry run, then `--apply` on the reference
   unit (all 14, or 12 per decision 2). Settles the `todo.md` items
   "Reference unit parameter set" and "`restore --apply` on a real unit" (same
   write code), and gets a `T` row. Depends on 6.
9. [TODO] Hardware, owner, summer: a dehumidify run of over 2 hours with PE32
   at 255 min. If the compressor runs past the 92 to 94 minutes of T34, the
   [INFERRED] on PE32 in `UNIT_BEHAVIOUR.md` §10 is settled. Depends on 8.
10. [TODO] Hardware, owner: PE04 and PS01 after the test of #95, if left out in
    step 8. Depends on 8 and #95.
11. [TODO] Close: per the new-plan skill.
