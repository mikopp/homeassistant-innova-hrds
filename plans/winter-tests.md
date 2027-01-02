# Winter tests: what the reference unit can answer without a request

For the owner, on the reference unit (HRDS+ 30 `R` `DC`, headless, on brine). In
winter no dehumidify or integration request may run: the compressor on cold
brine can freeze the register ([`UNIT_BEHAVIOUR.md` §3.7](../doc/references/UNIT_BEHAVIOUR.md#37-dehumidify-in-winter)).
Every test here works without one, and all but step 10 with the unit OFF.

**What it gives the integration:** two open issues answered, the guards and the
season switch confirmed on hardware. Left out: tests
that only concern registers the integration does not use, and everything that
needs a request (it stays in [`todo.md`](todo.md), [`fan-speed-tests.md`](fan-speed-tests.md) and the issues).

## Status

2027-01-02: steps 1 and 3 to 7 done. Step 2 looked at in the history, not settled: the branch's
shut-off valve is closed. Next: step 2's open points, then step 9. There is no
step 8: loading parameters already proved what it would have tested (T43).

The commands were tried against the simulated unit only.

## Rules

* **Never write the requests** [Status_Integ_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1139) and
  [Status_Dehum_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1140), and never close the `DEU` or
  `INT` contact.
* **No commands from two sides.** Steps 4 to 7 use a Modbus tool, which bypasses
  every guard of the integration. Disable the integration for them (*Settings →
  Devices & services → hej.luft HRDS+ Dehumidifier → ⋮ → Disable*) and enable it afterwards.
* **If [sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) reads 5 (ON) where the step expects OFF:** run the two
  "stop" lines of [Commands](#commands), and stop the test. An OFF holds the unit only while [PH02_Enable_OnOffByBMS](../doc/references/MODBUS_REGISTERS.md#ph02) is 1.
* Note each value before you write it, and restore **that** value. The values
  below are the last known ones. Run each step once: most writes go to
  permanent memory (ADR-0023).

## Commands

Needs `mbpoll` (Debian/Ubuntu: `apt install mbpoll`) and, for steps 1 and 10,
the setup of [`parameter-backup.md`](../doc/parameter-backup.md#what-you-need). In the repository folder:

```
HOST=192.168.1.50   # your gateway
PORT=502            # as in the integration
ri() { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 3 -r $1 -c ${2:-1} $HOST; }   # read status
rh() { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 4 -r $1 -c ${2:-1} $HOST; }   # read setting
w()  { mbpoll -m tcp -p $PORT -a 1 -0 -1 -o 3 -t 4 -r $1 $HOST $2; }           # write one

w 1778 1   # stop: permit on/off over Modbus
w 1105 0   # stop: unit off
```

"Written 1 references" means accepted; "Illegal data value" or "Slave device or
server failure" means refused. Both are results, a time-out is not: read the register,
then try again. **A refused write can still change the value** (T46): read the register
after every refusal and restore it if needed.

## Steps

### 1. [DONE] Prepare

2027-01-02: unit OFF ([sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) = 2), no request, [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off; 353
parameters saved to `before.json` in the repository folder (not committed). Keep it until the plan is done: it
is the way back if a step leaves a setting changed.

### 2. [IN_PROGRESS] Does brine flow through the idle unit? ([#122](https://github.com/mikopp/homeassistant-innova-hrds/issues/122))

Reads only, unit OFF, integration on. Method and result tables are in the issue.

1. In one history graph, over a cold day with several heat pump runs: [*Water
   temperature*](../doc/entity-reference.md#water-temperature), the heat pump's status, its brine supply and return
   temperatures, and the MVHR's supply air.
2. Judge [AI_Twater](../doc/references/MODBUS_REGISTERS.md#reg-501) against the supply air too: without flow it follows that air
   ([T18](../doc/references/UNIT_EVIDENCE.md#t18)), which can look like brine.
3. Export the data to the issue.

**If the water temperature falls with every heat pump run,** close **one** shut-off valve of the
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

### 4. [DONE] Largest block the gateway answers

2027-01-02: 10, 64, 100 and 120 registers all answered, each twice, with *Modbus Polling*
off on the gateway (T47). `C_MAX_BLOCK` stays at 10: a higher cap saves only about 3 of 30
requests per poll, and other gateways may allow less.

### 5. [DONE] Scale of the fan potentiometer offset

2027-01-02: ×0.01, so the entity was wrong by a factor of 100 (T46). Fixed in
[#165](https://github.com/mikopp/homeassistant-innova-hrds/pull/165). [PM88_Calibration_RemoteFansProbe](../doc/references/MODBUS_REGISTERS.md#pm88) is back at 0.

### 6. [DONE] Is a command ignored while its enable is off?

2027-01-02: **turning [PH02_Enable_OnOffByBMS](../doc/references/MODBUS_REGISTERS.md#ph02) off switches the unit on** (T48), because the Modbus OFF
holds it only while [PH02](../doc/references/MODBUS_REGISTERS.md#ph02) is 1. Do not repeat it in winter. The integration allowed it
without a check: [#169](https://github.com/mikopp/homeassistant-innova-hrds/issues/169).

[Status_OnOff_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1105) keeps what is written while [PH02_Enable_OnOffByBMS](../doc/references/MODBUS_REGISTERS.md#ph02) is 0. Whether such an ON is ignored
cannot be seen this way, because the unit is on already.

### 7. [DONE] What does an unused DEU or INT input read?

2027-01-02: **2**, for both, and 0 again once their functions are back (T49). [HA06_AI6_Allocation](../doc/references/MODBUS_REGISTERS.md#ha06) and
[HA07_AI7_Allocation](../doc/references/MODBUS_REGISTERS.md#ha07) are restored to 6 and 8. The integration took 2 as "not read":
[#173](https://github.com/mikopp/homeassistant-innova-hrds/issues/173).

### 9. [TODO] OFF/OFF contact, and OFF beats ON (`todo.md` §1, §7)

Integration on. **230 V is on the same terminal strip: switch the unit's supply off at the
breaker before you open it, and close it before you switch on again.**

1. Supply off. Remove the factory bridge from `OFF/OFF`. Supply on.
2. [*Remote on/off contact closed*](../doc/entity-reference.md#remote-on-off-contact-closed) should read off. Note [*Unit status*](../doc/entity-reference.md#unit-status).
3. Turn [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) on and [*Unit on/off request*](../doc/entity-reference.md#unit-on-off-request) on. Wait 60 s: the status must
   not read ON.
4. Turn the request **off**, check after 60 s that it reads off, and turn
   [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off.
5. Supply off, refit the bridge, supply on. The contact reads on again, the unit
   stays OFF.

Modbus OFF against a closed contact is already seen ([T14](../doc/references/UNIT_EVIDENCE.md#t14)).

*Use:* that sensor's meaning is marked as unverified in the entity reference.

### 10. [TODO] Short time in standby (`todo.md` §1, [#124](https://github.com/mikopp/homeassistant-innova-hrds/issues/124))

**Optional.** Needs step 2. Skip it while the branch's shut-off valve is closed. Each switch-on pumps brine through the unit for about
1.5 minutes ([T13](../doc/references/UNIT_EVIDENCE.md#t13)); the handbook advises OFF in winter on brine. Only with the
brine supply at 5 °C or more (a margin chosen here, not from a source) and the MVHR
running. **Switch off at once** if the water falls below 3 °C or AL16 appears.

1. Integration disabled. `rh 1139 2` (both requests) must read 0 and 0. In a second terminal:
   `python3 scripts/diagnose_hrds.py $HOST --port $PORT --no-snapshot --watch 900 --interval 2`
2. `w 1105 1` (unit on). [sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) goes to 5 within 60 s.
3. When the unit is on, the watch shows the pulse: [outDO_WaterFlow](../doc/references/MODBUS_REGISTERS.md#reg-1126) on, then off. Note whether the
   fan ([SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119), [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639)), the damper
   ([outDO_RecircDamper](../doc/references/MODBUS_REGISTERS.md#reg-1134)) or the compressor ([CmpStatus](../doc/references/MODBUS_REGISTERS.md#reg-1122)) moves. Expected: none.
4. After the pulse `w 1105 0` (unit off). [sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) must read 2 within 60 s. End the watch.
5. Integration on, debug log for `custom_components.innova_hrds`,
   [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) on. Switch the unit on, wait for the pulse to end, switch it off. Note both
   "HRDS+ confirmed … after N s" lines.
6. Turn [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) off. [sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) reads 2.

*Use:* 3 tells whether option 1 of #124 is pump only;
5 checks `PENDING_RECHECK_SECONDS`.

### 11. [TODO] Record the results

A `T` row per test in `UNIT_EVIDENCE.md` §2, from T50; then:

| Step | Homes |
|---|---|
| 2, 10.3 | the issue; `UNIT_BEHAVIOUR.md` §2.3 and §6.6 |
| 9 | `UNIT_BEHAVIOUR.md` §4.1; [Packed_logicDI1](../doc/references/MODBUS_REGISTERS.md#reg-257); `entity-reference.md` |

Code changes follow in their own PRs: ADR-0037 for a bug, [#163](https://github.com/mikopp/homeassistant-innova-hrds/issues/163) for
the season, ADR-0015 for the water check.

12. [TODO] Close: per the new-plan skill. What was not run goes back to `todo.md`.
