# Split `__init__.py` by decision: implementation plan

The hub, about 2,000 lines in `__init__.py`, becomes modules that each have one
job, so an agent loads only the ADRs of the part it works on. Nothing changes
for users: no entity, option, message or write behaves differently.

## Status

2027-01-01: approved by the owner. Part A is done: ADR rules load by path, their
background on demand, and a check finds missing scopes (ADR-0046). Measured on
the last 50 commits: 40 to 27 KB of ADRs per commit, -33 %.

Next: part B, once part A
([#155](https://github.com/mikopp/homeassistant-innova-hrds/pull/155)) is merged
and no open PR edits `__init__.py`, which would conflict with the move.

## ADRs

* **ADR-0006, ADR-0028, ADR-0034:** the decisions stay; their `sh` checks name
  `__init__.py` or `const.py` and follow the code. ADR-0006's check must still
  prove that only one module writes to the unit.
* The split contradicts no ADR. Where logic goes is recorded in the code map in
  `CLAUDE.md`.

## Target

One class, `HrdsModbusHub`, built from one mixin per module. Callers and tests
keep using `hub.<name>`, and every method moves unchanged.

| Module | Holds | ADRs, besides those the scope check adds |
|---|---|---|
| `__init__.py` | setup, unload, registry migrations, `PLATFORMS` | 0002, 0005, 0009, 0016, 0017, 0026, 0034, 0042 |
| `hub.py` | the class: constructor, listeners, close and shutdown | 0005, 0018, 0024 |
| `hub_polling.py` | `_build_blocks`, read cycle, blocks, `_decode_all`, installer read | 0005, 0011, 0017, 0018 |
| `hub_writes.py` | `write_entity_value`, `_write_registers`, pending requests, headless sync | 0006, 0010, 0012, 0017, 0023, 0024, 0045 |
| `hub_guards.py` | `check_write_allowed`, request guards, brine guard, operation gate | 0012, 0013, 0014, 0022 |
| `hub_state.py` | season, `int_effect`, `auto_capable`, `is_heating`, `is_cooling`, request sources | 0013, 0014, 0015, 0022, 0024, 0025 |
| `hub_readings.py` | `update_hidden_keys`, `_blank_unfed_readings`, `_compute_derived` | 0005, 0009, 0011, 0017, 0028, 0033, 0034 |
| `hub_checks.py` | setup issues, water issues | 0010, 0013, 0014, 0015, 0016 |
| `hub_const.py` | the limits and key groups only the hub's rules are about | 0009 to 0014, 0018, 0022 to 0024 |

`hub_const.py` takes from `const.py`: `C_MAX_BLOCK`, `C_MAX_GAP`, the probe
sentinels, `HEADLESS_SETTINGS`, `REQUIRED_SETTING_MAX_WRITES`,
`OPERATIONAL_KEYS`, `MODBUS_ENABLE_FOR`, `MODBUS_DISABLED_MESSAGES`,
`PENDING_KEYS`, `PENDING_RECHECK_SECONDS`, the target key groups,
`SETUP_ISSUE_TEXTS`, the brine and heating limits and the expected vendor and
product. It imports from `const.py`, never the reverse. So an entity edit in
`const.py` does not load the rules about guards and polling. The rest of
`const.py` stays whole: splitting it saves nothing, because one entity change
touches its parts together.

## Steps

1. [TODO] Move the constants; adapt the imports in the
   integration, `scripts/` and `tests/`. `hub_const.py` needs no more of Home
   Assistant than `const.py`, so the scripts still run without it.
2. [TODO] Move the hub, one module per commit, tests green after each. Moves
   only: a script compares every method's source before and after.
3. [TODO] Follow the code in what reads `__init__.py` as text or patches it:
   three checks in `wiring_check.py`, the `time` patch in
   `tests/ha/test_failures.py` (it must reach every module that reads the
   clock), the `sh` checks of ADR-0006, ADR-0028 and ADR-0034.
4. [TODO] Set `paths` per the table, and replace `const.py` by `hub_const.py` for
   the ten ADRs part A added it to. Check by script that every ADR that loads
   for `__init__.py` before loads for at least one of the modules after. Commit `2d53480`
   (setup issue texts) must still load ADR-0010.
5. [TODO] Code map and the invariants in `CLAUDE.md`; file names in
   `.claude/rules/entities.md`, `tests/CLAUDE.md` and open plans.
6. [TODO] Verify: `ruff`, `wiring_check.py`, `adr_check.py`,
   `plans_check.py`, all of pytest with coverage at least 90 %, and e2e in CI.
   Snapshots must not change.
7. [TODO] Replay the same commits (the 50 up to `96d7e08`, without dependency
   bumps and releases) and put the number in the PR: below the 27 KB of part A.
8. [TODO] Close: per the new-plan skill. Homes: `CLAUDE.md` (code map),
   CHANGELOG (Tests and CI, one line).

## Risks

* **Logger names change** from `custom_components.innova_hrds` to
  `custom_components.innova_hrds.hub_*`. Debug logging set on the integration
  still covers them, as they are its children.
* **Other branches that edit `__init__.py` conflict with part B.** Keep it short
  lived, and merge it when no such PR is open.
