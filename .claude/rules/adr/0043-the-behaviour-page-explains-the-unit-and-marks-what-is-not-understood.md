---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [docs]
paths:
  - "doc/references/UNIT_*.md"
  - "doc/images/unit/*.svg"
---

# ADR-0043: The behaviour page explains the HRDS+, and what is seen but not understood stays marked

## Decision

- `UNIT_BEHAVIOUR.md` MUST describe how an HRDS+ 30 / 50 behaves and under which
  circumstances: modes, control, sequences, limits, quirks. People read it too:
  plain sentences, the behaviour first, its registers after.
- A register MUST appear there only where it commands, limits or shows a behaviour.
  How registers answered in a test belongs in `UNIT_EVIDENCE.md`. Registers the
  HRDS+ does not use get one sentence (ADR-0042).
- Something is **known behaviour** and goes into the text when we know what it means
  and how it fits the intended operation, it happens every time, and nothing suggests
  it is unsafe. A test on one unit is enough evidence for that; it SHOULD be backed by
  the vendor or the handbook.
- Anything else seen on a unit MUST go into a box **Observed, not yet explained (U…)**
  at the end of its section: what was seen, the `T` rows, what is open, its issue or
  `plans/todo.md`. Neither code nor advice may rest on it. Once it is explained, it MUST
  move into the text; its `T` rows stay.
- A statement that holds only for a variant, size, firmware, equipment or setting MUST
  say so; without that it stands for every HRDS+.
- Every tested unit MUST have an ID (`U1`, `U2`, …) and a row with model, firmware,
  display, probes, settings and water in `UNIT_EVIDENCE.md` §1, and every `T` row names
  its unit. Where units differ, both results stay and the text says what each applies to,
  or a box does while the reason is unknown.
- Each operating mode MUST have the same table: what starts it, what runs, the air,
  the limits, the registers.
- A flow, sequence or range SHOULD have a diagram: our own SVG in `doc/images/unit/`
  with `<title>`, `<desc>`, alt text and sources, or Mermaid. The text MUST be complete
  without it, and a changed fact MUST change both. Pictures from a manual or a forum
  MUST NOT be copied in without permission.
- From private mail only technical facts on the unit MUST be used. Anything on plans,
  internal processes or quality at the vendor needs the owner's word first.

## Context

Up to PR #133 one page held the behaviour, the test log, the forum posts and one unit's
factory values. Findings from the reference unit read like general facts, and register
responses without a known meaning stood next to the handbook's logic. Only one unit has
been tested; evidence from other sizes and variants has to fit in without a rebuild.

## Considered options

- A box for everything seen on one unit only: what is understood and always works would
  look doubtful just because a second unit is missing. Rejected by the owner.
- Evidence at the end of the same page: a quarter of the page, in the reader's way.
- Photos from the forum: they belong to their authors.

## Consequences

- Good: a reader sees what the HRDS+ does and what is still open; a second unit is a row.
- Bad: a test result is two edits (evidence, behaviour); a diagram has to be kept in step.

## Confirmation

- `tests/test_wiring.py::test_wiring_check` ("unit tests and diagrams are linked",
  "vendor posts are linked")

```sh
grep -q "Observed, not yet explained" doc/references/UNIT_BEHAVIOUR.md
! grep -n "reference unit" doc/references/UNIT_BEHAVIOUR.md
```

## More information

Extends ADR-0027 (sources and tags) and ADR-0042 (unused registers).
