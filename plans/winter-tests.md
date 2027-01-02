# Winter tests: what the reference unit can answer without a request

For the owner, on the reference unit (HRDS+ 30 `R` `DC`, headless, on brine). In
winter no dehumidify or integration request may run: the compressor on cold
brine can freeze the register ([`UNIT_BEHAVIOUR.md` §3.7](../doc/references/UNIT_BEHAVIOUR.md#37-dehumidify-in-winter)).
Every test here works without one, and all but step 10 with the unit OFF.

**What it gives the integration:** two open issues answered, the guards and the
season switch confirmed on hardware, possibly faster polling. Left out: tests
that only concern registers the integration does not use, and everything that
needs a request (it stays in [`todo.md`](todo.md), [`fan-speed-tests.md`](fan-speed-tests.md) and the issues).

## Status

2027-01-02: steps 1 and 3 done. Step 2 looked at in the history, not settled: the branch's
shut-off valve is closed. Next: step 2's open points, then step 4.

The commands were tried against the simulated unit only.

## Rules

* **Never write 1139 or 1140** (the requests), and never close the `DEU` or
  `INT` contact.
* **No commands from two sides.** Steps 4 to 8 use a Modbus tool, which bypasses
  every guard of the integration. Disable the integration for them (*Settings →
  Devices & services → hej.luft HRDS+ Dehumidifier → ⋮ → Disable*) and enable it afterwards.
* **If [1104](../doc/references/MODBUS_REGISTERS.md#reg-1104) reads 5 (ON) where the step expects OFF:** `w 1778 1`, then `w 1105 0`,
  and stop. The OFF alone is ignored while [PH02](../doc/references/MODBUS_REGISTERS.md#ph02) is 0.
* Note each value before you write it, and restore **that** value. The values
  below are the last known ones. Run each step once: most writes go to
  permanent memory (ADR-0023).

## Commands

Needs `mbpoll` (Debian/Ubuntu: `apt install mbpoll`) and, for steps 1, 8 and 10,
the setup of [`parameter-backup.md`](../doc/parameter-backup.md#what-you-need). In the repository folder:

```
HOST=192.168.1.50   # your gateway
PORT=502            # as in the integration
ri() { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 3 -r $1 -c ${2:-1} $HOST; }   # read status
rh() { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 4 -r $1 -c ${2:-1} $HOST; }   # read setting
w()  { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 4 -r $1 $HOST $2; }           # write one
```

"Written 1 references" means accepted; "Illegal data value" or "Slave device or
server failure" means refused. Both are results, a time-out is not: try again.

## Steps

### 1. [DONE] Prepare

2027-01-02: unit OFF (1104 = 2), no request, [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off; 353
parameters saved to `before.json` in the repository folder (not committed), which step 8 needs.

### 2. [IN_PROGRESS] Does brine flow through the idle unit? ([#122](https://github.com/mikopp/homeassistant-innova-hrds/issues/122))

Reads only, unit OFF, integration on. Method and result tables are in the issue.

1. In one history graph, over a cold day with several heat pump runs: [*Water
   temperature*](../doc/entity-reference.md#water-temperature), the heat pump's status, its brine supply and return
   temperatures, and the MVHR's supply air.
2. Judge 501 against the supply air too: without flow it follows that air
   ([T18](../doc/references/UNIT_EVIDENCE.md#t18)), which can look like brine.
3. Export the data to the issue.

**If 501 falls with every heat pump run,** close **one** shut-off valve of the
branch, and skip step 10 until it is open again.

2027-01-02: one shut-off valve of the branch is closed, so data since then cannot show
flow. From 8 to 14 November 2026 the water stayed about 22.4 to 23.2 °C through heat
pump runs, apart from sharp dips with colder supply air. Hypotheses: the valve was
still open then, and the dips are the unit itself running; if both hold, there is no
noticeable flow. Open: when the valve was closed, and what ran at the dips. No brine
temperatures were found in Home Assistant.

*Use:* decides whether the [*Water circuit check*](../doc/entity-reference.md#water-circuit-check) gets `flow_while_pump_off`, and its
threshold.

### 3. [DONE] Season back to summer

2027-01-02: works both ways, the unit is back in winter (T45). Showing the chosen season
at once: [#163](https://github.com/mikopp/homeassistant-innova-hrds/issues/163).

### 4. [TODO] Largest block the gateway answers (`todo.md` §7)

Reads only, integration disabled. All registers of the range are documented.

1. `rh 1499 10`, then with 16, 32, 64, 84, 100 and 120 instead of 10. Each twice.
2. Note the largest size that answers both times, and whether larger ones time out
   or return an error.

The 120-register read that failed ([T9](../doc/references/UNIT_EVIDENCE.md#t9)) was made before *Modbus Polling* was turned off on
the gateway ([T44](../doc/references/UNIT_EVIDENCE.md#t44)). Hypothesis: that was the cause.

*Use:* `C_MAX_BLOCK` in `hub_const.py`. Other gateways may allow less, so a higher
cap relies on the hub halving a block that is not answered.

### 5. [TODO] Scale of PM88 ([#130](https://github.com/mikopp/homeassistant-innova-hrds/issues/130))

Integration disabled. No potentiometer is connected, so the value has no effect. Needs no
display, unlike the test in the issue. Hypothesis: the unit refuses values outside ±10 %, as it
did for [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) ([T27](../doc/references/UNIT_EVIDENCE.md#t27)).

1. `rh 1624` (expected 0).
2. `w 1624 11`, `rh 1624`. If it was accepted: `w 1624 1001`, `rh 1624`.
3. `w 1624 0`, `rh 1624`.

| 11 | 1001 | Result |
|---|---|---|
| refused, or reads 10 | not tried | ×1, the entity is right |
| accepted | refused, or reads 1000 | ×0.01, the entity is wrong by a factor of 100 |
| accepted | accepted | no range check, still open |

*Use:* the entity *PM88 Fan potentiometer offset* and the range in `registers.py`.

### 6. [TODO] Is a command ignored while its enable is off? (`todo.md` §1)

Integration disabled, unit OFF. Uses on/off, because it is the one command that runs
no compressor. Settles the first half of the `[INFERRED]` in `UNIT_BEHAVIOUR.md`
§4.3.

1. `rh 1778` (expected 1), then `w 1778 0`.
2. `w 1105 1`. Wait 60 s. `ri 1104` and `rh 1105`.
3. **First** `w 1105 0` and check `rh 1105` reads 0, **then** `w 1778 1`.
4. After 60 s `ri 1104` must still read OFF.

Expected: 1104 stays OFF. Note what 1105 read in step 2: 1 means that the command is
kept, which step 10 then tests; 0 or a refusal means that it is not.
If 1105 does not go back to 0 in step 3, leave PH02 at 0 and stop.

*Use:* the guard that refuses an enable while a command is latched
(`check_write_allowed`) rests on it.

### 7. [TODO] What does an unused DEU or INT input read? (`todo.md` §7)

Integration disabled, unit OFF. Taking the function away from an input raises no request.

1. `rh 1809 2` (expected 6 and 8) and `ri 257`.
2. `w 1809 0`, `w 1810 0`, wait 10 s, `ri 257`.
3. `w 1809 6`, `w 1810 8`, `rh 1809 2`, `ri 257`: as in 1.

DEU is `(value >> 4) & 3`, INT is `(value >> 6) & 3`. In the factory dump both read 0 and the
unused inputs read 2 (257 = 43521). Hypothesis: both read 2 in step 2.

*Use:* if so, `sources` of [*Dehumidify request active*](../doc/entity-reference.md#dehumidify-request-active) stays unknown on a unit without
these inputs, and `_contact_closed` in `hub_state.py` should read 2 as "not closed".

### 8. [TODO] `hrds_parameters.py restore --apply` (`todo.md` §7)

Integration disabled, unit OFF. Changes the evaporator dead band ([PU12](../doc/references/MODBUS_REGISTERS.md#pu12)) from 1.0 to
1.1 °C and back.

```
sed '/PU12/,/}/s/"raw": [0-9]*/"raw": 11/' before.json > changed.json
python3 scripts/hrds_parameters.py $HOST --port $PORT restore changed.json           # dry run
python3 scripts/hrds_parameters.py $HOST --port $PORT restore changed.json --apply
python3 scripts/hrds_parameters.py $HOST --port $PORT restore before.json --apply
python3 scripts/hrds_parameters.py $HOST --port $PORT restore before.json
```

The dry run must list **only** PU12; otherwise stop, an earlier step was not
restored. The last line must say "Nothing to write". Do not use `--include-serial`.

*Use:* the program is released and its restore never wrote to a real unit. A full
restore of every parameter stays open until a firmware update.

### 9. [TODO] OFF/OFF contact, and OFF beats ON (`todo.md` §1, §7)

Integration on. **230 V is on the same terminal strip: switch the unit's supply off at the
breaker before you open it, and close it before you switch on again.**

1. Supply off. Remove the factory bridge from `OFF/OFF`. Supply on.
2. [*Remote on/off contact closed*](../doc/entity-reference.md#remote-on-off-contact-closed) should read off. Note [*Unit status*](../doc/entity-reference.md#unit-status) (1104).
3. Turn [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) on and [*Unit on/off request*](../doc/entity-reference.md#unit-on-off-request) on. Wait 60 s: 1104 must
   not read ON.
4. Turn the request **off**, check after 60 s that it reads off, and turn
   [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off.
5. Supply off, refit the bridge, supply on. The contact reads on again, the unit
   stays OFF.

Modbus OFF against a closed contact is already seen ([T14](../doc/references/UNIT_EVIDENCE.md#t14)).

*Use:* that sensor's meaning is marked as unverified in the entity reference.

### 10. [TODO] Short time in standby (`todo.md` §1, [#124](https://github.com/mikopp/homeassistant-innova-hrds/issues/124))

**Optional.** Needs steps 2 and 6. Skip it while the branch's shut-off valve is closed. Each switch-on pumps brine through the unit for about
1.5 minutes ([T13](../doc/references/UNIT_EVIDENCE.md#t13)); the handbook advises OFF in winter on brine. Only with the
brine supply at 5 °C or more (a margin chosen here, not from a source) and the MVHR
running. **Switch off at once** if the water (501) falls below 3 °C or AL16 appears.

1. Integration disabled. `rh 1139 2` must read 0 and 0. In a second terminal:
   `python3 scripts/diagnose_hrds.py $HOST --port $PORT --no-snapshot --watch 900 --interval 2`
2. Only if 1105 read 1 in step 6: `w 1778 0`, `w 1105 1`, wait 60 s, `w 1778 1`. Does 1104 go to 5
   within 60 s? Then the command was kept. If not: `w 1105 0`.
3. When the unit is on, the watch shows the pulse: 1126 on, then off. Note whether the
   fan (1119, 639), the damper (1134) or the compressor (1122) moves. Expected: none.
4. After the pulse `w 1105 0`. 1104 must read 2 within 60 s. End the watch.
5. Integration on, debug log for `custom_components.innova_hrds`,
   [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) on. Switch the unit on, wait for the pulse to end, switch it off. Note both
   "HRDS+ confirmed … after N s" lines.
6. Turn [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off. 1104 reads 2.

*Use:* 2 is the second half of step 6; 3 tells whether option 1 of #124 is pump only;
5 checks `PENDING_RECHECK_SECONDS`.

### 11. [TODO] Record the results

A `T` row per test in `UNIT_EVIDENCE.md` §2, from T46; then:

| Step | Homes |
|---|---|
| 2, 5, 10.3 | the issue; `UNIT_BEHAVIOUR.md` §2.3 and §6.6 |
| 4 | `tested-setups.md` (gateway), `todo.md` |
| 5 | `MODBUS_REGISTERS.md` and `registers.py`, with the fix of #130 |
| 6, 9, 10.2 | `UNIT_BEHAVIOUR.md` §4.1 and §4.3 |
| 7, 9 | `MODBUS_REGISTERS.md` (257), `entity-reference.md` |
| 8 | `parameter-backup.md`, both places that say a restore is untested |

Code changes follow in their own PRs: ADR-0037 for a bug, [#163](https://github.com/mikopp/homeassistant-innova-hrds/issues/163) for
the season, ADR-0015 for the water check.

12. [TODO] Close: per the new-plan skill. What was not run goes back to `todo.md`.
