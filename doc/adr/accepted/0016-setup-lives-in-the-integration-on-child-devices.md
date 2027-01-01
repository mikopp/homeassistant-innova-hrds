# Background of ADR-0016: Setup lives in the integration, on a linked setup device

The decision is in its [rules](../../../.claude/rules/adr/0016-setup-lives-in-the-integration-on-child-devices.md) (ADR-0046).

## Context

The first bring-up showed that a headless unit needs a dozen settings
reviewed (display priority, probes, enables, time programs, remote contact)
before it is safe to operate; a plain entity list buried them. Per-issue
problem sensors were tried in PR #31 and reverted to one sensor with
attributes.

## Consequences

- Good: the main device stays an operating surface; the setup device is a
  checklist.
- Bad: three devices per unit.

## Confirmation

- `tests/ha/test_config_flow.py::test_setup_and_installer_devices_hang_off_the_main_device`
- `tests/ha/test_headless.py::test_setup_check_lists_real_issues_until_fixed`
- `tests/wiring_check.py` "setup / config / operation grouping and gate"

## More information

PR #15 (setup device, gate), PR #23 (`via_device_id`), PR #31 (issues as
attributes). The gate itself: ADR-0012. The installer device: ADR-0017.
