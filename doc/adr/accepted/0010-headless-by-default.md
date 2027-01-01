# Background of ADR-0010: Headless by default; PH01 and HA00 are the only settings written unasked

The decision is in its [rules](../../../.claude/rules/adr/0010-headless-by-default.md) (ADR-0046).

## Context

Without a display, PH01 = 1 keeps the unit OFF by display forever (an OFF
from any source beats a Modbus ON), and HA00 ≠ 0 makes it wait for room T/H
from a display that is not there (handbook 5.1). The unit keeps both across
a power cycle (`UNIT_BEHAVIOUR.md` §4.5, T7), so in steady state the sync
writes nothing; it only repairs a setting changed elsewhere. After PH01 = 0
the real unit still read `off_by_display` until the first Modbus ON (T7).

## Consequences

- Good: a headless unit works without the user knowing PH01/HA00.
- Bad: a user who sets PH01 = 1 on a headless unit has it reset; the
  matching setup switch says so.

## Confirmation

- `tests/ha/test_headless.py::test_first_connect_writes_required_settings`
- `tests/ha/test_headless.py::test_headless_setting_the_unit_does_not_keep`
- `tests/ha/test_headless.py::test_polling_writes_nothing_while_the_unit_keeps_its_settings`
- `tests/ha/test_headless.py::test_headless_unit_stuck_off_by_display_says_how_to_start_it`
- `tests/ha/test_display.py::test_display_settings_left_alone`

## More information

PR #15 (headless), PR #31 (`unit_waiting_for_first_on`), PR #39 / #41
(same-poll judgement, cap). Write budget: ADR-0023. Enables: ADR-0022.
PU11, written only with a request the user raises and after opt-in: ADR-0045.
