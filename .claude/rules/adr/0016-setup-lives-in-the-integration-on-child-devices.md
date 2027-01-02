---
status: accepted
date: 2026-10-20
decision-makers: mikopp
topics: [entities, config]
paths:
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/entity_common.py"
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub_{checks,const}.py"
---

# ADR-0016: Setup lives in the integration, on a linked setup device

## Decision

- Setup MUST be possible from Home Assistant after connect: the
  `setup_check` sensor (`ok` / `attention`) with its issue list and `to_fix`
  attribute, derived from the read-back by `_compute_setup_issues`. Issues
  MUST be attributes of that sensor, not one entity per issue.
- Each entity key MUST be in at most one of `SETUP_KEYS` (on the `-setup`
  child device), `CONFIG_KEYS`, `DIAGNOSTIC_KEYS` (entity categories via
  `entity_category_for`); in none, it is operational on the main device.
- Child devices (`SETUP_DEVICE_SUFFIX`, `INSTALLER_DEVICE_SUFFIX`) MUST be
  registered in `async_setup_entry`, parent first, and linked with
  `via_device_id` (not the deprecated `via_device`).
- `unique_id` MUST be `<entry_id>-<key>`, so moving a key between devices
  keeps the entity and its history.

## Why

A headless unit needs a dozen settings reviewed before it is safe to operate,
and a plain entity list buried them. One problem sensor per issue was tried and
reverted to one sensor with attributes.

Background, before changing or contradicting this: `doc/adr/accepted/0016-setup-lives-in-the-integration-on-child-devices.md`
