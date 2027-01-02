---
status: accepted
date: 2027-01-01
decision-makers: mikopp
topics: [modbus-writes, config]
paths:
  - "custom_components/innova_hrds/{const,hub}.py"
  - "custom_components/innova_hrds/hub_{checks,const,polling,writes}.py"
  - "custom_components/innova_hrds/config_flow.py"
---

# ADR-0010: Headless by default; PH01 and HA00 are the only settings written unasked

## Decision

- The `has_display` option (default off) says whether a CNU2 display is
  fitted; no register reports that.
- Without a display the hub MUST keep PH01 (1777) = 0 and HA00 (1803) = 0
  (`HEADLESS_SETTINGS`). These are the only registers the integration
  writes on its own. With `has_display` on it MUST leave them alone.
- `_sync_required_settings_locked` MUST judge them on the same poll's
  read-back, write only one that was read and reads wrong, read the poll
  again after a write, and stop after `REQUIRED_SETTING_MAX_WRITES` (3)
  polls in a row until it reads back right or the entry reloads.
- The sync is configuration, not a request: it writes through the client
  directly and is not subject to the operation gate (ADR-0012).
- A headless unit that still reads `off_by_display` after the settings hold
  MUST be reported (`unit_waiting_for_first_on`), not written to.

## Why

Without a display, PH01 = 1 keeps the unit off forever, whatever Modbus
requests, and HA00 other than 0 makes it wait for readings from a display that
is not there.

Background, before changing or contradicting this: `doc/adr/accepted/0010-headless-by-default.md`
