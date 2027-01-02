---
status: accepted
date: 2026-10-20
decision-makers: mikopp
topics: [state]
paths:
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_{polling,readings,writes}.py"
  - "custom_components/innova_hrds/entity_common.py"
---

# ADR-0005: An entity is unavailable or unknown rather than stale

## Decision

- Register-backed entities MUST be unavailable while the last poll failed
  (`hub.last_update_success`) and while their key is missing from
  `hub.data`. The hub MUST notify listeners after a failed poll too.
- A register that stops answering (per-register fallback) MUST be popped
  from `hub.data`, never keep its last value.
- Entities without a key in `ENTITIES_DICT` (climate, fan, computed sensors)
  MUST take availability from poll health alone (the special case in
  `HubBackedEntity.available`); without it they are unavailable forever.
- An enum value the map does not know MUST decode to `None` (unknown) with a
  warning, never to an invented option.
- Setup MUST read the unit before creating entities (`ConfigEntryNotReady`
  when it does not answer), and entities MUST publish that primed read-back
  when added.

## Why

A dead gateway looked like a healthy one: the hub kept the old values, and
templates and automations trusted them.

Background, before changing or contradicting this: `doc/adr/accepted/0005-unavailable-rather-than-stale.md`
