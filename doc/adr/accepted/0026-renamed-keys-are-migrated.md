# Background of ADR-0026: A renamed or re-typed key is migrated in the entity registry

The decision is in its [rules](../../../.claude/rules/adr/0026-renamed-keys-are-migrated.md) (ADR-0046).

## Context

Keys follow the register they read: 1139 is the integration (INT) request,
which heats in winter, so `active_cooling` became `integration_request`
(PR #37), and PH27's switch became `enable_integration_bms` (PR #31). Without
a migration users lose history and get a duplicate entity.

## Consequences

- Good: renames keep history and most automations.
- Bad: `RENAMED_KEYS` only grows.

## Confirmation

- `tests/ha/test_restart.py::test_renamed_setup_switches_are_migrated`
- `tests/ha/test_restart.py::test_active_cooling_keys_become_integration`
- `tests/ha/test_headless.py::test_old_probe_numbers_are_removed`

## More information

PR #30 (probe numbers → selects), PR #31, PR #37.
