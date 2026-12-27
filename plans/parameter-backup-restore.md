# Parameter backup and restore over Modbus: implementation plan

A firmware update resets every parameter
([`VENDOR_PARAMETERS.md`](../doc/references/VENDOR_PARAMETERS.md#firmware-updates)). Today the only way back is
hej.luft's Parameters Manager. A small program, `scripts/hrds_parameters.py`,
should do it over a Modbus TCP gateway:

* **backup**: read the unit's parameters and save them as well-formed JSON.
  With `--map`, also write a parameter file (`.map`) in the format of
  hej.luft's files.
* **restore**: read a JSON backup or a `.map` file (one of
  [`parameter-files/`](../doc/references/parameter-files/), or a backup's) and
  write its values to the unit.

Typical use: backup → firmware update → restore the backup (or hej.luft's
file for the new firmware).

`scripts/` holds the programs a user runs, so the read-only
[`diagnose_hrds.py`](../tests/diagnose_hrds.py) moves there from `tests/` as well.

**Independent of the integration.** The program is a service tool for the
unit. It needs neither Home Assistant nor a configured integration, and the
integration's write rules (ADR-0010, ADR-0022, ADR-0023) do not apply to it:
it writes what the file holds, except the keys under
[Keys left out](#keys-left-out). It only reuses the repository's register
knowledge and the device check.

## Status

2026-12-27: not started; no program, ADR or check exists, and no issue tracks
it. The owner decided the JSON default, the optional `.map`, passwords only on
request, no command registers, and `scripts/` as the place. Waiting for
approval of this version. No step needs hardware.

Open hypotheses; neither blocks a step:

* Whether [PH11](../doc/references/MODBUS_REGISTERS.md#ph11) to [PH14](../doc/references/MODBUS_REGISTERS.md#ph14) can be written over Modbus at all.
  `VENDOR_PARAMETERS.md` implies it; `UNIT_BEHAVIOUR.md` §14 and
  `MODBUS_REGISTERS.md` say only the display or the service software can
  change them. They are skipped by default; `--include-serial` tries, and
  reports a refusal.
* Whether hej.luft's Parameters Manager loads a `.map` with items missing.
  Ours lacks the keys left out. The JSON restore does not depend on it.

## The JSON format

The default and the program's own format: UTF-8, indented, read and written
with Python's `json`.

```json
{
  "format": "hrds-parameters",
  "version": 1,
  "created": "2026-11-08T14:03:00+01:00",
  "device": {"vendor": "EVCO", "product": "EPB9…", "firmware": "9.3"},
  "passwords_included": false,
  "parameters": {
    "kyPH04_HolidayType": {"register": 1780, "raw": 1, "value": "Unit ON"},
    "kyPE15_SetpointDefrostCount": {"register": 1677, "raw": 80, "value": 8.0, "unit": "°C"}
  }
}
```

* The keys are those of the `.map` files, in their order, so both formats
  share one mapping.
* `raw` is the signed raw value (of both words for a 32-bit one) and the only field restore writes.
  `value` and `unit` are for the reader. `register` is a cross-check: restore
  refuses a file whose address differs from the one the key resolves to.
* Two keys name [PH04](../doc/references/MODBUS_REGISTERS.md#ph04) (`kyPH04_HolidayType` and its `_custom` alias). Both are
  kept; restore refuses a file where they differ.
* It holds the firmware, which a `.map` cannot, and `passwords_included`, so a
  missing password is visibly a choice. It holds no host, port or unit id.

## The `.map` format

What restore reads and `backup --map` writes, as in hej.luft's files:

* XML-like, ISO-8859-1, CRLF, no checksum. **Not well-formed**: PE14 holds an
  unescaped `<` (`T.defrost < set`), so a standard XML parser refuses the file.
  Read it with a tolerant parser and write the `<` back as it is. Header: `DATE`, `LANGUAGE`, `DEVICE`
  with `DRIVER` (`drv970AA09`) and `MODEL` (`50122_9_1`), `LISTMODE`.
* One `ITEM key="ky…" R_map="RW"` per parameter (372), with `DESC` and a
  `VALUE` holding:
  * `USR`: the value as shown (`7`, `Unit ON`, `6h`);
  * `INTERNAL`: the raw value of an enum (149 items);
  * `VALBLOB`: the raw value of a time or a number shown with decimals or a
    sign (122 items, 28 of them times): decimal (`24.0` → `240`) or hex with `$`
    (`17h` → `$EF10`), negative as 32-bit (`-1.0` → `$FFFFFFF6`);
  * otherwise `USR` alone, a whole number.
* Some items carry `UNTRANSLATED`; keep it as it is.
* The file holds **no firmware version**.

The items are the parameters only. Run-time values (working hours, last
maintenance, manual requests, live states) are not in the files, so backup
and restore ignore them: **the key set of hej.luft's files is the set the
program knows**, nothing more.

## Keys left out

Checked in one place in the program, for backup and restore, JSON and `.map`:

| Keys | Count | Rule |
|------|-------|------|
| [PH15](../doc/references/MODBUS_REGISTERS.md#ph15) (restore default), [PH18](../doc/references/MODBUS_REGISTERS.md#ph18) (clears the alarm history), `kyStartHoliday_custom` (starts the holiday), [PT01](../doc/references/MODBUS_REGISTERS.md#pt01) to [PT11](../doc/references/MODBUS_REGISTERS.md#pt11) (test mode: forces fans, relays and compressor) | 14 | Commands, not settings. **Never** read into a backup nor written, and no option changes that. A file that holds them (hej.luft's do, all `0`) is accepted; the keys are listed as skipped |
| `PSd1` to `PSd4`, `PSdM` (passwords) | 5 | Only with `--include-passwords`, on backup and on restore. Otherwise not in the files, not written, and reported as skipped. The difference table never prints their values |
| [PH11](../doc/references/MODBUS_REGISTERS.md#ph11) to [PH14](../doc/references/MODBUS_REGISTERS.md#ph14) (Modbus address, baud rate, parity, stop bits) | 4 | In every backup; restore writes them only with `--include-serial`, last, since changing them cuts the connection |

A default backup so holds 353 of the 372 keys, one with passwords 358.

## Mapping a key to a register

A key is `ky` + the register's name. Stripping `ky` gives a name that
[`MODBUS_REGISTERS.md`](../doc/references/MODBUS_REGISTERS.md) already has. Checked for all 372 keys of hej.luft's
files (all eight hold the same keys), each against the address in hej.luft's parameter definitions
(`Drv970AA09`): every resolved address agrees.

| Rule | Keys | Example |
|------|------|---------|
| Name equals the register name in `MODBUS_REGISTERS.md` | 296 | `kyHoliday_Days` → `Holiday_Days` (1497) |
| Same name, other letter case | 1 | `kyMOdE_OperatingMode` → `Mode_OperatingMode` (1583) |
| Leading parameter code (`PU13`, `HA00`, `HCF1`) → the code's anchor; the rest of the name differs between the handbook and the definitions | 73 | `kyPU13_DisableDehum_MinTempSetpoint` → [PU13](../doc/references/MODBUS_REGISTERS.md#pu13) (1889) |
| `_custom` alias of a register | 2 | `kyPH04_HolidayType_custom` → [PH04](../doc/references/MODBUS_REGISTERS.md#ph04) (1780); `kyStartHoliday_custom`: the holiday start command, [left out](#keys-left-out) |

So no separate key table is needed. The program reads the register rows of
`MODBUS_REGISTERS.md` (address, scale, range, enum values) and resolves each
key with the rules above. A key that resolves to nothing stops the program.
`diagnose_hrds.py` already has a small reader for that page; it moves into the
shared module and grows there. (The simulator's `tests/sim/registers.py` is a
list of constants, not a reader.)

**Kept in sync by `wiring_check.py`** (no Home Assistant needed, runs in the
lint CI), a new check "parameter files resolve against the reference doc":

* every key of every `.map` in `parameter-files/` resolves to exactly one
  register row, with the rules above;
* each value in those files is inside the row's range and, for an enum, one
  of its values;
* the never-handled keys are exactly the 14 above, and every key named like a
  password (`PSd…`) is on the password list, so a new vendor file cannot
  bring in an unclassified one.

With the existing check that every `REG` in `const.py` has its row in
`MODBUS_REGISTERS.md`, the integration, the register page, the program and
the stored files cannot drift apart: changing a row name or address that a
file uses fails CI.

## Program

`scripts/hrds_parameters.py`, standalone like `diagnose_hrds.py`: needs only
`pymodbus` and reuses `identity.py` to check that the device is an HRDS+.

```
python3 scripts/hrds_parameters.py HOST backup  [FILE.json]              # JSON
python3 scripts/hrds_parameters.py HOST backup  [FILE.json] --map        # JSON and .map
python3 scripts/hrds_parameters.py HOST restore FILE.json|FILE.map       # dry run
python3 scripts/hrds_parameters.py HOST restore FILE.json|FILE.map --apply   # writes
```

Common: `--port`, `--unit` as in `diagnose_hrds.py`, and
`--include-passwords`. Restore only: `--include-serial`, `--yes`. Stop if the device check
fails.

### Firmware

The program reads the unit's firmware revision (FC 43) and prints it with what
the file says: the `firmware` of a JSON backup, or the `DRIVER`, `MODEL` and
`DATE` of a `.map`, which holds no firmware. With `--apply` it then asks: *"The
unit runs firmware X, the file is from Y (or: does not say). Do the values in
FILE fit this firmware? [y/N]"*. Anything but `y` stops before any write.
`--yes` answers for scripts.

### backup

1. Read every resolved address (FC 03, in blocks like `build_blocks`).
2. Write the JSON. The default name holds the firmware and date
   (`HRDS_fw9.3_2026-11-08.json`). Never overwrite an existing file.
   With `--map`, also write the same values next to it, same name with
   `.map`: the header of hej.luft's files with today's `DATE`, then one item
   per key in the files' order, with `USR` and `INTERNAL` / `VALBLOB` as the
   item needs.
3. A register that does not answer: stop and say which, rather than save
   partial files.

### restore

1. Tell the format by the content, not the file name. Refuse a JSON with
   another `format` or a newer `version`, a `.map` driver other than
   `drv970AA09`, and a key that does not resolve.
2. Drop the [keys left out](#keys-left-out) and list them. Take the raw value
   of the others (JSON: `raw`; `.map`: `INTERNAL`, `VALBLOB`, or `USR` scaled)
   and check it against the register's range.
3. Read the unit's current values and print a table of what differs.
4. Dry run by default: stop here.
5. With `--apply`: the firmware question (above), then write the registers that differ
   (FC 06; both words of a 32-bit value), read each back, report mismatches.
6. **Everything else in the file is written**, including:
   * PH01 and HA00 (display and probe source): a firmware update resets them,
     so they must come back from the file;
   * the Modbus enables PH02 / PH27 / PH28. hej.luft's files hold
     PH02 = Disabled; the difference table shows it, so the owner sees it
     before confirming.

## Steps

1. [TODO] Move `tests/diagnose_hrds.py` to `scripts/diagnose_hrds.py`. It
   imports `wiring_check.py`, which stays in `tests/`. Update with it: ADR-0018
   (`paths` and rule, a clarification; then `adr_check.py --fix`),
   `pyproject.toml`, both issue templates, `CLAUDE.md`, `tests/CLAUDE.md`,
   `tests/devices/README.md`, `doc/troubleshooting.md`, `plans/`, and the
   comments in `tests/sim` and the script. Released CHANGELOG entries keep the
   old path. Independent of the other steps.
2. [TODO] ADR (`/adr new`): a standalone service tool in `scripts/`, outside
   the integration's write rules, may write parameters when the owner runs it
   with `--apply` and confirms the firmware; dry run by default; command
   registers never; passwords only with `--include-passwords`.
3. [TODO] Shared reader for the register rows of `MODBUS_REGISTERS.md`
   (`scripts/`, taken from `diagnose_hrds.py`), the key rules and the lists of
   keys left out; the new `wiring_check.py` check uses them. After 1.
4. [TODO] `scripts/hrds_parameters.py` with `backup` and `restore`, JSON and
   `.map`. After 2 and 3.
5. [TODO] Tests against the simulator (`tests/test_hrds_parameters.py`, added
   to `tests.yaml`):
   * Round trip: load hej.luft's file into the simulator, back it up with
     `--map --include-passwords`; the `.map` equals the file except `DATE` and
     the 14 command items (otherwise byte for byte, encoding and CRLF
     included). The JSON parses and holds the same raw values.
   * Without `--map` only the JSON is written.
   * Restoring the JSON and the `.map` of one backup writes the same.
   * Passwords: in neither file, not written and not printed by default; with
     `--include-passwords` saved and restored.
   * Command registers: never read or written, also when a file sets
     [PH15](../doc/references/MODBUS_REGISTERS.md#ph15) = 1 and every option is given.
   * Restore dry run writes nothing; `--apply` writes only differing
     registers, including PH01, HA00 and the enables; serial settings only
     with `--include-serial`.
   * No `y` to the firmware question: nothing written.
   * Out-of-range value, unknown key, address mismatch, two
     values for one register, wrong driver, broken
     JSON: refused before any write.
   * An existing backup file is not overwritten.
6. [TODO] Docs: usage of both programs for users (`doc/troubleshooting.md` or
   a page of its own); the parameter loading in `VENDOR_PARAMETERS.md`
   "Firmware updates" points to it. CHANGELOG entry.
7. [TODO] Close: per the new-plan skill. Homes: the new ADR,
   `VENDOR_PARAMETERS.md` (the `.map` format, "Firmware updates"),
   the user page of step 6, `tests/CLAUDE.md`, the code map in `CLAUDE.md`, CHANGELOG.
