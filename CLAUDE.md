# ha_innova_hrds

Home Assistant custom integration for the **hej.luft HRDS+** air
dehumidification module (made by INNOVA S.r.l.) over **Modbus TCP**. Domain `innova_hrds`, code in
`custom_components/innova_hrds/`. Minimum Home Assistant 2026.11, `pymodbus>=3.13.1`
(ADR-0004). Architecture shared with the sibling `ha_comfoconnectpro`.

## Decisions are ADRs

Every design decision is an ADR in [`doc/adr/`](doc/adr/README.md) (index
there). An ADR is about a topic and binds that logic in any file. To save
context, the accepted ones likely to matter load by file path when you read a
file (`.claude/rules/adr/`).
Only the rules and their reason load. The background (context, options,
consequences, how it is checked) has the same file name in `doc/adr/accepted/`:
read it before you change or contradict a rule, or when one is unclear
(ADR-0046). Proposed and superseded ADRs (`doc/adr/proposed/`,
`doc/adr/superseded/`) are history: do not read, search or list them in normal
work; `/adr` gets a digest from `python3 tests/adr_check.py --history`.
The topic map `.claude/rules/adr-topics.md` (loads with any code) names the
ADRs per topic: when you add or move logic on a topic, in a new or an existing
file, first read its ADRs that have not loaded. ADRs are binding: follow them, or stop and
propose a superseding ADR. Use the `/adr` skill to record a new decision
(`new`), change one (`supersede`), reject one, or check a diff before a PR
(`check`); it challenges a decision that revives a retired one (ADR-0029).
Do not restate ADR content in this file.

## Invariants (details in the cited ADR)

* All Modbus writes go through `hub.write_entity_value`; never add a periodic
  or unconditional write (ADR-0006, ADR-0023).
* The integration writes nothing on its own except the headless PH01/HA00
  sync (ADR-0010) and, once the user turned it on, PU11 as part of a DEU or INT
  request (ADR-0045); never the PH02/PH27/PH28 Modbus enables (ADR-0022).
* Every request passes `check_write_allowed`: enables, season, brine guard,
  operation gate (ADR-0012, ADR-0013, ADR-0014).
* Verify the device before anything can write (ADR-0009).
* Entities show the unit's read-back, and unknown or unavailable rather than
  stale (ADR-0005, ADR-0006). No option may shadow a register (ADR-0034).
* The entity reference `doc/entity-reference.md` is the only list of entities
  and mirrors the devices (main / setup / installer). Change it in the same
  commit as any entity, group or device change; `wiring_check.py` fails on a
  difference (ADR-0047).
* `MODBUS_REGISTERS.md` is the home of register facts, `translations/` of
  entity names; the copies that remain are compared by `wiring_check.py`
  (ADR-0040).
* Documents name a register only by its full name, linked; what is about an
  entity names and links the entity (ADR-0048, ADR-0047).
* A bug in a released version gets an issue; its fix PR says `Fixes #N` and
  its CHANGELOG entry links the issue (ADR-0037).
* Every issue has a type, Bug, Feature or Task; a label does not replace it.
  Open and retype issues only with the `/issue` skill (ADR-0044).
* Feature work starts from an approved plan in `plans/`; finished parts leave
  it and a done plan is deleted (ADR-0038, `/new-plan` skill).
* `scripts/hrds_parameters.py` is outside the integration's write rules: it
  writes only on `restore --apply` with the firmware confirmed, never command
  registers; the integration never imports or calls it (ADR-0039). The same
  holds for `scripts/hrds_load.py`, which writes only allowed configuration
  parameters (ADR-0041).
* Never merge a PR or publish a release (ADR-0020).

## Code map

