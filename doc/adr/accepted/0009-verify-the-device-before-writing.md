# Background of ADR-0009: Verify the device is an HRDS+ before writing anything

The decision is in its [rules](../../../.claude/rules/adr/0009-verify-the-device-before-writing.md) (ADR-0046).

## Context

The integration writes configuration registers (ADR-0010) as soon as it
connects. A wrong IP or a wrong unit id behind a shared RS-485 gateway would
write them into another device. The reference unit reports `EVCO` /
`EPB9ORSINDEU` / `V01.00.09.02`; other variants are unconfirmed
(`plans/todo.md`). At least three firmware states are in the field (vendor,
[V#68](https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#926662)), so the revision is shown where users see it
and can report it.

## Consequences

- Good: no write ever reaches a foreign device.
- Bad: an HRDS+ variant with another product code is refused until the
  prefix is widened.

## Confirmation

- `tests/ha/test_config_flow.py::test_user_flow_wrong_vendor`
- `tests/ha/test_config_flow.py::test_user_flow_wrong_fingerprint_without_fc43`
- `tests/ha/test_config_flow.py::test_user_flow_without_fc43_uses_fingerprint`
- `tests/ha/test_config_flow.py::test_setup_fails_on_wrong_device`
- `tests/e2e/test_install_and_flow.py::test_flow_wrong_device`
- `tests/ha/test_config_flow.py::test_firmware_sensor_shows_the_identity_revision`
- `tests/ha/test_config_flow.py::test_firmware_sensor_unknown_without_fc43`

## More information

PR #15, first bring-up on a real HRDS+ 30 R.
