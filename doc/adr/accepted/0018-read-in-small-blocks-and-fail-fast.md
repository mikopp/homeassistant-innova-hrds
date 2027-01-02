# Background of ADR-0018: Read in small blocks; fail the poll on a missing reply

The decision is in its [rules](../../../.claude/rules/adr/0018-read-in-small-blocks-and-fail-fast.md) (ADR-0046).

## Context

The address space (0x0100–0x077A) is wide and sparse. A 120-register read
was never answered through the real RS-485→TCP gateway, while 10-register
reads covered the whole map (`UNIT_EVIDENCE.md` T9; 0.9.0 did not load).
A slow gateway once made a running unit read `off_by_display` because
replies were decoded against the wrong blocks.

## Consequences

- Good: works through the weakest gateway seen; never shows another
  register's value.
- Bad: about 30 requests per poll. On the reference unit 120 registers were
  answered later, with the gateway's *Modbus Polling* off (`UNIT_EVIDENCE.md`
  T47). The cap stayed at 10: 32 or more would save about 3 requests per poll,
  and other gateways may allow less.

## Confirmation

- `tests/ha/test_failures.py::test_gateway_that_drops_large_reads`
- `tests/ha/test_failures.py::test_dead_link_is_not_mistaken_for_a_size_limit`
- `tests/ha/test_failures.py::test_one_bad_address_does_not_blank_the_block`
- `tests/ha/test_failures.py::test_unanswered_requests_time_out`
- `tests/wiring_check.py` "input blocks must not span holding addresses"

## More information

`77f2aec` (no FC spanning, per-register fallback), PR #16 (late replies),
PR #28 (cap 10, adaptive halving).
