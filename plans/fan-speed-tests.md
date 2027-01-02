# Fan speed over Modbus: hardware test plan

For an agent (or the owner) with access to the reference unit, HRDS+ 30 `R` `DC`,
headless. The integration shows the fan with read-only sensors and writes
only the four band registers ([PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28), [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10), [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27), [PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09)) through the *Fan min/max speed*
numbers (ADR-0034, [`doc/entity-reference.md`](../doc/entity-reference.md)). Each
test below checks one open question from
[`doc/references/UNIT_BEHAVIOUR.md` §6.1](../doc/references/UNIT_BEHAVIOUR.md#61-fan).
Tags (`[HB 6.2]`, `[MB p.7]`, `T23`) are explained in §0 of that file.

## Status

2026-12-26: no test run yet; the results get the next free T numbers. Owner approval of the
test runs is not recorded.

* All tests need summer and a request run by the owner. The unit has been in
  winter since 2026-10-30; the switch back to summer works (T45).
* Blocked on hardware: E (room probe), D (0–10 V source), J (relay contact).
* Next, summer 2027: G, B, J0, A and F in one or two dehumidify runs. G
  decides whether a speed control through the band is worth proposing (step 10).

What is proven so far (band, [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20), terminal allocations) is in
[`UNIT_BEHAVIOUR.md` §6.1](../doc/references/UNIT_BEHAVIOUR.md#61-fan), rows T16 to T31 and T41.

## How to scale the fan

Hypotheses, each with the test that decides it. Nothing here is proven yet
beyond what `UNIT_BEHAVIOUR.md` §6.1 says.

1. **Pin the band (no hardware).** Write [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) = [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) = the target
   speed (during INT [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27) = [PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09)). With one value in the band the clamp
   gives that speed whatever the unit's own manual request holds. Going up,
   write the minimum first; going down, the maximum first, so the minimum
   never exceeds the maximum. Up is proven (T25); down needs test G, the
   pinned band test B. It works with the existing entities
   [*Fan min speed (dehumidify)*](../doc/entity-reference.md#fan-min-speed-dehumidify) and [*Fan max speed (dehumidify)*](../doc/entity-reference.md#fan-max-speed-dehumidify), but every change is
   two EEPROM writes: once per run, not as a continuous control (ADR-0023).
2. **0–10 V on FAN+ (wiring).** The handbook's own proportional control:
   linear across the band, no EEPROM write [HB 4.5]. A 0–10 V output (for
   example a Shelly) driven from Home Assistant. Test D.
3. **Forced fan from an unwired input (no hardware).** Allocate the unused
   AI2 ([HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02)) to function 19 "Fans forced by DI NC". An NC function reads an
   open contact as active, the same way [HB04_DI4_Configuration](../doc/references/MODBUS_REGISTERS.md#hb04) 3/4 switches the season with
   nothing wired to M9 (T31); analog inputs already work as digital inputs on
   this unit ([HA06_AI6_Allocation](../doc/references/MODBUS_REGISTERS.md#ha06) = 6, [HA07_AI7_Allocation](../doc/references/MODBUS_REGISTERS.md#ha07) = 8, T21). [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) is then the fan speed. Test J0.
4. **Time bands (unlikely).** [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc) with time programs on (test I). The
   handbook limits the time-band setpoints to the ventilation band
   [PF07_MinSpeedSupplyFan_VMC](../doc/references/MODBUS_REGISTERS.md#pf07)..[PF08_MaxSpeedSupplyFan_VMC](../doc/references/MODBUS_REGISTERS.md#pf08) and does not list them as a fan source during DEU or INT
   [HB 5.3, 6.2].

## Why the manual fan request does not work and what else could

[PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) is the display's request and the unit sets it itself; the evidence
is in `UNIT_BEHAVIOUR.md` §6.1. All writes to it so far were FC 06 (T23, T27,
T28). [INFERRED], not tested: a write path that works must act on the display or
0–10 V request, the band, or the forced-fan input, because no register
carries a BMS fan request. That leaves a voltage on FAN+ (test D), the
forced-fan input (test J, and J0 without wiring) and, unlikely, the time-band
route (test I). The band is the lever that works today (tests G, B, A, F
refine it).

### Dropped tests

* **H (FC 16 write to [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20)) and K (order of the [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) write and the
  request):** [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) is the display's request, "read only" in the handbook
  [HB 5.3], and the unit sets it itself (T22). The FC 06 writes were parsed
  and checked against the band (T27), so the function code is not the issue.
  A write before the request is overwritten at the fan start (T22); a
  repeated request is no new event. Without a display nothing feeds this
  request.
* **L ([PM88_Calibration_RemoteFansProbe](../doc/references/MODBUS_REGISTERS.md#pm88) = +10):** [PM88](../doc/references/MODBUS_REGISTERS.md#pm88) calibrates a potentiometer signal; with
  nothing on FAN+ [AI_RemoteSupply](../doc/references/MODBUS_REGISTERS.md#reg-507) reads `0x7FFA` (T3), so there is nothing to offset.

## Run order

Cheapest and least risky first. The letters are fixed labels, not an order.

| Step | Test | State | What | Effort / risk |
|------|------|-------|------|---------------|
| 1 | G | [TODO] | Lower through the maximum (pin the band, downward) | 2 EEPROM writes, pulls the fan down |
| 2 | B | [TODO] | Top of the band, [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) = [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) | 2 EEPROM writes |
| 3 | J0 | [TODO] | Forced fan from an unwired input | 2 [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) writes, up to 2 [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) writes; no wiring |
| 4 | A | [TODO] | Jump or ramp of a raised minimum | 2 EEPROM writes |
| 5 | F | [TODO] | Band written while idle | 2 EEPROM writes |
| 6 | E | [TODO], needs a room probe | INT run, read [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112) (needs a room probe and [PF31_IntegrationType](../doc/references/MODBUS_REGISTERS.md#pf31) 0/2) | Reads only, needs summer and [PH27_Enable_IntegByBMS](../doc/references/MODBUS_REGISTERS.md#ph27) |
| 7 | I | [TODO], after the others | Time-program route (unlikely) | Writes [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03), [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc) and a slot; can switch the unit off |
| 8 | D | [TODO], needs wiring | 0–10 V on FAN+ | Wiring, no EEPROM write |
| 9 | J | [TODO], needs wiring | Forced fan by a wired contact | Wiring, [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) and [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) EEPROM writes |

10. [TODO] **Speed control through the band** (after G and B). Decide with the
    owner whether to propose a speed control that pins the band
    ([PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) = [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) = target; raise the minimum first, lower the maximum
    first). It costs EEPROM writes per change (ADR-0023) and needs an ADR that
    supersedes ADR-0034 (`/adr supersede`).
11. [TODO] Close: per the new-plan skill. Homes: `UNIT_EVIDENCE.md` §2 (`T`
    rows), §3.5, §9.1 (also why tests H, K and L were dropped) and §14; a run
    file in `tests/devices/runs/`; the ADR of step 10.

## Open questions

| # | Question | Source | Test |
|---|----------|--------|------|
| Q2 | Is [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112) a 0–100 % request that is non-zero during INT? | [MB p.14; INFERRED] | E |
| Q3 | Does a raised [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) jump the output, or ramp it in [PF11_IncDecStepFans](../doc/references/MODBUS_REGISTERS.md#pf11) steps? | [INFERRED] | A |
| Q4 | Does a [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) written while idle apply from the next fan start? | [INFERRED from T22] | F |
| Q5 | Is [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) = [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) accepted and does it give that speed? | [INFERRED] | B |
| Q6 | Does lowering [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) below the running speed pull the fan down, and does restoring [PF10](../doc/references/MODBUS_REGISTERS.md#pf10) keep the lower speed? | [INFERRED from T24–T26] | G |
| Q7 | Does a time-band fan setpoint ([FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc)) move [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115) and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) with [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03) on? | [HB 6.2; MB p.18; INFERRED for the interplay] | I |
| Q8 | Does 0–10 V on FAN+ raise [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) and [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116) but not [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114)/[PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20)? | [HB 4.5, 6.2] | D |
| Q9 | Does a digital-input function 19/20 on [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02)/[HA03_AI3_Allocation](../doc/references/MODBUS_REGISTERS.md#ha03) force the fan to [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23)? | [HB 5.3; INFERRED for analog terminals] | J |
| Q11 | Does [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 19 with nothing wired set [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258) bits 2–3 and drive the fan to [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23)? With or without a request, with the damper? | [HB 5.3; INFERRED from T31, T21] | J0 |

## Tools and rules

* **Writes through Home Assistant** whenever an entity exists. The numbers
  below go through the integration's guards (ADR-0006, ADR-0012). Entities
  used (display names; the real entity id may carry the device prefix):

  | Entity | Register | Request |
  |--------|----------|---------|
  | [*Fan min speed (dehumidify)*](../doc/entity-reference.md#fan-min-speed-dehumidify) | [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) | — |
  | [*Fan max speed (dehumidify)*](../doc/entity-reference.md#fan-max-speed-dehumidify) | [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) | — |
  | [*Fan min speed (cooling)*](../doc/entity-reference.md#fan-min-speed-cooling) | [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27) | — |
  | [*Fan max speed (cooling)*](../doc/entity-reference.md#fan-max-speed-cooling) | [PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09) | — |
  | [*Dehumidify request*](../doc/entity-reference.md#dehumidify-request) | [Status_Dehum_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1140) | DEU |
  | [*Integration request (cool in summer, heat in winter)*](../doc/entity-reference.md#integration-request-cool-in-summer-heat-in-winter) | [Status_Integ_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1139) | INT |

* **Writes without an entity** (tests I, J, J0: [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03),
  [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc), the time-program slot, [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02)/[HA03_AI3_Allocation](../doc/references/MODBUS_REGISTERS.md#ha03), [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23)): write directly with a
  Modbus tool, because the integration cannot. Do it by hand, one write at a
  time, with Home Assistant idle (no write of its own is pending) so two
  masters never talk at once. Record each value before the write and
  restore it afterwards.
* **Reads:**
  * Home Assistant polls about once a minute: [*Supply fan output*](../doc/entity-reference.md#supply-fan-output)
    ([outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639)), [*Manual fan request (display)*](../doc/entity-reference.md#manual-fan-request-display) ([SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114)), [*Manual fan speed*](../doc/entity-reference.md#manual-fan-speed)
    ([PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20)), [*Supply fan status*](../doc/entity-reference.md#supply-fan-status) ([SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119)), [*Fan integration request*](../doc/entity-reference.md#fan-integration-request)
    ([FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112)).
  * For 1–5 s resolution, and for registers without an entity ([Supply_AirQualityRequest](../doc/references/MODBUS_REGISTERS_UNUSED.md#reg-1113), [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115),
    [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116)), run `python3 scripts/diagnose_hrds.py <host> --no-snapshot --watch
    <seconds> --interval 1`. It is read-only and prints every change of
    the registers 380–390, 495–515 (so [AI_RemoteSupply](../doc/references/MODBUS_REGISTERS.md#reg-507)), 630–645, 768–775 and 1100–1140, of
    [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) and of the fan band (1644–1647, [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27), [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28)). It does not
    watch [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258), 1595–1597, [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23), [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03) or [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02): read those with a Modbus tool,
    or run the script once without `--no-snapshot`, which reads 255–260 and
    1590–1900 once.
  * Keep each request at 10 registers or fewer (T9): read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), then
    1112–1119, then [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) and [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28).
  * Never write from that script.
* **Preconditions, all set by the owner; the integration never sets them:**
  * the unit is ON;
  * [PH02_Enable_OnOffByBMS](../doc/references/MODBUS_REGISTERS.md#ph02)/[PH28_Enable_DehumByBMS](../doc/references/MODBUS_REGISTERS.md#ph28) (and [PH27_Enable_IntegByBMS](../doc/references/MODBUS_REGISTERS.md#ph27) for test E) are on;
  * the gate [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests) is on;
  * the MVHR runs at 150 m³/h or more;
  * the season is summer.
* **EEPROM:** [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28)/[PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10)/[PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27)/[PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09) are EEPROM parameters (ADR-0023), and so are
  [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02)/[HA03_AI3_Allocation](../doc/references/MODBUS_REGISTERS.md#ha03) and [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) [INFERRED]. The band tests (A, B,
  F, G) need about 8 parameter writes, tests I, J and J0 a few more. Count
  them, and do not loop or automate them.
* **Before the first write,** record [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28), [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10), [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27), [PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09) and [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20).
  Restore them at the end. Shipped values: 5000, 8500, 5000, 8500 (§15).
* **Never set a minimum above its maximum.** What the unit does then is
  unknown.

## Tests

### E. INT request (Q2)

[FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112) can only leave 0 with the temperature fan control ([PF31_IntegrationType](../doc/references/MODBUS_REGISTERS.md#pf31) = 0 or 2)
and a room temperature probe [HB 5.3]. The reference unit has [PF31](../doc/references/MODBUS_REGISTERS.md#pf31) = 1 and
no probe, so as it stands this test only confirms 0. Run it when a room
probe is fitted, with [PF31](../doc/references/MODBUS_REGISTERS.md#pf31) = 2 (an EEPROM write).

1. With [PG02_EnableIntegration](../doc/references/MODBUS_REGISTERS.md#pg02) = 1, [PH27_Enable_IntegByBMS](../doc/references/MODBUS_REGISTERS.md#ph27) on and summer, start INT
   ([*Integration request (cool in summer, heat in winter)*](../doc/entity-reference.md#integration-request-cool-in-summer-heat-in-winter) on). Leave DEU off.
2. Log [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112), [Supply_AirQualityRequest](../doc/references/MODBUS_REGISTERS_UNUSED.md#reg-1113), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114), [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115), [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116) and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) for 10 minutes.
3. Read [PF31_IntegrationType](../doc/references/MODBUS_REGISTERS.md#pf31) (the reference unit ships it at 1), [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27) and [PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09).

Expected [INFERRED]: [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112) reads a percentage inside [PF27_MinSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf27)..[PF09_MaxSpeedFan_Integ](../doc/references/MODBUS_REGISTERS.md#pf09), not only 0 or 1.

### A. A raised minimum: jump or ramp (Q3)

Raising and lowering [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) are proven (T24–T26); what remains is the 5 s
log of a raise.

1. Start DEU ([*Dehumidify request*](../doc/entity-reference.md#dehumidify-request) on). Wait until [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119) = ON and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) is
   steady (about 2 min after the damper opens).
2. Start the 5 s read loop: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114), [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20), [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116), [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119).
3. With the fan at 50, set [*Fan min speed (dehumidify)*](../doc/entity-reference.md#fan-min-speed-dehumidify) to 65. Log for
   2 minutes.
4. Set it back to 50. Log for 2 minutes.

Expected: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114) and [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) reach 65. After step 4 all three stay at 65
until the request ends (T26).

| [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) after step 3 | Meaning |
|------------------|---------|
| Reads 65 at once | The band is a live lever |
| Steps up by [PF11_IncDecStepFans](../doc/references/MODBUS_REGISTERS.md#pf11) (7 %) every few seconds | Ramp. Note the interval |
| Stays 50 | Contradicts T25. Stop and report |

### F. Band written while idle (Q4)

1. With no request, set [*Fan min speed (dehumidify)*](../doc/entity-reference.md#fan-min-speed-dehumidify) to 60.
2. Start DEU and read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) at fan start.
3. Restore 50.

Expected: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) reads 60 from the start, since the request starts at 0 and is
clamped up to the minimum (T22).

### B. Top of the band (Q5)

During a run:

1. Set [*Fan min speed (dehumidify)*](../doc/entity-reference.md#fan-min-speed-dehumidify) to 85 (= [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10)). Log [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) for
   1 minute.
2. Set it back to 50.

Expected: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) reads 85 and stays there after step 2 (T26). Use test G to bring
it down. Do not write a minimum above 85.

### G. Lower through the maximum (Q6)

1. During a run with the fan above 50 (for example at 55 after a test-A
   raise), start the 5 s read loop on [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114), [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20).
2. Set [*Fan max speed (dehumidify)*](../doc/entity-reference.md#fan-max-speed-dehumidify) ([PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10)) to 52. Log for 1 minute.
   Expected: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114) and [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) read 52.
3. Set [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) back to 85. Log for 1 minute. Expected: they stay at 52.
4. Never set [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) below [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28).

This decides whether any speed within the band can be set with two band
writes (method 1 of *How to scale the fan*), or only a raise (step 10).

### I. Time-program route (Q7)

Unlikely to act: the handbook limits [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc)/[FSE_SupplyFan_Economy](../doc/references/MODBUS_REGISTERS.md#fse)/[FSN_SupplyFan_Night](../doc/references/MODBUS_REGISTERS.md#fsn) to [PF07_MinSpeedSupplyFan_VMC](../doc/references/MODBUS_REGISTERS.md#pf07)..[PF08_MaxSpeedSupplyFan_VMC](../doc/references/MODBUS_REGISTERS.md#pf08), the
ventilation band, and HB 6.2 does not list the time bands as a fan source
during DEU or INT; the HRDS+ has no ventilation-only mode [HB 2.7]. Run it
only after the others.

No wiring. The unit can switch itself off by schedule ([sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104) 3,
[sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104)), so keep the owner at hand and the slot short.

The unit's clock is not set: it read 2009-01-01 in October 2026
([CLOCK_RTC](../doc/references/MODBUS_REGISTERS.md#reg-1101), T41). Take the weekday and time for the slot
from the unit's clock, not from today's date.

1. Record [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03), [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc), [FSE_SupplyFan_Economy](../doc/references/MODBUS_REGISTERS.md#fse), [FSN_SupplyFan_Night](../doc/references/MODBUS_REGISTERS.md#fsn) and the F1..F4 slot
   registers of the unit's current weekday ([MODBUS_REGISTERS.md §5.7](../doc/references/MODBUS_REGISTERS.md#57-time-programs-clock-and-holiday)).
2. Start DEU and wait for a steady fan at the band minimum. Start the 5 s
   read loop on [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114), [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115), [ActualBand_TB](../doc/references/MODBUS_REGISTERS.md#reg-1106), [sm_UnitStatus](../doc/references/MODBUS_REGISTERS.md#reg-1104).
3. Write [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc) to a value inside the band (for example 6000), set one slot of
   that weekday to mode 2 (Comfort) starting a few minutes ahead, then write
   [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03) = 1.
4. Watch [ActualBand_TB](../doc/references/MODBUS_REGISTERS.md#reg-1106) and [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115) until the slot starts, then [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) for 5 minutes.
5. Restore the recorded [PH03_Enable_Scheduler](../doc/references/MODBUS_REGISTERS.md#ph03) first, then the slot and [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc).

Expected [INFERRED]: [Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115) follows [FSC_SupplyFan_Comfort](../doc/references/MODBUS_REGISTERS.md#fsc) in the Comfort slot and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) follows
[Supply_TimeBandsRequest](../doc/references/MODBUS_REGISTERS.md#reg-1115) within the band, while [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114) is no longer the request that counts
(manual control is active only without time programs [HB 6.2]). Record
whether the slot mode 1 (OFF) or the time program as a whole switches the
unit off, and how the fan behaves outside the slots.

### D. 0–10 V on FAN+ (Q8)

The fan has a dedicated input, AI1 ([HA01_AI1_Allocation](../doc/references/MODBUS_REGISTERS.md#ha01) = 58, T21), on the display terminal
block: FAN+ and FAN−, with a 12 V output for a potentiometer [HB 4.5].
0 V is the band minimum, 10 V the band maximum, linear, and the higher of
this and the manual request wins; a signal above 10 V disables it [HB 4.5,
6.2]. No EEPROM write is needed. The owner wires it; an agent does not.

* **Source:** a real voltage source into FAN+ (for example a Shelly dimmer
  with a 0–10 V output, or a 10 kΩ linear potentiometer on the 12 V
  output with a series resistor [HB 4.5]). Many "0/1–10 V" dimmers only
  sink current and give no voltage: check the model before wiring.
* **Risk:** alarm AL36 (fan potentiometer faulty or disconnected) disables
  the controls that depend on it [MB p.9]. It is a risk if the input is
  later left open; keep the source connected, and read the alarm bits
  (768–775) during the test.

1. Start DEU and wait for a steady fan at the band minimum (50 % with the
   band at 50–85).
2. Log [AI_RemoteSupply](../doc/references/MODBUS_REGISTERS.md#reg-507), [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116), [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114), [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) every 1–5 s.
3. Step the voltage: 0, 2.5, 5, 7.5, 10 V, then back to 0, about 1 minute
   each. If the source allows it, try a value above 10 V once at the end,
   within the source's rating.

Expected:
* [AI_RemoteSupply](../doc/references/MODBUS_REGISTERS.md#reg-507) leaves its no-signal value `0x7FFA` [T3].
* [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116) rises with the voltage, and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) rises with it to about 67.5 % at 5 V
  (the middle of 50–85).
* [SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114)/[PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) stay at 50 [HB 6.2].
* [INFERRED from T22, T24–T26]: the unit's manual request is at least the
  band minimum, so the signal can raise the fan above the minimum but not
  below it. At 0 V and 2.5 V [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) then stays at 50.

Record: [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) and [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116) per step; whether [SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116) reads the raw percentage
(about 50 at 5 V) or the value scaled into the band (about 67.5); the
behaviour at 0 V and above 10 V; whether any alarm bit appears.

### J0. Forced fan from an unwired input (Q11)

No wiring. Two writes to [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) (an I/O allocation, EEPROM) and up to two to
[PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23). AI2 (M2) is unused on the reference unit ([HA02](../doc/references/MODBUS_REGISTERS.md#ha02) = 0, T21); nothing is
connected to it, so its contact reads open.

1. Record [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02), [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) and [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258). Unit ON, no request.
2. Write [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 20 (NO: open = inactive). Read [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258), [PackedAlarm_1](../doc/references/MODBUS_REGISTERS.md#reg-768)–[PackedAlarm_3](../doc/references/MODBUS_REGISTERS.md#reg-770) (alarms):
   expected bits 2–3 = 0, no alarm.
3. Write [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 19 (NC: open = active). Read [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258), [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119), [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [outDO_RecircDamper](../doc/references/MODBUS_REGISTERS.md#reg-1134)
   at 1–5 s for 2 minutes. Records whether a forced fan runs without a
   request and whether the damper opens.
4. Start DEU; wait for a steady fan. Read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639): [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) (70 % handbook
   default), the band, or the higher of the two?
5. Write [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) once to another value inside the band; read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639).
6. Restore [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) and [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 0 (first [HA02](../doc/references/MODBUS_REGISTERS.md#ha02), so the fan is no longer forced),
   end DEU.

If step 3 runs the fan in standby, stop there and restore [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 0.

### J. Forced fan by a digital input (Q9)

Wiring plus EEPROM writes; run it last. The forced speed [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) applies only
while an input with function 19 or 20 is active [HB 5.3].

* **Which input:** [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02)/[HA03_AI3_Allocation](../doc/references/MODBUS_REGISTERS.md#ha03) (AI2/AI3, terminals M2/M3) accept codes 0–60
  [HB 5.3], so 19 or 20 is allowed by range. Whether it works on those
  analog terminals is untested [INFERRED]. On the reference unit M2/M3 are
  unused ([HA02](../doc/references/MODBUS_REGISTERS.md#ha02) = [HA03](../doc/references/MODBUS_REGISTERS.md#ha03) = 0, T21). Do not reuse the others: M6/M7 are the
  DEU/INT contacts ([HA06_AI6_Allocation](../doc/references/MODBUS_REGISTERS.md#ha06) = 6, [HA07_AI7_Allocation](../doc/references/MODBUS_REGISTERS.md#ha07) = 8), M8 is remote on/off ([HB03_DI3_Configuration](../doc/references/MODBUS_REGISTERS.md#hb03) = 2),
  HV1/HV2 are the pressure switches ([HB01_DI1_Allocation](../doc/references/MODBUS_REGISTERS.md#hb01) = 27, [HB02_DI2_Allocation](../doc/references/MODBUS_REGISTERS.md#hb02) = 26), and M9 is the season
  input ([HB04_DI4_Configuration](../doc/references/MODBUS_REGISTERS.md#hb04) = 4; no contact is wired, the season is switched over Modbus,
  T31, so M9 must not get another function). The expansion inputs
  ([HB05_DI1_Expansion_Allocation](../doc/references/MODBUS_REGISTERS_UNUSED.md#hb05)–[HB07_DI3_Expansion_Allocation](../doc/references/MODBUS_REGISTERS_UNUSED.md#hb07), [HA08_AI1_Epj_Allocation](../doc/references/MODBUS_REGISTERS_UNUSED.md#ha08)…) belong to an optional expansion board
  ([PG05_EnableExpansion](../doc/references/MODBUS_REGISTERS_UNUSED.md#pg05) "Enable expansion", off) that is not fitted.
* **Contact:** a potential-free relay contact (a Shelly or similar) between
  the terminal and its common. Check the wiring diagram in the technical
  handbook PDF for M2/M3 and the common terminal; the text does not
  describe the type of these inputs.

1. Record [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) and [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23). Start DEU and wait for a steady fan.
2. Write [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 19 (normally closed) or 20 (normally open), matching the
   relay's rest state. Watch for AL28 and other alarms: [HA02](../doc/references/MODBUS_REGISTERS.md#ha02) is the room
   probe input, and a probe code with nothing wired raises AL28.
3. Change the contact. Read [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258) bits 2–3, [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119) and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), at 1–5 s, for
   2 minutes.
4. Release the contact and read the same registers again.
5. Write [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) to a new value inside the band (an EEPROM write, so only once),
   close the contact again and read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639).
6. Restore [PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) and [HA02_AI2_Allocation](../doc/references/MODBUS_REGISTERS.md#ha02) = 0.

Expected [INFERRED]: [Packed_logicDI2](../doc/references/MODBUS_REGISTERS.md#reg-258) bits 2–3 change with the contact and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) goes to
[PF23_SupplyFan_ForcedByDI](../doc/references/MODBUS_REGISTERS.md#pf23) (70 % is the handbook default). Unknown, to record: whether the forced
fan also needs a DEU or INT request, and whether it opens the damper.

## Recording the results

* For each test, add a `T` row to `UNIT_EVIDENCE.md` §2, starting at T42.
  Replace the `[INFERRED]` tags it settles in §3.5, §9.1 and §14.
* Put a run file in `tests/devices/runs/`, named
  `hrds_30+_fan_speed_tests_<date>.json`. Use the same layout as the two run
  files there: `_about`, `timeline`, `findings`, `open`.
* Set the step to `[DONE]` with its `T` row, reduce it (ADR-0038) and update
  `## Status`. A code change is decided in step 10.
* Do not change integration code in the same PR as the evidence.
