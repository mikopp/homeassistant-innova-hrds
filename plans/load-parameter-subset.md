# Load a subset of parameters: what is left

The program is built: `scripts/hrds_load.py` sets a few configuration
parameters from a JSON file. Its rules are in ADR-0041, its use in
[Load a few values](../doc/parameter-backup.md#load-a-few-values), the first values
to load in [`VENDOR_PARAMETERS.md`](../doc/references/VENDOR_PARAMETERS.md#the-table-of-february-2026).
The owner keeps the value file itself; it is not in the repository.

## Status

2026-12-28: approved by the owner, plain settings allowed (ADR-0041); steps 1 to 7 done, tested only against the simulator. Next: step 8, the
owner's, on the reference unit.

## Steps

1. [DONE] ADR, program, tests and documents (steps 1 to 7): ADR-0041.
8. [TODO] Hardware, owner: backup, dry run, then `--apply` on the reference
   unit. Recommended: a copy of the file without PE04 and PS01, which the
   start-delay test of
   [#95](https://github.com/mikopp/homeassistant-innova-hrds/issues/95) needs
   unchanged. Settles the `todo.md` items "Reference unit parameter set" and
   "`restore --apply` on a real unit" (same write code); add a `T` row and
   drop "tested only against a simulated unit" from the user page.
9. [TODO] Hardware, owner, summer: a dehumidify run of over 2 hours with PE32
   at 255 min. If the compressor runs past the 92 to 94 minutes of T34, the
   [INFERRED] on PE32 in `UNIT_BEHAVIOUR.md` §10 is settled. Depends on 8.
10. [TODO] Hardware, owner: PE04 and PS01 after the test of #95, if left out in
    step 8. Depends on 8 and #95.
11. [TODO] Close: per the new-plan skill.
