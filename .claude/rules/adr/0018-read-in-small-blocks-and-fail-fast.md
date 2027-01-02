---
status: accepted
date: 2027-01-02
decision-makers: mikopp
topics: [modbus-reads]
paths:
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_{const,polling}.py"
  - "scripts/diagnose_hrds.py"
  - "tests/sim/server.py"
---

# ADR-0018: Read in small blocks; fail the poll on a missing reply

## Decision

- The hub MUST read in blocks of at most `C_MAX_BLOCK` (10) registers,
  merging gaps up to `C_MAX_GAP` (8) (`_build_blocks`). A block MUST NOT
  span an address of the other function code, nor of a key not being read
  (installer menu, ADR-0017).
- A block the unit rejects (Modbus exception) MUST be retried register by
  register, so one bad address cannot blank every entity.
- A block with no reply, or a reply with the wrong register count, MUST fail
  the cycle and close the connection (`_read`): pymodbus hands a late answer
  to the next request, which then decodes another block's registers.
- If a block gets no reply while a single register at its start answers
  within `C_PROBE_MAX_SECONDS` (1.5 s), the hub MUST halve its cap for its
  lifetime (`_shrink_blocks`). A slow answer proves nothing (pymodbus' retry
  can pick up a late answer); a dead link fails the poll fast.
- MUST NOT raise `C_MAX_BLOCK` without a hardware read that proves the
  larger size works.
- `build_blocks` in `scripts/diagnose_hrds.py` MUST stay in sync with
  `_build_blocks`.

## Why

A gateway may not answer a large read: one 120-register read got no reply at
all, while 10 at a time covered the whole map. The registers are scattered, so a
higher cap saves only about 3 of 30 requests per poll. Late replies decoded against the wrong block made a running unit
read off.

Background, before changing or contradicting this: `doc/adr/accepted/0018-read-in-small-blocks-and-fail-fast.md`
