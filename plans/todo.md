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

- [ ] **Enables gate the requests.** Confirm that with an enable off the unit
      ignores the matching request, that it keeps a request written while the
      enable was off, and starts it once the enable is turned on
      (`UNIT_BEHAVIOUR.md` §4.3, [INFERRED]). Entities (setup device):
      *Enable on/off via Modbus ([PH02](../doc/references/MODBUS_REGISTERS.md#ph02))* gates [*Unit on/off request*](../doc/entity-reference.md#unit-on-off-request);
      *Enable dehumidify (DEU) via Modbus ([PH28](../doc/references/MODBUS_REGISTERS.md#ph28))* gates [*Dehumidify request*](../doc/entity-reference.md#dehumidify-request);
      *Enable integration (INT) via Modbus ([PH27](../doc/references/MODBUS_REGISTERS.md#ph27))* gates *Integration request*.
- [ ] **Power cycle with a request on.** The on/off state survives a power
      cycle (T30); do [*Dehumidify request*](../doc/entity-reference.md#dehumidify-request) ([1140](../doc/references/MODBUS_REGISTERS.md#reg-1140)) and *Integration request*
      ([1139](../doc/references/MODBUS_REGISTERS.md#reg-1139)) survive too? Power-cycle once with a dehumidify request on.
- [ ] **An OFF always wins** over an ON from any source (display/DI/Modbus),
      per the manual [MB p.5].
- [ ] **Exact read-back lag per register.** ON and OFF are bracketed for [1140](../doc/references/MODBUS_REGISTERS.md#reg-1140)
      and the OFF of [1105](../doc/references/MODBUS_REGISTERS.md#reg-1105) (T39): the 25 s re-read of `PENDING_RECHECK_SECONDS`
      caught every ON, OFF once at 12 s. Debug logging for
      `custom_components.innova_hrds` ("HRDS+ confirmed <key>=<value> after
      N s") would give the rest: ON of [1105](../doc/references/MODBUS_REGISTERS.md#reg-1105), and the season (T31; its write
      time is not in the history).

## 2. Start and stop of a dehumidify (DEU) cycle

Data: `tests/devices/runs/` and T11–T22, T32–T38. Log at 5 s with
`diagnose_hrds.py --watch` for the items below.

- [ ] **Does [PE32](../doc/references/MODBUS_REGISTERS.md#pe32) end long runs?** At 90 min the compressor stopped 92 to 94
      minutes after each start (T34); hej.luft's value is 255 min. Log a
      dehumidify run of over 2 hours at 255 min: if it runs past 94 minutes, that
      confirms what HB 6.3 says about PE32 (`UNIT_BEHAVIOUR.md` §6.3).
- [ ] **Run-on times after a stop.** Seen only at 1-minute resolution (T19, T36,
      T38). Log the compressor stop against [PE02](../doc/references/MODBUS_REGISTERS.md#pe02),
      V3V + PM closing against [Pb01](../doc/references/MODBUS_REGISTERS.md#pb01) and the fan run-on against
      [PF03](../doc/references/MODBUS_REGISTERS.md#pf03); the stops logged for [#94](https://github.com/mikopp/homeassistant-innova-hrds/issues/94) (compressor ramps) can serve.
- [ ] **Supply fan running and the climate action on the next stop.** No run since
      0.9.5 installed that sensor (`doc/tested-setups.md`). On 0.9.4
      `hvac_action` read *Idle* while the fan ran on at 40 % (T19): check
      against ADR-0028.
- [ ] **Does the fan stand still while the delay runs?** [1119](../doc/references/MODBUS_REGISTERS.md#reg-1119) read `off` and
      [639](../doc/references/MODBUS_REGISTERS.md#reg-639) read 0 between damper and fan at every poll, and `wait_on` was never
      read (T35). Log [1119](../doc/references/MODBUS_REGISTERS.md#reg-1119) and [639](../doc/references/MODBUS_REGISTERS.md#reg-639) every 5 s through a start for a short
      `wait_on`, and look at the fan; also [639](../doc/references/MODBUS_REGISTERS.md#reg-639) in `wait_off`.
      [*Supply fan running*](../doc/entity-reference.md#supply-fan-running) and [*Recirculation active*](../doc/entity-reference.md#recirculation-active) depend on
      it.
- [ ] **First anti-stagnation pulse after a stop: 1 or 2 hours?** 2 hours after
      a clean stop (T20); about 1 hour after the sniffing pulse of an AL03 stop
      (T37). Needs a second clean stop with the unit left on in standby for
      over 2 hours.
- [ ] **[PU13](../doc/references/MODBUS_REGISTERS.md#pu13) at the handbook default (22 °C).** At the shipped 10 °C the
      compressor started without a room probe (T15). Only worth testing if
      [PU13](../doc/references/MODBUS_REGISTERS.md#pu13) is ever raised.

## 3. Fan

The fan is read-only (ADR-0034); the band is the Modbus lever (`UNIT_BEHAVIOUR.md`
§6.1). All fan-speed tests, the integration fan request (1112), 0–10 V on FAN+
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
      1. Record [1614](../doc/references/MODBUS_REGISTERS.md#reg-1614), [1853](../doc/references/MODBUS_REGISTERS.md#reg-1853) ([PF28](../doc/references/MODBUS_REGISTERS.md#pf28)), [1647](../doc/references/MODBUS_REGISTERS.md#reg-1647) ([PF10](../doc/references/MODBUS_REGISTERS.md#pf10)), [1698](../doc/references/MODBUS_REGISTERS.md#reg-1698) ([PS01](../doc/references/MODBUS_REGISTERS.md#ps01)), [1831](../doc/references/MODBUS_REGISTERS.md#reg-1831) ([HC03](../doc/references/MODBUS_REGISTERS.md#hc03)),
         [1832](../doc/references/MODBUS_REGISTERS.md#reg-1832) ([HC04](../doc/references/MODBUS_REGISTERS.md#hc04)), [1838](../doc/references/MODBUS_REGISTERS.md#reg-1838) ([HD01](../doc/references/MODBUS_REGISTERS.md#hd01)) to restore them afterwards.
      2. Run the MVHR at 150 m³/h or more, start DEU (enables on, INT off).
      3. Write [PF28](../doc/references/MODBUS_REGISTERS.md#pf28) ← 0. (A [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) write below the band is refused, T27, and
         one inside it is not kept, T23, so [PM20](../doc/references/MODBUS_REGISTERS.md#pm20) alone does nothing.)
      4. After [PS01](../doc/references/MODBUS_REGISTERS.md#ps01) plus the start delays read [639](../doc/references/MODBUS_REGISTERS.md#reg-639), [1117](../doc/references/MODBUS_REGISTERS.md#reg-1117), [1119](../doc/references/MODBUS_REGISTERS.md#reg-1119), [1112](../doc/references/MODBUS_REGISTERS.md#reg-1112), [1134](../doc/references/MODBUS_REGISTERS.md#reg-1134),
         `Packed_DO1` ([384](../doc/references/MODBUS_REGISTERS.md#reg-384)) bits 8–9, [1122](../doc/references/MODBUS_REGISTERS.md#reg-1122), [1121](../doc/references/MODBUS_REGISTERS.md#reg-1121), `PackedAlarm_1` ([768](../doc/references/MODBUS_REGISTERS.md#reg-768)) bit 10
         (AL11). Check physically whether the fan turns and whether air is
         drawn in at the recirculation grille.
      5. Restore the recorded values.

  Options to keep the damper closed with the fan off (Modbus only):
  * **A.** [PF28](../doc/references/MODBUS_REGISTERS.md#pf28) ← 0, [PF10](../doc/references/MODBUS_REGISTERS.md#pf10) ← 100 and a low fan request. Likely not
    working: HB 6.5 opens the damper on every request; [V#78].
  * **B.** Inverting the damper output ([HD01](../doc/references/MODBUS_REGISTERS.md#hd01) = 9): [#96](https://github.com/mikopp/homeassistant-innova-hrds/issues/96).
  * **C.** [HD01](../doc/references/MODBUS_REGISTERS.md#hd01) ← 0 ([V#78]). Check whether the compressor still
    starts.
  * **D.** With B: [HC04](../doc/references/MODBUS_REGISTERS.md#hc04) ([1832](../doc/references/MODBUS_REGISTERS.md#reg-1832)) 1 → 0 and [HC03](../doc/references/MODBUS_REGISTERS.md#hc03) ([1831](../doc/references/MODBUS_REGISTERS.md#reg-1831)) 0 → 1, so the
    controller drives a "fan" on the empty AO3. Check whether the compressor
    still starts and whether AL25 (I/O configuration) comes. With the unit OFF, write [HC03](../doc/references/MODBUS_REGISTERS.md#hc03) before [HC04](../doc/references/MODBUS_REGISTERS.md#hc04), and never leave
    [HC04](../doc/references/MODBUS_REGISTERS.md#hc04) = 0 alone: no output is then allocated to the supply fan.

  Side effects: after D, [639](../doc/references/MODBUS_REGISTERS.md#reg-639), [1119](../doc/references/MODBUS_REGISTERS.md#reg-1119), [1112](../doc/references/MODBUS_REGISTERS.md#reg-1112) and [*Supply fan airflow*](../doc/entity-reference.md#supply-fan-airflow)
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
      * [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) reads 11.0 °C before the compressor starts and 6.0 °C after
        *Dry*; the evaporator settles on each.
      * One [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) write per change, none for the second *Dry* (the log
        says "already holds").
      * The unit keeps the value: read [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) again after an hour and after a
        power cycle.
      * No false `evaporator_above_target` in the
        [*Water circuit check*](../doc/entity-reference.md#water-circuit-check).
- [ ] **How late does [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) read back after a write?** Requests and the
      season do so by up to about 30 s (T8, T31, T39); for [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) it is not
      known. The integration waits up to 25 s (`PENDING_RECHECK_SECONDS`).
      1. In the run above note N from "HRDS+ confirmed inst_pu11=… after N s".
         "did not confirm inst_pu11" means later than 25 s, or not kept.
      2. Choose *Cool* and *Dry* within a few seconds: [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) must end at
         6.0 °C, with one write each.
      3. Does the compressor follow the new value at once, or only when it reads
         back?

      If it takes longer than 25 s, raise the wait for [PU11](../doc/references/MODBUS_REGISTERS.md#pu11): until then a
      second write and a false evaporator warning are possible. The delay
      alone can be measured in any season, with no request: set the installer
      number, then press
      [*Refresh installer parameters*](../doc/entity-reference.md#refresh-installer-parameters) every few seconds.
      Put the old value back afterwards.
- [ ] **Supply air and ducts when cooling.** In the same run log the supply air
      after the unit, and temperature and humidity around the duct, at 11 °C and,
      if the duct stays dry, at a lower setting. This checks the estimate in
      [`doc/using.md`](../doc/using.md#cooling-and-the-supply-ducts) and the default of 11 °C, and gives
      data for [#123](https://github.com/mikopp/homeassistant-innova-hrds/issues/123).
- [ ] **INT with [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) off (water above [PU08](../doc/references/MODBUS_REGISTERS.md#pu08)).** Set
      [*Force dehumidify when cooling*](../doc/entity-reference.md#force-dehumidify-when-cooling) off, request Cool with no DEU:
      the compressor should stay off. Does the valve/pump run and does the
      supply air cool? Undocumented "passive cooling"; restore [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) on
      afterwards.
- [ ] **INT + DEU with [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) off.** The same as INT with [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) on (internal
      valve closed, cold air), or does DEU's reheat win? Read [1124](../doc/references/MODBUS_REGISTERS.md#reg-1124) and the
      supply air temperature (section 8).

## 5. Water circuit and the passive path (early summer)

- [ ] **Passive path (water below [PU08](../doc/references/MODBUS_REGISTERS.md#pu08)).** With water ([501](../doc/references/MODBUS_REGISTERS.md#reg-501)) below [PU08](../doc/references/MODBUS_REGISTERS.md#pu08) ([1695](../doc/references/MODBUS_REGISTERS.md#reg-1695),
      10 °C) and a DEU or INT request in summer: `compressor_status` ([1122](../doc/references/MODBUS_REGISTERS.md#reg-1122))
      stays off, `water_valve_pump` ([1126](../doc/references/MODBUS_REGISTERS.md#reg-1126)) is On, supply air colder and drier.
      Note which way [1124](../doc/references/MODBUS_REGISTERS.md#reg-1124) goes.
- [ ] **[PU09](../doc/references/MODBUS_REGISTERS.md#pu09) second step.** In the same state, does the compressor join after
      [PU10](../doc/references/MODBUS_REGISTERS.md#pu10) ([1697](../doc/references/MODBUS_REGISTERS.md#reg-1697), 120 min) while the request is on, and stop when the request
      is satisfied?
- [ ] **Does the unit judge the first, standing brine reading?** At the
      request start the probe reads the warm standing brine (18.3 °C), then
      14.8 °C once V3V + PM flow (T17). If the brine flows below [PU08](../doc/references/MODBUS_REGISTERS.md#pu08) but
      stands above it, does the unit take the passive path or start the
      compressor, and do [PC07](../doc/references/MODBUS_REGISTERS.md#pc07)/AL03 judge the standing value?
- [ ] **Brine guard default 8 °C.** With brine at 8–10 °C: requests start,
      the unit runs the passive path, AL16 ([PA43](../doc/references/MODBUS_REGISTERS.md#pa43) = 3 °C) does not trip, and
      the register does not ice up.

## 6. Season and winter

- [ ] **Back to summer.** Only [HB04](../doc/references/MODBUS_REGISTERS.md#hb04) 4 → 3 has been written (T31), and the
      unit stands in winter since 2026-10-30. Write 3 → 4 with [*Season*](../doc/entity-reference.md#season)
      and check the read-back follows at the next read cycle.
- [ ] **Does [PU02](../doc/references/MODBUS_REGISTERS.md#pu02) = 0 also block a Modbus or DI dehumidify request in
      winter,** or only the automatic one?

## 7. Registers, transport and setup checks

- [ ] **Block-read chunking** (`C_MAX_BLOCK=10`, `C_MAX_GAP=8` in
      `const.py`). 120 got no reply through the gateway (T9); 10 covers the
      map. The hub halves a block that is not answered and falls back to
      per-register reads on an error. Find the real limit (gateway or
      controller) and raise the cap if it is safe.
- [ ] **`hrds_parameters.py restore --apply` on a real unit** (ADR-0039,
      [user page](../doc/parameter-backup.md)). Backup and dry run work (T42).
      `hrds_load.py --apply` too, through the same write code (T43). Open: a full
      `restore --apply`, and `--include-serial` (the vendor says [PH11](../doc/references/MODBUS_REGISTERS.md#ph11) to
      [PH14](../doc/references/MODBUS_REGISTERS.md#ph14) can be written, [V#202]). More urgent since 0.10.3
      ships the program to users.
- [ ] **Our `.map` in the Parameters Manager.** Does it load a file that lacks
      items (commands, passwords)?
- [ ] **Digital inputs in `Packed_logicDI1` (257).** Confirm `remote_contact_closed`
      (bit 0) by opening the OFF/OFF contact (factory bridge) once. Close the
      `DEU` and `INT` contacts once: bits 4-5 and 6-7 are taken to read 1
      (`sources` of [*Dehumidify request active*](../doc/entity-reference.md#dehumidify-request-active)), also with [HA06](../doc/references/MODBUS_REGISTERS.md#ha06) inverted.
      The unit's other fields there read 2: if an unallocated `DEU` or `INT`
      input does too, `sources` stays unknown on such a unit. More urgent since
      0.10.3 ships `sources` to users.

## 8. Needs another unit, a display, a probe or extra wiring

- [ ] **Other variants' identity.** The vendor does not know whether
      variants report a different product code.
      Does an HRDS+ 50, a supply-only unit, a 2025 unit (firmware 4.7) or a
      9.4 unit report an `EPB9…` product code (FC 43)? Loosen
      `EXPECTED_PRODUCT_PREFIX` if not. Also: what does a gateway that does
      not forward FC 43 return?
      The revision string of a 9.3 or 4.7 unit would confirm that
      `V01.00.09.02` is firmware 9.2; the diagnostic sensor [*Firmware*](../doc/entity-reference.md#firmware) shows it.
      With the strings known, the setup check could hint at a [Pb01](../doc/references/MODBUS_REGISTERS.md#pb01) that does not
      fit the firmware.
- [ ] **Firmware 9.4 registers.** 9.4 runs only on the board built from
      November 2026. Does its register map match? A diagnostic dump from a
      9.4 unit answers it.
- [ ] **Firmware 4.7 and lower over Modbus.** Does a 2025 unit accept DEU
      and INT requests over Modbus (PH27/PH28)?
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
- [ ] **Non-`R` unit read-back.** Does `outDO_RecircDamper` ([1134](../doc/references/MODBUS_REGISTERS.md#reg-1134)) read
      `2 = Disable` without recirculation, and what do the fan registers read?
- [ ] **Supply-air temperature.** The unit has no input for a supply air probe,
      so none has been read on the reference unit. The vendor's measurements
      ([V#116]) are in `UNIT_BEHAVIOUR.md` §3.3. Log an external sensor downstream
      of the HRDS through a run to check them here; that also shows what K4 does
      to the air. With about 16.5 °C brine expect below room temperature
      (HB 3.8.5).
- [ ] **Room probe or display: humidity and setpoints.**
      * Room humidity ([505](../doc/references/MODBUS_REGISTERS.md#reg-505)) and the setpoint [PU01](../doc/references/MODBUS_REGISTERS.md#pu01) ([1586](../doc/references/MODBUS_REGISTERS.md#reg-1586)) are whole %RH, no
        ×0.1 (the clamps [PH29](../doc/references/MODBUS_REGISTERS.md#ph29)/[PH30](../doc/references/MODBUS_REGISTERS.md#ph30) read raw 55/65).
      * Target humidity acts only while on + dehumidifying, target
        temperature only in COOL/summer; the [PH29](../doc/references/MODBUS_REGISTERS.md#ph29)/[PH30](../doc/references/MODBUS_REGISTERS.md#ph30) clamps hold.
- [ ] **A failed (wired but broken) probe.** Only `0x8004` and `0x7FFA` have
      been seen in the sentinel window `0x7FF0..0x800F`. What does a broken
      probe read, and does it raise AL28/AL34?
- [ ] **[PU13](../doc/references/MODBUS_REGISTERS.md#pu13) and a DI request.** Does [PU13](../doc/references/MODBUS_REGISTERS.md#pu13) veto a dehumidify request from
      the `DEU` contact? Needs a contact on the input.
- [ ] **Winter heating evidence.** `hub.is_heating` needs the valve/pump
      output on, no AL04, compressor off and water at or above [PC08](../doc/references/MODBUS_REGISTERS.md#pc08). Confirm on
      a unit on a heating circuit that this is when the supply air warms, and
      that AL04 raises below [PC08](../doc/references/MODBUS_REGISTERS.md#pc08). Not possible on brine.
- [ ] **Fan tachometer.** No input is allocated to it (T21), so the RPM reads
      0. Installer question: can the fan's tachometer wire go to a free input
      (function 45/46)?

## 9. Integration decisions (no hardware needed)

- [ ] **[*Season*](../doc/entity-reference.md#season) jumps back after a write.** It shows the old season
      until the next read cycle (T31), because `season` is not in
      `PENDING_KEYS`. Add it, so it shows the command until confirmed like the
      requests? Check against ADR-0006 first.
- [ ] Should the operation gate refuse climate `hvac_mode` writes with a
      friendlier message (it surfaces the `ServiceValidationError` today)?
- [ ] **`water_below_compressor_limit`** puts the water check on `attention`
      during normal passive operation. Once the passive path is confirmed
      (section 5), decide whether it becomes an informational attribute.
- [ ] **Alarm detail.** AL03, AL04, AL11, AL12, AL16, AL22, AL28 and AL34 are
      binary sensors. Expose the other alarm bits and the `BMS_ALxx` reset
      registers ([785](../doc/references/MODBUS_REGISTERS.md#reg-785)/[786](../doc/references/MODBUS_REGISTERS.md#reg-786)/[791](../doc/references/MODBUS_REGISTERS.md#reg-791))?
- [ ] **HRDS+ limits for the other parameters.** The ranges in both manuals
      are mostly the controller's. The vendor considers printing the limits of
      the HRDS+ in the technical handbook ([V#205]). When they are out, add
      them to the page (footnote ¹) and to `VENDOR_LIMITS` (ADR-0040). Today only
      [PE06](../doc/references/MODBUS_REGISTERS.md#pe06), [PE07](../doc/references/MODBUS_REGISTERS.md#pe07), [PE21](../doc/references/MODBUS_REGISTERS.md#pe21), [PE22](../doc/references/MODBUS_REGISTERS.md#pe22) and [PU11](../doc/references/MODBUS_REGISTERS.md#pu11) have one.
- [ ] **[PA20](../doc/references/MODBUS_REGISTERS.md#pa20) as an installer row?** It is readable (T42) but has no row;
      it only matters with a humidity probe (AL02).
- [ ] **Remote fan request** ([1116](../doc/references/MODBUS_REGISTERS.md#reg-1116), R/O) is not exposed; the display's manual
      request ([1114](../doc/references/MODBUS_REGISTERS.md#reg-1114)) is ([*Manual fan request (display)*](../doc/entity-reference.md#manual-fan-request-display)). Expose it?

[V#44]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_3#907283
[V#78]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#927224
[V#116]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#930842
[V#202]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947813
[V#205]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947833
