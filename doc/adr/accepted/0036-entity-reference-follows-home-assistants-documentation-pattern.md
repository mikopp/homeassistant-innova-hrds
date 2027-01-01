# Background of ADR-0036: The entity reference follows Home Assistant's documentation pattern and is checked

The decision is in its [rules](../../../.claude/rules/adr/0036-entity-reference-follows-home-assistants-documentation-pattern.md) (ADR-0046).

## Context

ADR-0030 keyed the reference on `platform.key`, which users never see. A survey of home-assistant.io pages
(Husqvarna Automower, Tessie, AirGradient, BSB-LAN, Shelly, Enphase) and the
contributor guidance shows the established pattern: entities by display name,
grouped by platform (or by device for very different devices), with
description, availability and remarks; entity IDs only in examples.

## Considered options

- Entity IDs as the identifier: what users type in YAML, but they depend on
  the device name and language, and official pages do not list them.
- Platform-only grouping (the template's default): mixes setup and operation.

## Consequences

- Good: the page reads like an official integration page; names come straight
  from the translations, so the check needs no Home Assistant.

## Confirmation

- `tests/wiring_check.py` "entity reference matches the code"

```sh
! grep -nE 'ADR-[0-9]{4}|wiring_check|\.py\b|unique id|translation key' doc/entity-reference.md
! grep -nE '`(sensor|binary_sensor|switch|number|select|climate|button)\.[a-z0-9_]+`' doc/entity-reference.md
```

## More information

Pattern: contributors.home-assistant.io, quality-scale rule
`docs-supported-functions` and "Integration page structure". Supersedes
ADR-0030. How to add an entity: `.claude/rules/entities.md`.
