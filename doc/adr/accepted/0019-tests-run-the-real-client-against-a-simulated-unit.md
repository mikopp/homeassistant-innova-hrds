# Background of ADR-0019: Tests run the real client against a simulated unit; e2e only for what needs a real Home Assistant

The decision is in its [rules](../../../.claude/rules/adr/0019-tests-run-the-real-client-against-a-simulated-unit.md) (ADR-0046).

## Context

Comparable integrations (Home Assistant core `modbus`,
solaredge-modbus-multi; survey of 2026-10, PR #16) mock the client, so framing,
timeouts, exception replies and reconnects are never exercised, yet this
integration's logic depends on the unit's reactions. The first e2e layer
repeated about 34 of its 40 tests in-process and found no bug of its own;
reducing it to what needs the container cut it from 6 to 2.5 minutes.

## Considered options

- Mocked pymodbus (`AsyncMock`, as HA core `modbus`): cheap, blind to
  transport bugs; three such bugs were found by the simulator (PR #16).
- Every scenario in both layers: doubles runtime, finds nothing new.

## Consequences

- Good: transport, guards and restarts are tested as they run.
- Bad: the simulator is a model of documents and one dump; it can be wrong
  the same way the integration is.

## Confirmation

`tests/e2e/conftest.py` rejects an e2e test without a known reason; the
simulator imports nothing from the integration; the coverage gate is set:

```sh
grep -q "REAL_HA_REASONS" tests/e2e/conftest.py
! grep -rnE "^(from|import) .*(custom_components|innova_hrds)" tests/sim/
grep -q -- "--cov-fail-under=90" .github/workflows/tests.yaml
```

## More information

PR #16 (simulator, two layers), PR #23 (layering rule, restart contract).
How-to: `tests/CLAUDE.md`.
