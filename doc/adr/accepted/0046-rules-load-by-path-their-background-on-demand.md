# Background of ADR-0046: An ADR's rules load by path, its background is read on demand

The decision is in its [rules](../../../.claude/rules/adr/0046-rules-load-by-path-their-background-on-demand.md) (ADR-0046).

## Context

ADR-0001 loads each ADR whole. Replaying the last 50 commits of main (38
without dependency bumps and releases) against the 39 accepted ADRs:

- A commit's files load 38 KB of ADRs on average, 78 KB if it touches
  `__init__.py`. Less than half of what code commits load is relevant.
- With only the decisions loaded it is 21 KB and 41 KB (-46 %, -48 %).
  Splitting `__init__.py` alone saves 7 % and 16 %, because the other files of
  a commit load the same ADRs.
- Ten ADRs (0009 to 0014, 0018, 0022 to 0024) name constants in `const.py`
  without loading for it; five commits edited an accepted ADR without ADR-0001.

A partial read loads the whole rule; Grep does not load it (checked on Claude
Code 2.1.358), nor does a `sed -i` edit (its documentation).

## Considered options

- Loading by topic alone: `sensor.py` would load 22 KB instead of 1.5,
  `number.py` 29 instead of 6, most of it about other parts of the topic.
- Narrower `paths`: the files are broad, not the scopes; cutting hides rules.
- A hook that picks ADRs by function: fires after the change is planned.
- Rules generated from a complete ADR: every rule exists twice.

## Consequences

- Good: a third less ADR text per commit (40 to 27 KB in the same replay, with
  ADR-0045). With the hub split into modules since, 25 KB; an edit in one of
  them loads 6 to 15 KB instead of the 33 KB of the old `__init__.py`.
- Good: a missing scope fails the lint workflow.
- Bad: two files per accepted ADR.
- Bad: new logic that no ADR names still depends on the topic map and
  `/adr check`.

## Confirmation

- `tests/test_adr_check.py::test_fix_divides_an_accepted_adr`
- `tests/test_adr_check.py::test_fix_joins_a_retired_adr_and_loses_nothing`
- `tests/test_adr_check.py::test_why_is_short_and_not_empty`
- `tests/test_adr_check.py::test_paths_must_cover_a_symbol_the_decision_names`
- `tests/test_adr_check.py::test_paths_must_cover_a_file_that_cites_the_adr`

```sh
grep -q "python3 tests/adr_check.py" .github/workflows/lint.yaml
```
