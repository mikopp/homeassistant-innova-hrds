---
status: accepted
date: 2027-01-02
decision-makers: mikopp
topics: [entities, docs]
supersedes: [ADR-0036]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/entity_common.py"
  - "custom_components/innova_hrds/installer_params.py"
  - "custom_components/innova_hrds/translations/*.json"
  - "doc/entity-reference.md"
---

# ADR-0047: The entity reference is the text Home Assistant shows, and is checked

## Decision

- `doc/entity-reference.md` MUST be the only place that lists entities. The
  README, `CLAUDE.md` and other docs MUST link to it and MUST NOT restate it
  (ADR-0027); they name an entity by its English name, an entity ID only in a YAML
  example. An entity name in another Markdown file MUST be written exactly as in
  the reference, in italics, and link to its item (never bold or quoted); inside
  the reference too. A statement about what an entity shows or sets MUST name the
  entity, not its register. The item ends with an anchor
  `<a id="setup-check"></a>` (name in lower case, other runs of characters as one
  hyphen), placed last: a leading one breaks the bullets on GitHub. Exempt:
  `CLAUDE.md`, the ADRs and released CHANGELOG sections.
- It MUST follow Home Assistant's "Supported functionality" pattern
  (`docs-supported-functions`): `## <device>` (HRDS+, HRDS+ setup, HRDS+
  installer, each saying why it exists and is separate, ADR-0016, ADR-0017),
  `### <platform>` (Binary sensors, Buttons, Climate, Numbers, Selects, Sensors,
  Switches), then one item per entity: `- **<English name>**: <description>` with
  sub-items `**Available for**` (when not all units), `**Options**` (selects) and
  `**Remarks**`.
- The entities `entity_category_for` makes diagnostic MUST be listed under a
  `### Diagnostic` section of their device (after the platform sections), not
  under their platform. The description MUST give the entity's register by its
  full name, linked and in parentheses (ADR-0048):
  `([PU01_Humidity_Setpoint](…))`, `([PackedAlarm_1](…), bit 10)`,
  `(derived from [outDO_RecircDamper](…))`. `**Remarks**` only say what else
  matters and MUST say "Configuration entity" for a configuration entity.
- It MUST use Home Assistant's terms (device, entity, name, platform) and MUST NOT
  name repository internals (keys, entity IDs, unique ids, ADRs, scripts, source
  files, evidence-log tags).
- Installer parameters (`INSTALLER_KEYS`) MUST NOT be listed one by one;
  `MODBUS_REGISTERS.md` §6 to §8 list them.
- A change that adds, removes, renames, regroups or moves an entity, or changes
  its English name, register or what it shows, MUST update the reference in the
  same commit.
- An entity's description in Home Assistant (`ENTITY_HINTS`, the attribute `hint`
  of `HintedEntity`) MUST be its text in the reference: in English the
  description, then the remarks, without links; in German a translation naming the
  same registers and entities. When to turn a switch on or off MUST be in the
  remarks. The attribute MUST NOT be recorded.
- `tests/wiring_check.py` (`check_entity_reference`) MUST fail when an entity's
  English name from `translations/en.json` is missing, unknown, duplicated, on the
  wrong device or platform heading, a diagnostic entity is outside
  `### Diagnostic`, or a configuration entity lacks its remark, when an item lacks
  its anchor, when an entity name in italics is not a link, when `ENTITY_HINTS`
  differs from the reference (`hint_problems`), and when the README holds entity
  items.

## Why

Users see entities by display name, never by key. A register given as an
address or a code said nothing: PH02, the permission, was read as the on/off
request. The hint in Home Assistant was a second text that could differ.

Background, before changing or contradicting this: `doc/adr/accepted/0047-the-entity-reference-is-the-text-home-assistant-shows.md`