| File | Role |
|---|---|
| `registers.py` | Every register of the unit (address, access, scale, range, enum values), shared with `scripts/`; no Home Assistant import |
| `const.py` | `ENTITIES_DICT` (every entity's register), `init()` classification into typed dicts, key groups (`SETUP_KEYS`, `CONFIG_KEYS`, `DIAGNOSTIC_KEYS`, `FAN_KEYS`), option names and defaults |
| `__init__.py` | Setup/unload, registry migrations, `PLATFORMS` |
| `hub.py` | `HrdsModbusHub`: constructor with every shared attribute, listeners, close. One class built from the mixins in the `hub_*.py` modules below; put new hub logic in the module of its topic |
| `hub_polling.py` | Poll (`_do_read_cycle`, `_read_blocks`, `_build_blocks`), decode (`_decode_all`), installer read |
| `hub_writes.py` | Writes (`write_entity_value`, `_write_registers`), pending requests, headless sync, evaporator setpoint (PU11) with a request |
| `hub_guards.py` | `check_write_allowed`, request guards, brine guard, operation gate |
| `hub_state.py` | What the unit does, from the read-back: `active_season`, `int_effect`, `auto_capable`, `is_heating`, `is_cooling`, request sources |
| `hub_readings.py` | Hidden and unfed entities (`update_hidden_keys`), computed values (`_compute_derived`) |
| `hub_checks.py` | Setup check and water check issues |
| `hub_const.py` | Limits, key groups and texts only the hub's rules are about (`OPERATIONAL_KEYS`, `PENDING_KEYS`, `MODBUS_ENABLE_FOR`, `HEADLESS_SETTINGS`, `SETUP_ISSUE_TEXTS`, block sizes); imports from `const.py`, never the reverse |
| `entity_common.py` | `HubBackedEntity` (availability, hub callback), `setup_platform_from_types`, device infos |
| `climate.py` | Composite entity (not one register) |
| `sensor.py`, `binary_sensor.py`, `switch.py`, `select.py`, `number.py`, `button.py` | Generic platforms built from the typed dicts |
| `identity.py` | FC 43 + register fingerprint check |
| `config_flow.py` | Config and options flows (host, port, unit id, model, options) |
| `installer_params.py` | Installer-menu rows (`inst_<code>` keys), in the register page's sections |
| `scripts/diagnose_hrds.py` | Read-only bring-up script for a real unit (`tests/CLAUDE.md`) |
| `scripts/hrds_parameters.py` | Parameter backup and restore, a service tool outside the integration (ADR-0039) |
| `scripts/hrds_load.py` | Loads a few configuration parameters from a JSON file, on top of `hrds_parameters.py` (ADR-0041) |
| `scripts/hrds_registers.py` | Parameter keys and `.map` files on top of `registers.py`, for the scripts and `wiring_check.py` |
| `tests/register_doc.py` | Parser of `MODBUS_REGISTERS.md`, for the wiring check only |

`hub.data[key]` holds decoded values: `"on"`/`"off"` or an enum slug for
switches and selects, `float` for numbers, `None` for unknown. Entities
subscribe with `hub.async_add_my_modbus_sensor(callback)`.

## The unit in brief

* Two requests: **DEU** (`dehumidify`, 1140) and **INT**
  (`integration_request`, 1139). INT dehumidifies and cools in summer and
  heats in winter (valve and pump only, no compressor).
* Variants (type plate `HRDS+ 30 H R K DC`): size 30/50 is the `model`
  option (PH19 holds a size code, but is only a stored setting); **R** (recirculation fan + damper) shows as damper output
  1134 not `disabled` (PG01 is the fan arrangement, not this); **DC** (INT
  available) is PG02 = 1.
* Only analog registers (FC 03/04), direct PDU addresses, temperatures ×0.1,
  fan/percent ×0.01, humidity ×1.

Everything else about the unit: `doc/references/UNIT_BEHAVIOUR.md`.

## Where to find what

Each topic has one home; link to it instead of repeating it (ADR-0027).

| Topic | Home |
|-------|------|
| Why the integration is built as it is (guards, write policy, entity mapping, tests, CI) | [`doc/adr/`](doc/adr/README.md) |
| How an HRDS+ behaves: modes, control, sequences, limits, quirks; what is seen but not understood is boxed (ADR-0043) | [`doc/references/UNIT_BEHAVIOUR.md`](doc/references/UNIT_BEHAVIOUR.md), diagrams in `doc/images/unit/` |
| How we know it: source tags, tested units (`U1…`), test log (`T1…`), forum posts, factory values of U1 | [`doc/references/UNIT_EVIDENCE.md`](doc/references/UNIT_EVIDENCE.md) |
| Which registers exist: addresses, encodings, values, menus and parameter groups (§3), installer parameters (§6 to §8) | [`doc/references/MODBUS_REGISTERS.md`](doc/references/MODBUS_REGISTERS.md); those the HRDS+ does not use: [`MODBUS_REGISTERS_UNUSED.md`](doc/references/MODBUS_REGISTERS_UNUSED.md), never an entity (ADR-0042) |
| Source PDFs and how to search them, technical data, airflow estimate | [`doc/references/README.md`](doc/references/README.md) |
| hej.luft's intended parameter values and files (`doc/references/parameter-files/`) per firmware and size; loading them after a firmware update | [`doc/references/VENDOR_PARAMETERS.md`](doc/references/VENDOR_PARAMETERS.md) |
| Every entity, by device, and why each device exists | [`doc/entity-reference.md`](doc/entity-reference.md) (ADR-0047) |
| Adding or changing an entity | `.claude/rules/entities.md` (loads with `const.py`) |
| Value of the integration, overview and first setup for users | [`README.md`](README.md), kept short: first what it gives the user (whole unit, automation, guard rails), then only what a first setup needs; details go to the pages below; German version [`README.de.md`](README.de.md) (same sections, German entity names: change both together); screenshots in `doc/images/` |
| User guide: Modbus gateway, form fields, devices, checklist, enables and gate, probes | [`doc/setup.md`](doc/setup.md) |
| User guide: modes, season, heating, targets, automations | [`doc/using.md`](doc/using.md) |
| User guide: water circuit check, brine, brine guard | [`doc/water-and-brine.md`](doc/water-and-brine.md) |
| User guide: fan, airflow sensors | [`doc/fan-and-airflow.md`](doc/fan-and-airflow.md) |
| User guide: setup check issues, refused requests, diagnostic output for issues | [`doc/troubleshooting.md`](doc/troubleshooting.md) |
| User guide: parameter backup, restore and loading a few values (the `.map` format is in `VENDOR_PARAMETERS.md`) | [`doc/parameter-backup.md`](doc/parameter-backup.md) |
| Which units and installations are known to work, and what was seen on each | [`doc/tested-setups.md`](doc/tested-setups.md) |
| Open hardware questions and test plans | the open GitHub issues; without an issue: [`plans/todo.md`](plans/todo.md) (never both, ADR-0038) |
| Writing, reducing, splitting and closing a plan | ADR-0038 (loads with `plans/`), `/new-plan` skill |
| Tests: layers, simulator, how to run | [`tests/CLAUDE.md`](tests/CLAUDE.md) |
| Repository settings that are not files | [`.github/REPO_SETTINGS.md`](.github/REPO_SETTINGS.md) |
| Opening, typing and labelling a GitHub issue | `/issue` skill; ADR-0044 |
| Preparing a release | `python3 scripts/release.py X.Y.Z` (owner) or the `/release-prep` skill (agent); ADR-0031 |
| Writing a CHANGELOG entry (`## Unreleased`, never a version) | `.claude/rules/changelog.md` (ADR-0032) |

### Looking up a register

Docs name a register by its full name, as a link (`PH02_Enable_OnOffByBMS`,
`Status_OnOff_byBMS`; ADR-0048); ADRs and code comments also by code (`PH02`) or
decimal address (`1105`). Do not read
`MODBUS_REGISTERS.md` whole; every register row carries an anchor, so grep:

```
grep -n 'id="ph02"' doc/references/MODBUS_REGISTERS*.md     # by code, lower case (_UNUSED: not for the HRDS+)
grep -n 'id="reg-1105"' doc/references/MODBUS_REGISTERS*.md  # by decimal address
grep -n 'Status_OnOff_byBMS' doc/references/MODBUS_REGISTERS*.md  # by short name
```

The row gives address, encoding and values. What the unit does with the
register is in `UNIT_BEHAVIOUR.md` (grep the code there). The page follows
the unit's menus: live values and the user menu in §5, then maintenance (§6),
installer (§7) and manufacturer (§8) settings by code group (`PF` fans, `PE`
compressor, `HA` inputs, …, table in §3); §9 maps address ranges to sections.

## Commands

```
ruff check . && ruff format .
python3 tests/wiring_check.py   # registers against the page, translations, platforms, groups; no HA needed (--registers: only the first)
python3 tests/adr_check.py      # ADR format, scopes, folders, indexes, topic map (--fix also divides an accepted ADR)
python3 tests/plans_check.py    # plan files: Status, Close, sizes, named plans exist
python3 scripts/release.py check   # CHANGELOG under Unreleased, versions agree
pytest tests/sim tests/ha tests/test_wiring.py tests/test_release_script.py tests/test_plans_check.py tests/test_adr_check.py tests/test_hrds_registers.py tests/test_hrds_parameters.py tests/test_hrds_load.py   # needs requirements_test.txt, Python 3.14
```

Run `wiring_check.py` after any entity change, `adr_check.py` after any ADR
change and `plans_check.py` after any plan change.

## CI

GitHub Actions in `.github/workflows/`: `lint.yaml` (Ruff, register sync check, wiring check, ADR
check, plans check, changelog check), `hassfest.yaml`, `hacs.yaml`, `tests.yaml` (in-process, coverage
≥ 90 %), `e2e.yaml` (real HA container), `release-draft.yaml` (drafts the release when a release PR is merged),
`release.yaml` (version check, then all of them on the tag, then the zip). Triggers, permissions and pins: ADR-0020. Release
packaging and brand images: ADR-0031. Test layering: ADR-0019.
