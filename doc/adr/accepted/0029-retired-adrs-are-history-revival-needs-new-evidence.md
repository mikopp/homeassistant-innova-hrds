# Background of ADR-0029: Proposed and retired ADRs are history; reviving one needs new evidence

The decision is in its [rules](../../../.claude/rules/adr/0029-retired-adrs-are-history-revival-needs-new-evidence.md) (ADR-0046).

## Context

Superseded decisions go wrong again when nobody remembers why they were
dropped: asserting the Modbus enables (ADR-0003) and showing the commanded fan
speed (ADR-0007) were each reasonable and each reversed after a failure. But
history files read during normal work cost tokens and invite following a
retired rule. Reading is cheap only when it is a digest on demand.

## Considered options

- Retired ADRs under `.claude/` with `paths` removed: any `.md` there loads.
- Hard `deny` on both folders: also blocks the recording flow; `ask` leaves
  the user in control.
- Auto-detecting revival: topics overlap too often (successors, siblings);
  the challenge stays a skill step with a checked record.

## Consequences

- Good: history costs nothing in normal work and cannot be silently undone.
- Bad: `ask` covers the Read tool only; Grep, Glob and Bash are not gated
  (checked), so the rule above is what holds there.

## Confirmation

```sh
python3 -c "import json; a=json.load(open('.claude/settings.json'))['permissions']['ask']; assert any('adr/proposed' in r for r in a) and any('adr/superseded' in r for r in a)"
python3 tests/adr_check.py --history --topic modbus-writes | grep -q "ADR-0003"
```

## More information

Superseding flow and the challenge wording: `.claude/skills/adr/SKILL.md`.
Layout: ADR-0046.
