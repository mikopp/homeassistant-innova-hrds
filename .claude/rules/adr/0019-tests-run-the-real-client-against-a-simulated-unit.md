---
status: accepted
date: 2026-12-26
decision-makers: mikopp
topics: [tests]
paths:
  - "tests/**"
  - ".github/workflows/{tests,e2e}.yaml"
---

# ADR-0019: Tests run the real client against a simulated unit; e2e only for what needs a real Home Assistant

## Decision

- Tests MUST exercise the integration's own pymodbus client, block plan,
  decoding, guards and writes against `tests/sim`, a simulated HRDS+ that
  speaks Modbus TCP. MUST NOT mock the Modbus client.
- The simulator MUST NOT import the integration: it keeps its own
  addresses (`sim/registers.py`, compared with `MODBUS_REGISTERS.md`), behaviour from
  `UNIT_BEHAVIOUR.md` (`sim/device.py`), so a wrong address fails a test
  instead of being copied. Device behaviour not confirmed on hardware MUST
  be a switchable hypothesis (as `fan_model` was until ADR-0034), not a guess.
- A test MUST go in `tests/ha` (real HA core in-process). It MAY go in
  `tests/e2e` only when an in-process HA cannot show it, marked
  `@pytest.mark.needs_real_ha("<reason>")` with a reason from
  `REAL_HA_REASONS` (install-path, http-surface, real-time, persistence,
  boot-order, runtime-logs, ha-drift). MUST NOT repeat an in-process
  scenario in e2e.
- The restart contract in `tests/CLAUDE.md` MUST hold in both layers.
- Coverage of the in-process run MUST stay at or above 90 %.

## Why

A mocked client never exercises framing, timeouts, exception replies and
reconnects, yet this integration depends on how the unit reacts.

Background, before changing or contradicting this: `doc/adr/accepted/0019-tests-run-the-real-client-against-a-simulated-unit.md`
