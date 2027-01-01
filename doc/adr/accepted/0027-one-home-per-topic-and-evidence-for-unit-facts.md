# Background of ADR-0027: One home per topic; every unit fact carries its evidence

The decision is in its [rules](../../../.claude/rules/adr/0027-one-home-per-topic-and-evidence-for-unit-facts.md) (ADR-0046).

## Context

Unit behaviour was described in four places that had started to disagree
(PC08's default, the PH10 cap, passive airflow). Code, simulator and tests
take their rules from these files (the simulator reads the register table),
so a wrong statement becomes a wrong model.

Vendor posts age, but vendor documents have errors too (the Modbus manual
does), so a newer date alone does not settle a conflict. Example: Murphy08
gave 7–25 °C water in June 2026, the handbook of December 2026 says 10–25 °C;
the owner chose the handbook's range as the safer one (#109).

## Consequences

- Good: one edit per fact; every claim can be traced or is marked a guess.
- Bad: answering a question can take a hop through a link; a conflict waits
  for the owner's decision.

## Confirmation

- `tests/wiring_check.py` "register addresses match the reference doc", "vendor
  posts are linked"

```sh
grep -q "Only the unit" doc/references/UNIT_BEHAVIOUR.md
! grep -inE "\b(up to|until|since) 0\.[0-9]|\bno longer\b|\bused to\b|\bformerly\b|\bwas a number\b" doc/entity-reference.md doc/references/UNIT_BEHAVIOUR.md doc/references/MODBUS_REGISTERS.md doc/setup.md doc/using.md doc/water-and-brine.md doc/fan-and-airflow.md doc/troubleshooting.md doc/parameter-backup.md README.md README.de.md
```

## More information

PR #40 (UNIT_BEHAVIOUR.md, `doc/references/`).
