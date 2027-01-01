---
name: new-plan
description: Plans a new or changed feature in plans/ and waits for approval before any code, and reduces, splits or closes an existing plan. Use before implementing a new feature or behaviour change (entity, guard, option, tool, test campaign), when asked to plan something, and when a plan has finished steps, has grown too large or is done. Not for small changes the owner asks for directly.
argument-hint: "<feature> | reduce <plan> | split <plan> | close <plan>"
---

# Plans: $ARGUMENTS

Rules: ADR-0038 (`.claude/rules/adr/`, loads with any plan). Homes of facts:
ADR-0027 and "Where to find what" in `CLAUDE.md`. Validator:
`python3 tests/plans_check.py`; run it after each workflow below.

## Create

Write the plan only; implement nothing until the owner approves it.

```
- [ ] 1. Check plans/ for an existing plan and plans/todo.md for open items on
        the subject
- [ ] 2. python3 tests/adr_check.py --for <files> and --topic <topics>: read
        the ADRs that apply
- [ ] 3. Write plans/<feature>.md with the content below
- [ ] 4. An item todo.md and the plan both cover: leave only a pointer in
        todo.md, or nothing if an open issue tracks it
- [ ] 5. Summarize the plan and wait for approval
- [ ] 6. Once approved: an issue that tracks the feature has the type Feature
        (/issue retype)
```

Content of a plan:

1. Goal and behaviour: what the user gets.
2. ADRs that govern the change, and any it contradicts. A contradiction needs
   a superseding ADR (`/adr`) as a step before the code.
3. Homes it will update (entity reference, `UNIT_BEHAVIOUR.md`, `UNIT_EVIDENCE.md`, register
   doc, READMEs, CHANGELOG, a new ADR, ...).
4. Numbered steps, each with a status tag and its dependencies. A hardware
   step names the `[INFERRED]` tag or `todo.md` item it settles.
5. A last step, on its own line: `N. [TODO] Close: per the new-plan skill.`
6. A `## Status` section: where the work stands and what comes next.

## Reduce

When a step or phase is done, or the plan is over the size warning:

1. List the confirmed facts and decisions in the finished part.
2. Write each into its home and check it is there. An unconfirmed finding
   stays in the plan, marked as a hypothesis.
3. Collapse the part to one line: result and pointer or PR.
4. Update `## Status`, and links to headings that are gone (grep the plan's
   filename).

## Split

Only if the plan is still over the warning after reducing it.

1. `plans/<feature>.md` becomes the master: goal, the ordered sub-plans with
   file names, dependencies and state, decisions that bind all of them,
   `## Status`, `Close:`.
2. Each `plans/<feature>-<part>.md` starts with `Master: plans/<feature>.md`,
   is a complete plan by itself (see Create) and does not contradict the
   master. Its Close step also ticks it off in the master.
3. Move text, do not copy it; fix pointers to the moved headings.

## Close

1. Run `/adr check` over everything the plan changed, also parts merged in
   earlier PRs (give it the commit before the first one as base). Check by topic,
   not only the ADRs that loaded or that the plan names. Fix each violation or
   supersede the ADR (ask the owner); record a decision made on the way as an
   ADR. Do not close with one open.
2. Reduce every part (above), so no fact lives only in the plan.
3. Move what is still open elsewhere: a hardware question to `plans/todo.md`
   unless an open issue tracks it, a bug to an issue
   (ADR-0037, `/issue` skill). Ask the owner before dropping any of it.
4. `git grep <plan file name>`: point each hit (docs, ADRs, code and test
   comments, the master) at the new home or remove it.
5. Check the sizes of what grew, `git rm` the plan file (the other checks list
   files from the git index), run the validator.
