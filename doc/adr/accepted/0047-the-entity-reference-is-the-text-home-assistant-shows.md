# Background of ADR-0047: The entity reference is the text Home Assistant shows, and is checked

The decision is in its [rules](../../../.claude/rules/adr/0047-the-entity-reference-is-the-text-home-assistant-shows.md) (ADR-0046).

## Context

ADR-0036 took Home Assistant's "Supported functionality" pattern for the
reference; this keeps it. It changes three things the owner asked for on
PR #170: the register is given by its full name (ADR-0048), the reference links
its own entities, and the description in Home Assistant is the reference's.

Home Assistant 2026.12 has no description or tooltip for an entity: the
translations of an entity know only its name, states, attributes and unit. An
attribute is what the more-info dialog can show. Links do not render there.

## Considered options

- The text in `translations/`: no key for it, and hassfest refuses others.
- Reading the reference at run time: HACS installs only the integration
  folder, and the page has no German text.
- A `hint` on every entity: about 75 more German texts and an attribute on
  every sensor; left to the owner.
- Entity IDs as the identifier: what users type in YAML, but they depend on
  the device name and language, and official pages do not list them.

## Consequences

- Good: one English text; a change in one place fails the check until the other
  follows.
- Bad: the German text is compared only by the names in it, not by its meaning.

## Confirmation

- `tests/wiring_check.py` "entity reference matches the code"
- `tests/test_wiring.py::test_a_hint_that_differs_from_the_reference_is_found`
- `tests/ha/test_headless.py::test_setup_switches_say_when_to_turn_them_off`

```sh
! grep -nE 'ADR-[0-9]{4}|wiring_check|\.py\b|unique id|translation key' doc/entity-reference.md
! grep -nE '`(sensor|binary_sensor|switch|number|select|climate|button)\.[a-z0-9_]+`' doc/entity-reference.md
```

## More information

Pattern: contributors.home-assistant.io, quality-scale rule
`docs-supported-functions` and "Integration page structure". How to add an
entity: `.claude/rules/entities.md`.
