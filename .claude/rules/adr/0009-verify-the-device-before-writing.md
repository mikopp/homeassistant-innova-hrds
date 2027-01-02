---
status: accepted
date: 2026-10-19
decision-makers: mikopp
topics: [config, modbus-writes]
paths:
  - "custom_components/innova_hrds/identity.py"
  - "custom_components/innova_hrds/config_flow.py"
  - "custom_components/innova_hrds/const.py"
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub_{const,readings}.py"
  - "scripts/hrds_parameters.py"
---

# ADR-0009: Verify the device is an HRDS+ before writing anything

## Decision

- `async_setup_entry` MUST call `identity.verify_device` before the first
  read cycle (whose headless sync may write), and the config and options
  flows MUST call it before saving a host, port or unit id.
- It MUST require FC 43/14 vendor `EVCO` (`EXPECTED_VENDOR`) and a product
  code starting `EPB9` (`EXPECTED_PRODUCT_PREFIX`), and the four status
  registers holding documented enum values. When the gateway does not
  forward FC 43, the register fingerprint alone decides.
- A wrong device MUST raise `ConfigEntryError` (flow error `wrong_device`);
  no answer MUST raise `ConfigEntryNotReady` (flow error `cannot_connect`).
- The identity feeds the device registry (`model_id`, `sw_version`) and the
  diagnostic *Firmware* sensor (`revision`, unknown when FC 43 carries none).
  It is read once at setup; a firmware update shows after a reload. MUST NOT
  poll FC 43 periodically.
- MUST NOT loosen the product prefix without a dump from another variant.

## Why

The integration writes configuration as soon as it connects. A wrong IP or unit
id behind a shared gateway would write it into another device.

Background, before changing or contradicting this: `doc/adr/accepted/0009-verify-the-device-before-writing.md`
