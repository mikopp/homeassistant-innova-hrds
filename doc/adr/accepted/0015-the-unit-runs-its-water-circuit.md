# Background of ADR-0015: The unit runs its water circuit; the integration only watches

The decision is in its [rules](../../../.claude/rules/adr/0015-the-unit-runs-its-water-circuit.md) (ADR-0046).

## Context

The unit sequences valve, pump and compressor itself (handbook 6.3/6.4,
anti-stagnation pulses); an external override could run the compressor
without water flow. The real unit reads 1124 = 1 in standby, against the
handbook, so its meaning is open (`plans/todo.md`).

## Consequences

- Good: no path where Home Assistant fights the unit's own protection.
- Bad: water faults can only be shown, not fixed, from Home Assistant.

## Confirmation

- `tests/ha/test_failures.py::test_water_circuit_problems`
- `tests/ha/test_failures.py::test_summer_water_limits_are_not_judged_in_winter`
- `tests/ha/test_installer.py::test_water_check_uses_pc07_without_the_installer_device`

Every PT (test mode) row is read-only:

```sh
! grep -E '\("PT[0-9]+", "[ns]"' custom_components/innova_hrds/installer_params.py
```

## More information

PR #15. `hub.is_cooling` does not use 1124 (ADR-0025).
