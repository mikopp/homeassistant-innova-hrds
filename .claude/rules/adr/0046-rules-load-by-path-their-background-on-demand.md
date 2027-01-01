---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [docs]
supersedes: [ADR-0001]
paths:
  - "doc/adr/*.md"
  - "doc/adr/accepted/*.md"
  - ".claude/rules/adr/*.md"
  - ".claude/rules/adr-topics.md"
  - ".claude/skills/adr/**"
  - "tests/adr_check.py"
  - "tests/test_adr_check.py"
  - "**/CLAUDE.md"
---

# ADR-0046: An ADR's rules load by path, its background is read on demand

## Decision

- MUST record every architecture decision (a choice with a reason that code
  must keep honouring) as an ADR from `.claude/skills/adr/template.md`:
  frontmatter (`status`, `date`, `decision-makers`, `topics`, `paths`,
  optional `supersedes` / `revives`), then `## Decision`, `## Why`,
  `## Context`, `## Consequences`, `## Confirmation`.
- An accepted ADR MUST be two files of the same name. The **rules** in
  `.claude/rules/adr/`, loaded by `paths`: frontmatter, title, `## Decision`,
  `## Why` and the path of its background. The **background** in
  `doc/adr/accepted/`, which nothing loads: every other section. Text MUST be
  in one of the two, never both.
- A proposed or retired ADR MUST be one complete file (ADR-0029). `--fix`
  divides it when it is accepted and joins it again when it is retired.
- `## Decision` MUST be a list of RFC 2119 rules naming code symbols, complete
  enough to follow without the background. `## Why` MUST say in at most
  300 characters what goes wrong without the rules.
- Before changing, superseding or contradicting a decision, or when a rule is
  unclear or does not seem to fit, an agent MUST read its background. A change
  that contradicts an accepted ADR MUST NOT be made without a superseding one.
- `paths` MUST cover the file that defines each code symbol `## Decision`
  names, and each integration or script file that cites the ADR.
  `tests/adr_check.py` checks both; a name that is only mentioned goes in
  `SCOPE_EXCEPTIONS`, with the reason.
- `## Confirmation` MUST say how the decision is checked: test ids and/or an
  `sh` block that exits 0 while it holds.
- An ADR is about its `topics` and binds the logic they name in any file.
  `paths` only decide when it loads by itself: an ADR that did not load MUST
  still be followed. Before adding logic on a topic, an agent MUST read the
  topic's ADRs that have not loaded.
- `.claude/rules/adr-topics.md` MUST stay generated (`--fix`) and load with
  any code, script, test or CI file.
- CLAUDE.md MUST NOT restate an ADR; it MAY cite one in a one-line invariant.
- A changed decision MUST be a new ADR that `supersedes` the old one; a
  clarification MAY edit an accepted ADR in place (bump `date`).

## Why

Loaded whole, an ADR is nearly half background, and less than half of what code
commits loaded was relevant. A scope that misses a file hides its rules: ten
ADRs did not load for constants they govern.

Background, before changing or contradicting this: `doc/adr/accepted/0046-rules-load-by-path-their-background-on-demand.md`
