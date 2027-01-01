---
status: accepted
date: 2026-11-13
decision-makers: mikopp
topics: [dependencies]
paths:
  - "custom_components/innova_hrds/manifest.json"
  - "hacs.json"
  - "requirements_test.txt"
  - "tests/e2e/requirements.txt"
  - ".github/ha-versions/Dockerfile"
  - ".github/dependabot.yml"
---

# ADR-0004: Home Assistant and pymodbus versions follow Home Assistant

## Decision

- The minimum Home Assistant release is the one in `hacs.json`
  (`homeassistant`); code MAY use any API of that release and MUST NOT use
  one it deprecates.
- `manifest.json` MUST require `pymodbus>=X`, X being the pymodbus that
  minimum release ships; MUST NOT pin `==` (hassfest rejects an exact pin on
  a package Home Assistant depends on).
- The test layers MUST run one Home Assistant release:
  `pytest-homeassistant` in `requirements_test.txt` (its version number is
  the Home Assistant release it installs) and the image in
  `.github/ha-versions/Dockerfile` are bumped together, patch included, and
  the tests pin exactly the pymodbus that release ships.
- pymodbus MUST NOT be bumped on its own (Dependabot ignores it).
- A deprecation Home Assistant reports for this integration is a test
  failure, in both layers.

## Why

The integration runs on the pymodbus that Home Assistant installs; testing
against another version tests something users never run.

Background, before changing or contradicting this: `doc/adr/accepted/0004-home-assistant-and-pymodbus-versions-follow-home-assistant.md`
