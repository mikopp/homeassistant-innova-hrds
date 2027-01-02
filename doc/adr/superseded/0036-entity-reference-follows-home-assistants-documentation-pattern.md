---
status: superseded by ADR-0047
date: 2026-10-31
decision-makers: mikopp
topics: [entities, docs]
supersedes: [ADR-0030]
---

# ADR-0036: The entity reference follows Home Assistant's documentation pattern and is checked

## Decision

- `doc/entity-reference.md` MUST be the only place that lists entities. The
  README, `CLAUDE.md` and other docs MUST link to it and MUST NOT restate it
  (ADR-0027); they name an entity by its English name, an entity ID only in a
  YAML example. An entity name in another Markdown file MUST be written exactly
  as in the reference, in italics, and link to its item (never bold or quoted).
  The item ends with an anchor `<a id="setup-check"></a>` (name in lower case,
  other runs of characters as one hyphen), placed last: a leading one breaks
  the bullets on GitHub. Exempt: `CLAUDE.md`, the ADRs, the reference itself
  and released CHANGELOG sections.
- It MUST follow Home Assistant's "Supported functionality" pattern
  (`docs-supported-functions`): `## <device>` (HRDS+, HRDS+ setup, HRDS+
  installer, each saying why it exists and is separate, ADR-0016, ADR-0017),
  `### <platform>` (Binary sensors, Buttons, Climate, Numbers, Selects,
  Sensors, Switches), then one item per entity:
  `- **<English name>**: <description>` with sub-items `**Available for**`
  (when not all units), `**Options**` (selects) and `**Remarks**`.
- The entities `entity_category_for` makes diagnostic MUST be listed under a
  `### Diagnostic` section of their device (after the platform sections), not
  under their platform. The Modbus register MUST end the description in
  parentheses, linked to `MODBUS_REGISTERS.md` (`([1121](…))`, `([768](…), bit
  10)`, `(derived from [1134](…) and [1119](…))`), merged with the parameter
  code when the text names it (`([PU01](…), [1586](…))`). `**Remarks**` only
  say what else matters and MUST say "Configuration entity" for a configuration
  entity.
- It MUST use Home Assistant's terms (device, entity, name, platform) and MUST
  NOT name repository internals (keys, entity IDs, unique ids, ADRs, scripts,
  source files, evidence-log tags).
- Installer parameters (`INSTALLER_KEYS`) MUST NOT be listed one by one;
  `MODBUS_REGISTERS.md` §6 to §8 list them.
- A change that adds, removes, renames, regroups or moves an entity, or changes
  its English name, register or what it shows, MUST update the reference in the
  same commit.
- `tests/wiring_check.py` (`check_entity_reference`) MUST fail when an entity's
  English name from `translations/en.json` is missing, unknown, duplicated, on
  the wrong device or platform heading, a diagnostic entity is outside
  `### Diagnostic`, or a configuration entity lacks its remark, when an item lacks its anchor, when an entity
  name in italics outside the reference is not a link, and when the README holds
  entity items.

## Why

The entity reference was keyed on `platform.key`, which users never see. Home
Assistant's own pages list entities by display name, grouped by platform or
device, and use entity IDs only in examples.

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

## Why it was superseded

It gave a register as an address or a code, which readers misread: PH02, the
permission for on/off over Modbus, was taken for the request itself (owner, PR
#170). It also left the description in Home Assistant a second, unchecked text.
ADR-0047 keeps the rest; how a register is named is ADR-0048.
