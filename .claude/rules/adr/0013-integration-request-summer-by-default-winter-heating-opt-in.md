---
status: accepted
date: 2026-10-21
decision-makers: mikopp
topics: [requests, season]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/hub_{checks,const,guards,readings,state}.py"
  - "custom_components/innova_hrds/{climate,select,binary_sensor,config_flow}.py"
---

# ADR-0013: The integration request cools in summer; winter heating is opt-in and the unit's own is reported

## Decision

- Turning INT on (`integration_request`, 1139) MUST be refused unless
  `hub.active_season` is summer, or `allow_winter_heating` (default off) is
  on and the circuit is not brine (ADR-0014). Unknown season counts as not
  summer. Turning it off is never refused by these guards.
- Turning INT on MUST be refused while PG02 (`integration_available`) reads
  off; the climate entity then offers no Cool/Heat.
- A season change to winter MUST be refused while an INT request is active
  and winter heating is not allowed.
- The season MUST be written only as HB04 (1825) = 4 summer / 3 winter
  (`select.season`); other values raise AL25.
- The season for every guard and for the climate entity is
  `hub.active_season`: the prefix of `mode_status` (1110), else
  `operating_mode` (1583).
- `allow_winter_heating` governs only Home Assistant's own requests. The
  unit's own winter heating (room temperature source + PG02, below
  SEtH − PF12) MUST be reported, not hidden: `binary_sensor.automatic_heating`
  and the setup issues `unit_heats_on_its_own`,
  `unit_heats_on_its_own_on_brine`, `winter_heating_without_integration`
  (silenced below `AUTO_HEATING_NEGLIGIBLE_BELOW`). A winter INT set
  elsewhere MUST be shown as heating whatever the option says.

## Why

INT cools in summer but heats in winter: a user who asks for cooling must not
get heat after a season change. The option cannot stop the heating the unit
starts by itself, so that has to be shown.

Background, before changing or contradicting this: `doc/adr/accepted/0013-integration-request-summer-by-default-winter-heating-opt-in.md`
