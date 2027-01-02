# TODO — verify against real hardware

Most of the register map, scaling and unit behaviour was distilled from the
manufacturer PDFs in [`doc/references/`](../doc/references/). What has been seen on the
real unit so far is recorded in the evidence log of
[`doc/references/UNIT_EVIDENCE.md` §2](../doc/references/UNIT_EVIDENCE.md#2-test-log).
This file holds only what is still open and has no ticket: a question with an
[open issue](https://github.com/mikopp/homeassistant-innova-hrds/issues) is tracked there, not here. When an item is answered: add a `T`
row to that evidence log, update `UNIT_BEHAVIOUR.md` (ADR-0043), fix the
code/docs, and remove the item from this file.

The reference unit is an HRDS+ 30 `R` `DC`, headless, no probes, on a brine
circuit, behind a ComfoAir Q350. Sections 1 to 7 can be tested on it; section 8
needs another unit, a display, a probe or extra wiring. Section 9 holds
decisions about the integration, not hardware questions.

The integration and the tests here use only registers that are in the Modbus
manual or in hej.luft's parameter list
([`VENDOR_PARAMETERS.md`](../doc/references/VENDOR_PARAMETERS.md)). Only the
read-only `diagnose_hrds.py --sweep` may read others, for diagnostics.

## 1. Requests, enables and persistence

- [ ] **Enables gate the requests.** For summer, with [*Dehumidify request*](../doc/entity-reference.md#dehumidify-request)
      ([PH28_Enable_DehumByBMS](../doc/references/MODBUS_REGISTERS.md#ph28)) and [*Integration request (cool in summer, heat in winter)*](../doc/entity-reference.md#integration-request-cool-in-summer-heat-in-winter) ([PH27_Enable_IntegByBMS](../doc/references/MODBUS_REGISTERS.md#ph27)): with the enable off the
      unit ignores the request, keeps it, and starts it once the enable is turned on
      (`UNIT_BEHAVIOUR.md` §4.3, [INFERRED]). On/off ([PH02_Enable_OnOffByBMS](../doc/references/MODBUS_REGISTERS.md#ph02)) cannot show it: turning
      that enable off starts the unit (T48).
- [ ] **Power cycle with a request on.** The on/off state survives a power
      cycle (T30); do [*Dehumidify request*](../doc/entity-reference.md#dehumidify-request) ([Status_Dehum_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1140)) and [*Integration request (cool in summer, heat in winter)*](../doc/entity-reference.md#integration-request-cool-in-summer-heat-in-winter)
      ([Status_Integ_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1139)) survive too? Power-cycle once with a dehumidify request on.
- [ ] **An OFF always wins** over an ON: [`winter-tests.md`](winter-tests.md) step 9.
- [ ] **Exact read-back lag** of [Status_OnOff_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1105):
      [`winter-tests.md`](winter-tests.md) step 10. [Status_Dehum_byBMS](../doc/references/MODBUS_REGISTERS.md#reg-1140) is bracketed (T39).

## 2. Start and stop of a dehumidify (DEU) cycle

Data: `tests/devices/runs/` and T11–T22, T32–T38. Log at 5 s with
`diagnose_hrds.py --watch` for the items below.

- [ ] **Does [PE32_MaxTime_UnderLevel1](../doc/references/MODBUS_REGISTERS.md#pe32) end long runs?** At 90 min the compressor stopped 92 to 94
      minutes after each start (T34); hej.luft's value is 255 min. Log a
      dehumidify run of over 2 hours at 255 min: if it runs past 94 minutes, that
      confirms what HB 6.3 says about [PE32](../doc/references/MODBUS_REGISTERS.md#pe32) (`UNIT_BEHAVIOUR.md` §6.3).
- [ ] **Run-on times after a stop.** Seen only at 1-minute resolution (T19, T36,
      T38). Log the compressor stop against [PE02_TminOnCmp](../doc/references/MODBUS_REGISTERS.md#pe02),
      V3V + PM closing against [Pb01_DelayOff_WaterValve](../doc/references/MODBUS_REGISTERS.md#pb01) and the fan run-on against
      [PF03_MinTimePostFan](../doc/references/MODBUS_REGISTERS.md#pf03); the stops logged for [#94](https://github.com/mikopp/homeassistant-innova-hrds/issues/94) (compressor ramps) can serve.
- [ ] **The running fan and the climate action on the next stop.** No run since
      0.9.5 installed [*Supply fan running*](../doc/entity-reference.md#supply-fan-running) (`doc/tested-setups.md`). On 0.9.4
      `hvac_action` read *Idle* while the fan ran on at 40 % (T19): check
      against ADR-0028.
- [ ] **Does the fan stand still while the delay runs?** [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119) read `off` and
      [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) read 0 between damper and fan at every poll, and `wait_on` was never
      read (T35). Log [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119) and [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) every 5 s through a start for a short
      `wait_on`, and look at the fan; also [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639) in `wait_off`.
      [*Supply fan running*](../doc/entity-reference.md#supply-fan-running) and [*Recirculation active*](../doc/entity-reference.md#recirculation-active) depend on
      it.
- [ ] **First anti-stagnation pulse after a stop: 1 or 2 hours?** 2 hours after
      a clean stop (T20); about 1 hour after the sniffing pulse of an AL03 stop
      (T37). Needs a second clean stop with the unit left on in standby for
      over 2 hours.
- [ ] **[PU13_MinTRoom_disableDEU](../doc/references/MODBUS_REGISTERS.md#pu13) at the handbook default (22 °C).** At the shipped 10 °C the
      compressor started without a room probe (T15). Only worth testing if
      [PU13](../doc/references/MODBUS_REGISTERS.md#pu13) is ever raised.

## 3. Fan

The fan is read-only (ADR-0034); the band is the Modbus lever (`UNIT_BEHAVIOUR.md`
§6.1). All fan-speed tests, the integration fan request ([FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112)), 0–10 V on FAN+
and the decision on a speed control through the band are in
[`fan-speed-tests.md`](fan-speed-tests.md).

- [ ] **Fan = 0 during dehumidification, and keeping the damper closed.**
      Background: `UNIT_BEHAVIOUR.md` §6.2. Untested and
      expected not to work; listed so it is run once and recorded, not
      because any option is recommended.
      **Do not run it yet:** the recirculated air cools the inverter's heat sink
      ([V#44], `UNIT_BEHAVIOUR.md` §6.2). The vendor calls running without
      recirculation "not really intended" and offers no supported way
      ([V#202]). Whether the compressor may run without that air is still open
      ([#96](https://github.com/mikopp/homeassistant-innova-hrds/issues/96)).
      1. Record [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20), [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28), [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10), [PS01_PreStartTime_RecircDamper](../doc/references/MODBUS_REGISTERS.md#ps01), [HC03_AO3_Allocation](../doc/references/MODBUS_REGISTERS.md#hc03),
         [HC04_AO4_Allocation](../doc/references/MODBUS_REGISTERS.md#hc04), [HD01_DO1_Allocation](../doc/references/MODBUS_REGISTERS.md#hd01) to restore them afterwards.
      2. Run the MVHR at 150 m³/h or more, start DEU (enables on, INT off).
      3. Write [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) ← 0. (A [PM20_SupplyFan_Manual](../doc/references/MODBUS_REGISTERS.md#pm20) write below the band is refused, T27, and
         one inside it is not kept, T23, so [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) alone does nothing.)
      4. After [PS01_PreStartTime_RecircDamper](../doc/references/MODBUS_REGISTERS.md#ps01) plus the start delays read [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [actRPMsupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-1117), [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119), [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112), [outDO_RecircDamper](../doc/references/MODBUS_REGISTERS.md#reg-1134),
         [Packed_DO1](../doc/references/MODBUS_REGISTERS.md#reg-384) bits 8–9, [CmpStatus](../doc/references/MODBUS_REGISTERS.md#reg-1122), [DehumRequest](../doc/references/MODBUS_REGISTERS.md#reg-1121), [PackedAlarm_1](../doc/references/MODBUS_REGISTERS.md#reg-768) bit 10
         (AL11). Check physically whether the fan turns and whether air is
         drawn in at the recirculation grille.
      5. Restore the recorded values.

  Options to keep the damper closed with the fan off (Modbus only):
  * **A.** [PF28_MinSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf28) ← 0, [PF10_MaxSpeedFan_Dehum](../doc/references/MODBUS_REGISTERS.md#pf10) ← 100 and a low fan request. Likely not
    working: HB 6.5 opens the damper on every request; [V#78].
  * **B.** Inverting the damper output ([HD01_DO1_Allocation](../doc/references/MODBUS_REGISTERS.md#hd01) = 9): [#96](https://github.com/mikopp/homeassistant-innova-hrds/issues/96).
  * **C.** [HD01_DO1_Allocation](../doc/references/MODBUS_REGISTERS.md#hd01) ← 0 ([V#78]). Check whether the compressor still
    starts.
  * **D.** With B: [HC04_AO4_Allocation](../doc/references/MODBUS_REGISTERS.md#hc04) 1 → 0 and [HC03_AO3_Allocation](../doc/references/MODBUS_REGISTERS.md#hc03) 0 → 1, so the
    controller drives a "fan" on the empty AO3. Check whether the compressor
    still starts and whether AL25 (I/O configuration) comes. With the unit OFF, write [HC03](../doc/references/MODBUS_REGISTERS.md#hc03) before [HC04](../doc/references/MODBUS_REGISTERS.md#hc04), and never leave
    [HC04](../doc/references/MODBUS_REGISTERS.md#hc04) = 0 alone: no output is then allocated to the supply fan.

  Side effects: after D, [outAO_SupplyFan](../doc/references/MODBUS_REGISTERS.md#reg-639), [SupplyFan_Status](../doc/references/MODBUS_REGISTERS.md#reg-1119), [FanIntegration_Request](../doc/references/MODBUS_REGISTERS.md#reg-1112) and [*Supply fan airflow*](../doc/entity-reference.md#supply-fan-airflow)
  are to be checked against what the fan really does. With B the damper is open
  whenever no request runs. Do not toggle HC/HD per run (memory wear, ADR-0023). Restore the values afterwards.

## 4. Integration request (INT) and cooling

No INT request has been run yet. One summer INT run answers most of these.

- [ ] **Climate mode writes** (ADR-0025): COOL = on + dehumidify +
      integration_request **on**; HEAT = on + integration_request, dehumidify
      off; OFF = both requests off and the unit off. DRY is seen working
      (T11–T19). Confirm the others produce the expected unit behaviour and
      feedback.
- [ ] **`hvac_action` while cooling.** *Drying* shows during DEU; confirm
      *Cooling* during an INT run and *Idle*/*Off* after it.
- [ ] **Evaporator setpoint with the request** (ADR-0045, tested only against
      the simulator). Turn on
      [*Set evaporator temperature with requests (PU11)*](../doc/entity-reference.md#set-evaporator-temperature-with-requests-pu11)
      and the installer device, and log at debug level
      (`custom_components.innova_hrds`). Run *Cool*, then *Dry*, then *Dry* again:
      * [PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) reads 11.0 °C before the compressor starts and 6.0 °C after
        *Dry*; the evaporator settles on each.
      * One [PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) write per change, none for the second *Dry* (the log
        says "already holds").
      * The unit keeps the value: read [PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) again after an hour and after a
        power cycle.
      * No false `evaporator_above_target` in the
        [*Water circuit check*](../doc/entity-reference.md#water-circuit-check).
- [ ] **[PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) changed while the compressor runs.** With no request
      on it read back at once (T44). In the run above check that it does so here
      too, from "HRDS+ confirmed inst_pu11=… after N s" in the log ("did not
      confirm" means later than 25 s or not kept), and:
      1. Choose *Cool* and *Dry* within a few seconds: [PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) must end at
         6.0 °C, with one write each.
      2. Does the compressor follow the new value at once?
- [ ] **Supply air and ducts when cooling.** In the same run log the supply air
      after the unit, and temperature and humidity around the duct, at 11 °C and,
      if the duct stays dry, at a lower setting. This checks the estimate in
      [`doc/using.md`](../doc/using.md#cooling-and-the-supply-ducts) and the default of 11 °C, and gives
      data for [#123](https://github.com/mikopp/homeassistant-innova-hrds/issues/123).
- [ ] **INT with [PU05_ForceDehumInCooling](../doc/references/MODBUS_REGISTERS.md#pu05) off (water above [PU08_SetpointOnlyWaterDehum](../doc/references/MODBUS_REGISTERS.md#pu08)).** Set
      [*Force dehumidify when cooling*](../doc/entity-reference.md#force-dehumidify-when-cooling) off, request Cool with no DEU:
      the compressor should stay off. Does the valve/pump run and does the
      supply air cool? Undocumented "passive cooling"; restore [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) on
      afterwards.
- [ ] **INT + DEU with [PU05_ForceDehumInCooling](../doc/references/MODBUS_REGISTERS.md#pu05) off.** The same as INT with [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) on (internal
      valve closed, cold air), or does DEU's reheat win? Read [outDO_WaterCond](../doc/references/MODBUS_REGISTERS.md#reg-1124) and the
      supply air temperature (section 8).

## 5. Water circuit and the passive path (early summer)

- [ ] **Passive path (water below [PU08_SetpointOnlyWaterDehum](../doc/references/MODBUS_REGISTERS.md#pu08)).** With water ([AI_Twater](../doc/references/MODBUS_REGISTERS.md#reg-501)) below [PU08](../doc/references/MODBUS_REGISTERS.md#pu08) (10 °C) and a DEU or INT request in summer: [*Compressor status*](../doc/entity-reference.md#compressor-status)
      stays off, [*Water valve / pump output*](../doc/entity-reference.md#water-valve-pump-output) is On, supply air colder and drier.
      Note which way [outDO_WaterCond](../doc/references/MODBUS_REGISTERS.md#reg-1124) goes.
- [ ] **[PU09_EnableCmpSecondStep](../doc/references/MODBUS_REGISTERS.md#pu09) second step.** In the same state, does the compressor join after
      [PU10_DehumOutBandTime](../doc/references/MODBUS_REGISTERS.md#pu10) (120 min) while the request is on, and stop when the request
      is satisfied?
- [ ] **Does the unit judge the first, standing brine reading?** At the
      request start the probe reads the warm standing brine (18.3 °C), then
      14.8 °C once V3V + PM flow (T17). If the brine flows below [PU08_SetpointOnlyWaterDehum](../doc/references/MODBUS_REGISTERS.md#pu08) but
      stands above it, does the unit take the passive path or start the
      compressor, and do [PC07_SummerCommutationWater](../doc/references/MODBUS_REGISTERS.md#pc07)/AL03 judge the standing value?
- [ ] **Brine guard default 8 °C.** With brine at 8–10 °C: requests start,
      the unit runs the passive path, AL16 ([PA43_Setpoint_AntiFreezeAlarm](../doc/references/MODBUS_REGISTERS.md#pa43) = 3 °C) does not trip, and
      the register does not ice up.

## 6. Season and winter

- [ ] **Does [PU02_EnableWinterDehum](../doc/references/MODBUS_REGISTERS.md#pu02) = 0 also block a Modbus or DI dehumidify request in
      winter,** or only the automatic one?

## 7. Registers, transport and setup checks

- [ ] **`hrds_parameters.py restore --apply` on a real unit** (ADR-0039,
      [user page](../doc/parameter-backup.md)). The code that
      writes is shared with `hrds_load.py` and works
      ([T43](../doc/references/UNIT_EVIDENCE.md#t43)). Open: a full restore, at the next
      firmware update, because it also writes what loading refuses (time slots of two
      registers, setpoints and their limits, enables), and `--include-serial` (the vendor says
      [PH11_Modbus_Address](../doc/references/MODBUS_REGISTERS.md#ph11) to [PH14_Modbus_StopBit](../doc/references/MODBUS_REGISTERS.md#ph14) can be written, [V#202]).
- [ ] **Our `.map` in the Parameters Manager.** Does it load a file that lacks
      items (commands, passwords)?
- [ ] **Digital inputs in [Packed_logicDI1](../doc/references/MODBUS_REGISTERS.md#reg-257).** The OFF/OFF contact:
      [`winter-tests.md`](winter-tests.md) step 9. Open here, for summer: close the
      `DEU` and `INT` contacts once; bits 4-5 and 6-7 are taken to read 1
      (`sources` of [*Dehumidify request active*](../doc/entity-reference.md#dehumidify-request-active)), also with [HA06_AI6_Allocation](../doc/references/MODBUS_REGISTERS.md#ha06) inverted.

## 8. Needs another unit, a display, a probe or extra wiring

- [ ] **Other variants' identity.** The vendor does not know whether
      variants report a different product code.
      Does an HRDS+ 50, a supply-only unit, a 2025 unit (firmware 4.7) or a
      9.4 unit report an `EPB9…` product code (FC 43)? Loosen
      `EXPECTED_PRODUCT_PREFIX` if not. Also: what does a gateway that does
      not forward FC 43 return?
      The revision string of a 9.3 or 4.7 unit would confirm that
      `V01.00.09.02` is firmware 9.2; the diagnostic sensor [*Firmware*](../doc/entity-reference.md#firmware) shows it.
      With the strings known, the setup check could hint at a [Pb01_DelayOff_WaterValve](../doc/references/MODBUS_REGISTERS.md#pb01) that does not
      fit the firmware.
- [ ] **Firmware 9.4 registers.** 9.4 runs only on the board built from
      November 2026. Does its register map match? A diagnostic dump from a
      9.4 unit answers it.
- [ ] **Firmware 4.7 and lower over Modbus.** Does a 2025 unit accept DEU
      and INT requests over Modbus ([PH27_Enable_IntegByBMS](../doc/references/MODBUS_REGISTERS.md#ph27)/[PH28_Enable_DehumByBMS](../doc/references/MODBUS_REGISTERS.md#ph28))?
- [ ] **HRDS (on/off)** (asked the vendor 2026-11). Innova's
      declaration of conformity lists HRDS (DHAD…) and HRDS+ (DHAI…). Vortice
      HRDS 30/50 (R) DC and VMC Group MDR K / MDR K R are the on/off HRDS:
      their manuals show the same type code, terminals, alarm numbers, menus
      and compressor states
      ([tested setups](../doc/tested-setups.md#the-same-unit-under-other-names)).
      The vendor confirms the Italian sellers (also Cappellotto, Geatherm)
      but knows no details; their units may run older firmware.
      Open: do they report an `EPB9…` product code, and is the register map
      the HRDS+ one? Needs a diagnostic dump from an owner.
- [ ] **Non-`R` unit read-back.** Does [outDO_RecircDamper](../doc/references/MODBUS_REGISTERS.md#reg-1134) read
      `2 = Disable` without recirculation, and what do the fan registers read?
- [ ] **Supply-air temperature.** The unit has no input for a supply air probe,
      so none has been read on the reference unit. The vendor's measurements
      ([V#116]) are in `UNIT_BEHAVIOUR.md` §3.3. Log an external sensor downstream
      of the HRDS through a run to check them here; that also shows what K4 does
      to the air. With about 16.5 °C brine expect below room temperature
      (HB 3.8.5).
- [ ] **Room probe or display: humidity and setpoints.**
      * Room humidity ([AI_HretRoom](../doc/references/MODBUS_REGISTERS.md#reg-505)) and the setpoint [PU01_Humidity_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu01) are whole %RH, no
        ×0.1 (the clamps [PH29_Min_Humidity_Setpoint](../doc/references/MODBUS_REGISTERS.md#ph29)/[PH30_Max_Humidity_Setpoint](../doc/references/MODBUS_REGISTERS.md#ph30) read raw 55/65).
      * Target humidity acts only while on + dehumidifying, target
        temperature only in COOL/summer; the [PH29_Min_Humidity_Setpoint](../doc/references/MODBUS_REGISTERS.md#ph29)/[PH30_Max_Humidity_Setpoint](../doc/references/MODBUS_REGISTERS.md#ph30) clamps hold.
- [ ] **A failed (wired but broken) probe.** Only `0x8004` and `0x7FFA` have
      been seen in the sentinel window `0x7FF0..0x800F`. What does a broken
      probe read, and does it raise AL28/AL34?
- [ ] **[PU13_MinTRoom_disableDEU](../doc/references/MODBUS_REGISTERS.md#pu13) and a DI request.** Does [PU13](../doc/references/MODBUS_REGISTERS.md#pu13) veto a dehumidify request from
      the `DEU` contact? Needs a contact on the input.
- [ ] **Winter heating evidence.** `hub.is_heating` needs the valve/pump
      output on, no AL04, compressor off and water at or above [PC08_WinterCommutationWater](../doc/references/MODBUS_REGISTERS.md#pc08). Confirm on
      a unit on a heating circuit that this is when the supply air warms, and
      that AL04 raises below [PC08](../doc/references/MODBUS_REGISTERS.md#pc08). Not possible on brine.
- [ ] **Fan tachometer.** No input is allocated to it (T21), so the RPM reads
      0. Installer question: can the fan's tachometer wire go to a free input
      (function 45/46)?

## 9. Integration decisions (no hardware needed)

- [ ] Should the operation gate refuse climate `hvac_mode` writes with a
      friendlier message (it surfaces the `ServiceValidationError` today)?
- [ ] **`water_below_compressor_limit`** puts the water check on `attention`
      during normal passive operation. Once the passive path is confirmed
      (section 5), decide whether it becomes an informational attribute.
- [ ] **Alarm detail.** AL03, AL04, AL11, AL12, AL16, AL22, AL28 and AL34 are
      binary sensors. Expose the other alarm bits and the `BMS_ALxx` reset
      registers ([BMS_AL11](../doc/references/MODBUS_REGISTERS.md#reg-785)/[BMS_AL12](../doc/references/MODBUS_REGISTERS.md#reg-786)/[BMS_AL18](../doc/references/MODBUS_REGISTERS.md#reg-791))?
- [ ] **HRDS+ limits for the other parameters.** The ranges in both manuals
      are mostly the controller's. The vendor considers printing the limits of
      the HRDS+ in the technical handbook ([V#205]). When they are out, add
      them to the page (footnote ¹) and to `VENDOR_LIMITS` (ADR-0040). Today only
      [PE06_CmpMod_MinPerc](../doc/references/MODBUS_REGISTERS.md#pe06), [PE07_CmpMod_MaxPerc](../doc/references/MODBUS_REGISTERS.md#pe07), [PE21_MinPerc_CmpIntegration](../doc/references/MODBUS_REGISTERS.md#pe21), [PE22_MaxPerc_CmpIntegration](../doc/references/MODBUS_REGISTERS.md#pe22) and [PU11_Evaporation_Setpoint](../doc/references/MODBUS_REGISTERS.md#pu11) have one.
- [ ] **[PA20_Diff_HighHumWarning](../doc/references/MODBUS_REGISTERS.md#pa20) as an installer row?** It is readable (T42) but has no row;
      it only matters with a humidity probe (AL02).
- [ ] **Remote fan request** ([SupplyFan_RemoteRequest](../doc/references/MODBUS_REGISTERS.md#reg-1116), R/O) is not exposed; the display's manual
      request ([SupplyFan_ManualRequest](../doc/references/MODBUS_REGISTERS.md#reg-1114)) is ([*Manual fan request (display)*](../doc/entity-reference.md#manual-fan-request-display)). Expose it?

[V#44]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_3#907283
[V#78]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#927224
[V#116]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#930842
[V#202]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947813
[V#205]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947833
