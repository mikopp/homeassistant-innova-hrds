# Background of ADR-0006: A write takes or raises, and state is the unit's read-back

The decision is in its [rules](../../../.claude/rules/adr/0006-a-write-takes-or-raises-and-state-is-the-read-back.md) (ADR-0046).

## Context

`_write_registers` once returned `None` on every path, so a rejected write
looked like success. An immediate poll after each write read the pre-write
value, clobbered state, and cost three full cycles per HVAC mode change.
The unit does not always adopt a value verbatim (fan, ADR-0034), so an
optimistic state would show numbers the unit never took.

## Consequences

- Good: what Home Assistant shows is what the unit holds; failures surface
  as service errors.
- Bad: a change shows up one debounce (1.5 s) or one poll later.

## Confirmation

- `tests/ha/test_failures.py::test_rejected_write_raises`
- `tests/e2e/test_service_surface.py::test_rejected_write_is_a_home_assistant_error`
- `tests/ha/test_fan.py::test_no_optimistic_update_before_poll`

Writes exist only in the hub's `hub_writes.py` (`_write_registers`, `_sync_required_settings_locked`):

```sh
writes='\.(execute|(write_|mask_write_|readwrite_)(register|coil)s?)\('
test "$(grep -cE "$writes" custom_components/innova_hrds/hub_writes.py)" -eq 2
! grep -lE "$writes" custom_components/innova_hrds/*.py | grep -v '/hub_writes.py$'
```

## More information

`77f2aec` (writes raise, debounced refresh), `b1ca765` (no optimistic fan).
Write-only-what-changes: ADR-0023.
