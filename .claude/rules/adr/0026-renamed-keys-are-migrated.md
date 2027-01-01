---
status: accepted
date: 2026-10-21
decision-makers: mikopp
topics: [entities]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/translations/*.json"
---

# ADR-0026: A renamed or re-typed key is migrated in the entity registry

## Decision

- Renaming an entity key changes its unique id. The rename MUST add
  `(platform, old, new)` to `RENAMED_KEYS`; `_migrate_renamed_keys` moves
  the registry entry at setup so history is kept, and an entity id still
  carrying the old key follows the new one unless that id is taken.
- An entity that changes platform under the same unique id (e.g. HA02/HA03
  numbers → selects) MUST have its orphaned registry entry removed at setup.
- A rename that changes entity ids MUST be noted as breaking in
  `CHANGELOG.md`.

## Why

Without a migration a renamed key loses the user's history and leaves a
duplicate entity.

Background, before changing or contradicting this: `doc/adr/accepted/0026-renamed-keys-are-migrated.md`
