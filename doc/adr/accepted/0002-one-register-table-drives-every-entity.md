# Background of ADR-0002: One register table drives every entity

The decision is in its [rules](../../../.claude/rules/adr/0002-one-register-table-drives-every-entity.md) (ADR-0046).

## Context

The HRDS+ exposes ~250 sparse analog registers. The sibling
`ha_comfoconnectpro` integration showed that one declarative table keeps
platforms generic. The failures this table has had: a `select` platform
declared without `select.py` produced no entities at all (fixed in the HA
2026.9 baseline), and `hass.data` keyed by the user-chosen name let two
entries clobber each other's hub.

## Consequences

- Good: an entity change is a table edit plus translations; no platform code.
- Bad: classification is implicit (`_classify`); a mis-shaped entry is
  silently another entity type unless the wiring check catches it.

## Confirmation

```sh
python3 tests/wiring_check.py
```

## More information

Initial commit `f6e4556`; select platform and `runtime_data`: `77f2aec`,
`c169cda`. How to add an entity: `.claude/rules/entities.md`.
