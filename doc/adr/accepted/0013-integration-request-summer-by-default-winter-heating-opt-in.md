# Background of ADR-0013: The integration request cools in summer; winter heating is opt-in and the unit's own is reported

The decision is in its [rules](../../../.claude/rules/adr/0013-integration-request-summer-by-default-winter-heating-opt-in.md) (ADR-0046).

## Context

INT is dehumidify + cool in summer but heating in winter (valve and pump
open, compressor off); a user asking for "cool" must not get heat after a
season change. The unit knows nothing of the option, and with a room
temperature source it raises its own winter INT (handbook 6.1.2; factory
PH09/PH10 = 14 °C make it heat below 13.5 °C), so the option cannot stop it.

## Consequences

- Good: Home Assistant never heats by surprise and never hides that the
  unit does.
- Bad: the only way Home Assistant stops the unit's own heating is climate
  Off (unit off), or changing SEtH / PH10 on the unit.

## Confirmation

- `tests/ha/test_headless.py::test_cooling_refused_in_winter`
- `tests/ha/test_headless.py::test_winter_heating_when_allowed`
- `tests/ha/test_headless.py::test_season_change_refused_while_integration_runs`
- `tests/ha/test_headless.py::test_winter_int_from_elsewhere_heats`
- `tests/ha/test_headless.py::test_auto_season_follows_mode_status`
- `tests/ha/test_seeds.py::test_cool_not_offered_without_integration_function`
- `tests/ha/test_display.py::test_unit_heats_on_its_own_and_says_on_what`

## More information

PR #15 (season, opt-in), PR #34 (PG02, active season), PR #37 (own heating).
Unit behaviour: `UNIT_BEHAVIOUR.md` §3.
