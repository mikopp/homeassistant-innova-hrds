# Background of ADR-0014: On brine nothing heats, and a guard gates every start

The decision is in its [rules](../../../.claude/rules/adr/0014-brine-guard-gates-starts-and-brine-never-heats.md) (ADR-0046).

## Context

A brine circuit cannot heat, and cold brine freezes the register
(handbook 3.8.7). 8 °C sits above the unit's own AL16 frost alarm
(PA43 = 3 °C) and below PU08 (10 °C), so early-summer brine can still run
the passive cold-water path (PR #33, was 10 °C).

## Consequences

- Good: Home Assistant cannot start a freeze; a running cycle is never cut
  by a sensor hiccup.
- Bad: a dead brine sensor blocks every start until it reports again.

## Confirmation

- `tests/ha/test_headless.py::test_brine_guard_gates_starts_only`
- `tests/ha/test_headless.py::test_brine_guard_passes_only_a_warm_reading`
- `tests/ha/test_headless.py::test_brine_guard_blocks_on_a_reading_older_than_a_day`
- `tests/ha/test_headless.py::test_winter_dehumidify_on_brine_needs_a_guard`
- `tests/ha/test_headless.py::test_brine_never_heats`
- `tests/ha/test_headless.py::test_auto_is_a_start_for_the_brine_guard`
- `tests/ha/test_headless.py::test_brine_winter_refuses_a_unit_that_would_dehumidify_alone`
- `tests/ha/test_headless.py::test_brine_season_change_refused_for_a_digital_input_dehumidify`
- `tests/ha/test_config_flow.py::test_options_flow_refuses_winter_heating_on_brine`
- `tests/ha/test_restart.py::test_options_are_authoritative_after_restart`

## More information

PR #15 (brine, guard), PR #33 (8 °C), PR #36 / #37 (season change, DI
request), PR #41 (enabling as a start).
