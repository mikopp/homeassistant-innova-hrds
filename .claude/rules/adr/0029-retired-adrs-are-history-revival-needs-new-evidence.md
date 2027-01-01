---
status: accepted
date: 2026-10-22
decision-makers: mikopp
topics: [docs]
paths:
  - "doc/adr/proposed/**"
  - "doc/adr/superseded/**"
  - ".claude/skills/adr/**"
  - ".claude/settings.json"
---

# ADR-0029: Proposed and retired ADRs are history; reviving one needs new evidence

## Decision

- Proposed ADRs MUST be in `doc/adr/proposed/`; superseded, rejected and
  deprecated ones in `doc/adr/superseded/`. Both are outside `.claude/`, so
  nothing loads them. A retired ADR is never deleted.
- Agents MUST NOT read, search or list those two folders while implementing,
  reviewing or debugging. They MAY only when recording, superseding or
  rejecting an ADR (`/adr`), or when the user asks about a decision's history.
- Agents MUST get history from `python3 tests/adr_check.py --history
  [--topic T...]` (id, status, what was decided, why it was retired, file),
  and open a file only if the new decision overlaps what it shows.
  `.claude/settings.json` MUST keep `ask` rules on `Read` for both folders.
- Before recording an ADR the agent MUST run `--history` for its topics. If
  the new decision re-adopts a rule a retired ADR dropped, or repeats a
  rejected one, the agent MUST stop, tell the user the old id and its reason,
  and write nothing until the user names what changed.
- A revival MUST declare `revives: [ADR-NNNN]` and carry a
  `## What changed since ADR-NNNN` section citing the new evidence (hardware
  test, PR, changed premise). `tests/adr_check.py` rejects one without it.
- A retired ADR MUST say `## Why it was superseded` (or rejected, deprecated).

## Why

Dropped decisions come back when nobody remembers why they were dropped, but
reading history in normal work costs tokens and invites following a retired
rule.

Background, before changing or contradicting this: `doc/adr/accepted/0029-retired-adrs-are-history-revival-needs-new-evidence.md`
