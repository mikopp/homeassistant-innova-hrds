# Background of ADR-0017: The installer menu is opt-in, never polled, and never dangerous

The decision is in its [rules](../../../.claude/rules/adr/0017-installer-menu-opt-in-never-polled.md) (ADR-0046).

## Context

0.9.0 never loaded on a real unit: ~240 installer registers made the poll
read 120-register blocks the gateway never answered (PR #28). Changing link
settings cuts the connection; the excluded parameters are destructive.
Registers above 1900 are unverified, and one bad address forces a block onto
the per-register fallback.

## Consequences

- Good: the poll stays small; nothing destructive is one click away.
- Bad: installer values are as old as their last read.

## Confirmation

- `tests/ha/test_installer.py::test_off_by_default_and_not_offered_at_first_install`
- `tests/ha/test_installer.py::test_regular_poll_never_reads_installer_registers`
- `tests/ha/test_installer.py::test_write_reads_back_only_that_register`

```sh
! grep -E '\("(PSd[0-9]*|PH15|PH18)",' custom_components/innova_hrds/installer_params.py
! grep -E '\("(PE05|PT[0-9]+)", "[ns]"' custom_components/innova_hrds/installer_params.py
python3 -c "import runpy,sys; d='custom_components/innova_hrds/'; r=runpy.run_path(d+'registers.py')['register']; p=runpy.run_path(d+'installer_params.py')['INSTALLER_PARAMS']; sys.exit(any(r(row[0]).address>1900 for row in p))"
```

## More information

PR #15 (installer device), PR #28 (opt-in, never polled), PR #37 (PF12
as a logic key).
