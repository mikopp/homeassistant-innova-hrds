---
status: accepted
date: 2026-12-29
decision-makers: mikopp
topics: [entities, config, modbus-reads]
paths:
  - "custom_components/innova_hrds/installer_params.py"
  - "custom_components/innova_hrds/button.py"
  - "custom_components/innova_hrds/__init__.py"
  - "custom_components/innova_hrds/hub.py"
  - "custom_components/innova_hrds/hub_{polling,readings,writes}.py"
  - "custom_components/innova_hrds/const.py"
---

# ADR-0017: The installer menu is opt-in, never polled, and never dangerous

## Decision

- The installer device MUST be opt-in: option `installer_device`, default
  off, offered only in the options flow. Turning it off MUST remove the
  device and its entities.
- Installer registers (`INSTALLER_KEYS`) MUST NOT be part of the regular
  poll (`_poll_keys`), and no poll block may span one. They are read at
  setup, on `button.refresh_installer`, and one register after its write;
  `sensor.installer_last_read` shows when. With the option off only
  `INSTALLER_LOGIC_KEYS` (PC07, PC08, PU08, PF12, PU11, PU12, and
  the input allocations `TACHOMETER_ALLOCATION_KEYS` of ADR-0033) are read,
  once at setup.
- MUST NOT expose passwords (PSd*), PH15 (restore factory defaults) or PH18
  (clear alarm history). Link settings, I/O allocation, PE05 and test mode
  MUST be read-only. MUST NOT add registers above 1900, nor
  parameters the HRDS+ does not use (ADR-0042).
- Rows live in `installer_params.py` (code, kind n/s/r, enabled by default),
  their registers in `registers.py`, their names in `translations/*.json`,
  and `MODBUS_REGISTERS.md` §6 to §8 list them (kept in sync by ADR-0040).

## Why

Polling about 240 installer registers made 120-register blocks the gateway
never answered: 0.9.0 never loaded on a real unit. Changing link settings cuts
the connection. Passwords, factory reset and clearing the alarm history are
destructive; registers above 1900 are unverified.

Background, before changing or contradicting this: `doc/adr/accepted/0017-installer-menu-opt-in-never-polled.md`
