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

## Why

Findings from one tested unit read like general facts, and responses without a
known meaning stood next to the handbook's logic.

Background, before changing or contradicting this: `doc/adr/accepted/0043-the-behaviour-page-explains-the-unit-and-marks-what-is-not-understood.md`
