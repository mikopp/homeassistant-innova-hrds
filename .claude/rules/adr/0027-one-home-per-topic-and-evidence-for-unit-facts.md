---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [docs]
paths:
  - "doc/references/*.md"
  - "doc/*.md"
  - "plans/*.md"
  - "README.md"
  - "README.de.md"
---

# ADR-0027: One home per topic; every unit fact carries its evidence

## Decision

- Each topic MUST have exactly one home (the "Where to find what" table in
  `CLAUDE.md`); other files link to it and MUST NOT restate it.
- `doc/references/UNIT_BEHAVIOUR.md` MUST describe only the unit, never the
  integration, and tag every statement: `[HB 6.3]`, `[MB p.7]`, `[T7]`,
  `[INFERRED]`, a link to the page of the vendor's website, or for a forum post its
  number: `[V#76]` (vendor), `[F#79]` (field report). A `V` tag MUST link to the
  post itself; its address is listed at the end of the file. One number MUST NOT
  stand for posts of two threads. What belongs on the page: ADR-0043.
- A post counts as a vendor post only from a user ID listed here:
  `Murphy08` on energiesparhaus.at. For any other forum or ID, the repository
  owner MUST confirm the ID first, and it is added here. Until then the post
  is a field report.
- Every cited forum post MUST have a dated row in `UNIT_EVIDENCE.md` §5.
- When vendor sources disagree (handbook, manual, plans, website, posts),
  neither wins by its date or kind. The conflict MUST be raised in an issue
  and resolved with the repository owner. Until then the statement MUST give
  both values with source and date, marked as an open conflict, and nothing
  may rest on either value as proven. The evidence MUST record the outcome
  and its reason.
- Exception: a vendor post newer than the document overrides it when the post
  says clearly that it corrects it. The post's row MUST say "corrects" and
  name the document and section. A newer post that only differs is a conflict.
- A vendor post MUST NOT back a fact as proven when it was worded as a guess,
  or when newer firmware or hardware may have changed the fact and no newer
  source or test confirms it. It goes to an issue or `plans/todo.md`.
- `doc/references/MODBUS_REGISTERS.md` MUST define registers only (no
  behaviour) in rows of the form ``| `0xHHHH` | dec | name |``, and MUST
  have a row for every `REG` in `const.py`.
- A hardware observation MUST add a `T` row to the test log
  (`UNIT_EVIDENCE.md` §2), update `UNIT_BEHAVIOUR.md` by ADR-0043 and
  remove the item from `plans/todo.md` (ADR-0038).
- A factory default MUST say whose: the handbook's or a tested unit's
  (`UNIT_EVIDENCE.md` §6).
- Decisions MUST be ADRs (ADR-0046, index `doc/adr/README.md`), not README
  or CLAUDE.md prose.
- The entity reference, `UNIT_BEHAVIOUR.md`, `UNIT_EVIDENCE.md`, `MODBUS_REGISTERS.md`, the
  user guide pages in `doc/` and the READMEs MUST describe the current state
  only: no earlier versions ("up to 0.9.4", "no longer", "used to", "was a
  number"), no explanation of why something that once existed is gone. That history belongs only in the
  CHANGELOG and the release notes (and in a retired ADR).

## Why

Unit behaviour was described in four places that had started to disagree. Code,
simulator and tests take their rules from the unit docs, so a wrong statement
becomes a wrong model. Vendor posts age, but vendor documents have errors too,
so a newer date alone settles no conflict.

Background, before changing or contradicting this: `doc/adr/accepted/0027-one-home-per-topic-and-evidence-for-unit-facts.md`
