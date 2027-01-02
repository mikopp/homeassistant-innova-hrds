# HRDS+ — how we know it: units, tests and sources

The evidence behind [`UNIT_BEHAVIOUR.md`](UNIT_BEHAVIOUR.md): which units were tested, what was
seen on them and when, and the vendor's posts. What it *means* for the behaviour is only in
`UNIT_BEHAVIOUR.md`; the rules for both pages are in
[ADR-0043](../../.claude/rules/adr/0043-the-behaviour-page-explains-the-unit-and-marks-what-is-not-understood.md).

## Source tags

| Tag | Meaning |
|-----|---------|
| `[HB 6.3]` | Technical handbook `HRDS+_Technisches_Handbuch_DE.pdf` (text: `.txt`), section number. The end-user handbook (`HRDS+_Benutzerhandbuch_DE.pdf`) is a word-for-word subset of HB §2.4, §5.2, §7 and §9, so it is cited as HB. |
| `[MB p.7]` | Modbus manual `HRDS+_Modbus_RTU_RS485_DE.pdf`, page. |
| [`V#76`][V#76] | Statement by the vendor side (user ID `Murphy08`; other IDs need the owner's confirmation, ADR-0027) on energiesparhaus.at: post number, linked to the post. Most are in the thread [HRDS+](https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636); [§5](#5-forum-posts) names the thread of the others. |
| [hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details) | A page of hej.luft's website, linked. |
| `[VC]` | Confirmed by the vendor (hej.luft), November and December 2026. |
| `[FW]` | Parameter files and update guide provided by hej.luft. The parameter files and what they contain: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md). |
| `[F#79]` | Field report by another user in the same threads (not verified here): post number. |
| `[T7]` | **Tested**: seen on a real unit. Each `T` number is a row in [§2](#2-test-log) with unit, date and source. |
| `[INFERRED]` | **Not backed by a source or a test.** Our reading or extrapolation. Open checks are in [`../../plans/todo.md`](../../plans/todo.md). |

When two sources disagree, both are given and the conflict is marked as open until it is
resolved; the newer source does not win by its date. Only a newer vendor post that clearly says
it corrects a document overrides it, and its row in [§5](#5-forum-posts) says so (ADR-0027).

**When does something count as known behaviour?** When we know what it means and how it fits the
intended operation, it happens every time, and nothing suggests it is unsafe. A test on one unit
can show that; a statement of the vendor should back it up. Until then it stays in a box *Observed,
not yet explained* in `UNIT_BEHAVIOUR.md`.

---

## 1. Tested units

| Unit | Model | Firmware | Display / probes | Settings | Water | Tests |
|------|-------|----------|------------------|----------|-------|-------|
| **U1** | HRDS+ 30 `R` `DC`, the reference unit (repository owner) | `V01.00.09.02` (9.2) [T1] | none / none (headless) | As delivered up to 2026-12-28, since then partly hej.luft's values ([§6](#6-factory-values-of-unit-u1)) [T43] | brine, own pump on `PM` in a branch parallel to the heat pump [T38] | T1 to T43 |

No HRDS+ 50, no non-`R` unit and no unit with a display or external probes has been read; what
`UNIT_BEHAVIOUR.md` says about them comes from the documents. Installations the integration has
been used in: [`doc/tested-setups.md`](../tested-setups.md).

**Adding a unit:** give it the next number (U2, …) and a row here, continue the `T` numbers of [§2](#2-test-log) and
name the unit in each row. If it behaves differently from another unit, keep both results, and
say in `UNIT_BEHAVIOUR.md` for which variant, size, firmware or setting each applies. If the
reason is not known, it goes into an *Observed, not yet explained* box with both units.

---

## 2. Test log

"Dump" means
[`tests/devices/hrds_30+_headless_factory_state.json`](../../tests/devices/hrds_30+_headless_factory_state.json)
(read-only diagnostic, taken before the integration wrote anything).

| # | Date | Unit | What | Source |
|---|------|------|------|--------|
| <a id="t1"></a>T1 | 2026-10 | U1 | FC 43/14 identity (basic, regular, extended): `EVCO` / `EPB9ORSINDEU` / `V01.00.09.02`; all four status registers hold documented enum values | dump |
| <a id="t2"></a>T2 | 2026-10 | U1 | As-delivered settings: see [§6](#6-factory-values-of-unit-u1). Unit status `off_by_display` (with [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1, no display) | dump |
| <a id="t3"></a>T3 | 2026-10 | U1 | Unwired analog inputs [AI_TreturnRoom](MODBUS_REGISTERS.md#reg-499), [AI_Toutdoor](MODBUS_REGISTERS_UNUSED.md#reg-500), [AI_Texhaust](MODBUS_REGISTERS_UNUSED.md#reg-502)–[AI_AirQuality](MODBUS_REGISTERS_UNUSED.md#reg-506), [AI_HighPressure](MODBUS_REGISTERS_UNUSED.md#reg-508)–[AI_TfreeCooling](MODBUS_REGISTERS_UNUSED.md#reg-510), [AI_EvaporationPressure](MODBUS_REGISTERS_UNUSED.md#reg-512) read `0x8004`; [AI_RemoteSupply](MODBUS_REGISTERS.md#reg-507) reads `0x7FFA`; water ([AI_Twater](MODBUS_REGISTERS.md#reg-501)) 18.7 °C and evaporator ([AI_Tevaporation](MODBUS_REGISTERS.md#reg-511)) 16.8 °C read real values; inputs 513–519 read 0 (unidentified); the potentiometer request [SupplyFan_RemoteRequest](MODBUS_REGISTERS.md#reg-1116) reads 0 | dump |
| <a id="t4"></a>T4 | 2026-10 | U1 | No alarm bits set ([PackedAlarm_1](MODBUS_REGISTERS.md#reg-768)/[PackedAlarm_2](MODBUS_REGISTERS.md#reg-769)/[PackedAlarm_3](MODBUS_REGISTERS.md#reg-770) = 0, [OR_Alarms](MODBUS_REGISTERS.md#reg-1103) = 0) while OFF by display with no probes | dump |
| <a id="t5"></a>T5 | 2026-10 | U1 | `R` unit: [PG01_MachineType](MODBUS_REGISTERS.md#pg01) = 0; damper output [outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134) = 0 (off); fan status OFF; compressor status OFF; [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112) = 0; K5 ([outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126)) = 0; **K4 ([outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124)) = 1** and [Packed_DO1](MODBUS_REGISTERS.md#reg-384) bits 12–13 = 1 in standby | dump |
| <a id="t6"></a>T6 | 2026-10 | U1 | Season: [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) = 4, [ModeStatus](MODBUS_REGISTERS.md#reg-1110) = Summer DI, [Mode_OperatingMode](MODBUS_REGISTERS.md#reg-1583) = summer, [PC05_ChangeMode_Type](MODBUS_REGISTERS.md#pc05) = 0 | dump |
| <a id="t7"></a>T7 | 2026-10-20 | U1 | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0, [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0, [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) = 1 and a power cycle: still `off_by_display`. First Modbus ON → `on` at once (so [PH01](MODBUS_REGISTERS.md#ph01) and [PH02](MODBUS_REGISTERS.md#ph02) kept their values, [`UNIT_BEHAVIOUR.md` §4.5](UNIT_BEHAVIOUR.md#45-after-a-power-cut)) | [`plans/todo.md`](../../plans/todo.md), PR #31 |
| <a id="t8"></a>T8 | 2026-10-21 | U1 | OFF written to [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105): register read ON for several polls; register and [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) changed together at one later poll | PR #32 |
| <a id="t9"></a>T9 | 2026-10-20 | U1 | Through the RS-485→TCP gateway a 120-register read got no reply at all; 10-register reads covered the whole map | PR #28 |
| <a id="t10"></a>T10 | 2026-10-22 | U1 | A pump on the `PM` output ran when the unit started a request; the water valve/pump read-back ([outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126)) followed. Run-on [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) and the OFF edge not logged | owner |
| <a id="t11"></a>T11 | 2026-10-22 | U1 | First Modbus dehumidify (DEU) request, written 07:03:53. [DehumRequest](MODBUS_REGISTERS.md#reg-1121), damper ([outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134)) and V3V + PM ([outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126)) on within 28 s; fan on 32 to 120 s after the damper; compressor on 6.5 to 8 min after the request and 5 to 7 min after the fan; fan output 50 %, [SupplyFan_Status](MODBUS_REGISTERS.md#reg-1119) on, K4 ([outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124)) = 1 | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| <a id="t12"></a>T12 | 2026-10-22 | U1 | Compressor and evaporator in that run: output 15.7, 32.8, 44.0 %, evaporator 18.2, 5.6, −3.1 °C in three polls; then output stepping down about 6 % per minute and the evaporator back on 6.1 °C at 25 % a few minutes later; MVHR about 100 m³/h | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| <a id="t13"></a>T13 | 2026-10-21/22 | U1 | Anti-stagnation: V3V + PM open about 1 min, shut 60 min (counted from closing), repeat: 22 periodic pulses from 09:33 to 06:56 while ON-standby; one longer pulse (92 s, 96 s) at each Modbus ON | HA history |
| <a id="t14"></a>T14 | 2026-10-21 | U1 | Modbus OFF at 00:03 read `off_by_bms`; no V3V + PM pulse in the 8.5 h until the next Modbus ON at 08:31 | HA history |
| <a id="t15"></a>T15 | 2026-10-22 | U1 | In the dehumidify run, with no room probe: the compressor started ([PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13) as shipped did not veto), no alarm bit set (AL11, AL28, AL34, AL03, AL04, AL16 clear, alarm flag off) | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| <a id="t16"></a>T16 | 2026-10-22 | U1 | The fan was running (confirmed by the owner) while [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117) read 0 before and during; [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) 50 %; [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112) stayed 0 with fan and damper on; [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) and the display request ([SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114)) went 0 to 50 % in the poll in which the fan started | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| <a id="t17"></a>T17 | 2026-10-22 | U1 | Water probe: 21.9 °C standing at 06:50; 19.8 then 17.4 °C right after the 06:57 pulse, creeping back up to 18.3 °C by the request; 14.8 °C two polls after V3V + PM opened, 14.3 to 15.3 °C while flowing. The owner confirms the brine stands in the pipe and warms up | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| <a id="t18"></a>T18 | 2026-10-23 | U1 | Second DEU run, MVHR at 140 to 163 m³/h: fan on 29 to 89 s after the request, compressor 6.4 to 7.4 min after it; evaporator 6.2, −9.6, −6.7, 1.2, 4.7, 6.5 °C, then 6.3 to 6.7 °C at 27 %, no alarm; [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117) = 0, [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112) = 0, K4 ([outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124)) = 1, [AI_Texhaust](MODBUS_REGISTERS_UNUSED.md#reg-502)/[AI_Tdischarge](MODBUS_REGISTERS_UNUSED.md#reg-503) unknown; water probe 16.6 → 18.1 °C with no flow as warmer MVHR air arrived, 17.9 → 16.4 °C after the compressor started; MVHR supply flow 163 → 115 m³/h in the minute the fan started, back to 141 and 157 m³/h | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json) |
| <a id="t19"></a>T19 | 2026-10-22 | U1 | DEU stop, request cleared 07:36:57: [CmpStatus](MODBUS_REGISTERS.md#reg-1122) Wait OFF at 07:37:26; at 07:37:58 compressor off, V3V + PM ([outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126)) off, damper ([outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134)) off, fan Wait OFF at 40 %; fan off at 07:38:53 | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json) |
| <a id="t20"></a>T20 | 2026-10-22 | U1 | After that stop (valve closed by 07:37:58) the first anti-stagnation pulse came at 09:39:57, then 10:40:53, 11:41:54 (hourly), unit ON throughout | HA history |
| <a id="t21"></a>T21 | 2026-10 | U1 | No input allocated to the fan tachometer (functions 45/46): [HA01_AI1_Allocation](MODBUS_REGISTERS.md#ha01) = 58, [HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02) = [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) = 0, [HA04_AI4_Allocation](MODBUS_REGISTERS.md#ha04) = 52, [HA05_AI5_Allocation](MODBUS_REGISTERS.md#ha05) = 47, [HA06_AI6_Allocation](MODBUS_REGISTERS.md#ha06) = 6, [HA07_AI7_Allocation](MODBUS_REGISTERS.md#ha07) = 8, [HA08_AI1_Epj_Allocation](MODBUS_REGISTERS_UNUSED.md#ha08)..[HA18_AI2_Evj_Allocation](MODBUS_REGISTERS_UNUSED.md#ha18) = 0, [HB01_DI1_Allocation](MODBUS_REGISTERS.md#hb01) = 27, [HB02_DI2_Allocation](MODBUS_REGISTERS.md#hb02) = 26, [HB03_DI3_Configuration](MODBUS_REGISTERS.md#hb03) = 2, [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) = 4, [HB05_DI1_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hb05)..[HB07_DI3_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hb07) = 0. Read again on the running unit on 2026-10-23 (fan on at 50 %): the same allocations, [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117) = 0 | dump; `diagnose_hrds.py` 2026-10-23 |
| <a id="t22"></a>T22 | 2026-10-22/23 | U1 | [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) and the display request ([SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114)) 0 → 50 % when the fan started (both runs) and 50 → 0 % at the stop (07:37:58), with no write from Home Assistant to [PM20](MODBUS_REGISTERS.md#pm20). Again on 2026-10-23: 0 at the end of a request (11:29:56), 50 at the next fan start (11:43:12) | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json), [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| <a id="t23"></a>T23 | 2026-10-23 | U1 | Fan speeds inside the band ([PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28)..[PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10) = 50–85 %: 60, 55 %) written to [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) during the DEU run from 11:43, before the band changes of T24–T26: the unit acknowledged the writes; none had any effect, the read-back stayed at 50 % (= [PF28](MODBUS_REGISTERS.md#pf28)) | owner; Home Assistant log |
| <a id="t24"></a>T24 | 2026-10-23 | U1 | DEU run from 11:43:12 (compressor on 11:49:15), fan at 50 %. [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) 50 → 45 at 11:58:37: [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) and [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) stayed at 50 %. ([PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27) 50 → 45 → 50 at 11:58:22 / 11:58:53 does not apply to DEU) | [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| <a id="t25"></a>T25 | 2026-10-23 | U1 | Same run, [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) 45 → 55 at 12:57:03: [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) and [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) read 55 % in the same poll | [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| <a id="t26"></a>T26 | 2026-10-23 | U1 | Same run, later, [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) 55 → 50: [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) and [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) stayed at 55 % | owner; [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| <a id="t27"></a>T27 | 2026-10-23 | U1 | [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) writes below the band minimum ([PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) = 50 %) during DEU runs were refused with Modbus exception 04 (FC 06 → 0x86): 40 % eleven times 11:28:38–11:29:05 (run from 10:44), 45 % at 11:52:15 (run from 11:43) | Home Assistant log |
| <a id="t28"></a>T28 | 2026-10-23 | U1 | During the run from 11:43, `diagnose_hrds.py --watch` reading [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20), [SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114) and [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) every 0.5 s while 60, 55, 50 and 45 % were written to [PM20](MODBUS_REGISTERS.md#pm20): no change of [PM20](MODBUS_REGISTERS.md#pm20), [SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114) or [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) was seen (50 needed no write, 45 was refused, T27) | owner, watch output |
| <a id="t29"></a>T29 | 2026-10-23 | U1 | Hour counters count whole hours: [PM01_SupplyFan_Hours](MODBUS_REGISTERS.md#pm01) 0 → 1 and [PM04_Cmp_Hours](MODBUS_REGISTERS.md#pm04) 0 → 1 at 11:59 after about 1.6 h of fan and 1.1 h of compressor run time since the factory dump (Home Assistant history of [SupplyFan_Status](MODBUS_REGISTERS.md#reg-1119) / [CmpStatus](MODBUS_REGISTERS.md#reg-1122)). At ×0.1 h they would read about 16 and 11. Again at 20:21: [PM01](MODBUS_REGISTERS.md#pm01) = 7 and [PM04](MODBUS_REGISTERS.md#pm04) = 6 after about 7.1 h of fan and 6.1 h of compressor (nothing ran after 17:27). The odd neighbours [PM00_Limit_FansHours (High)](MODBUS_REGISTERS.md#reg-1603), [PM01_SupplyFan_Hours (High)](MODBUS_REGISTERS.md#reg-1605), [PM03_Limit_CmpHours (High)](MODBUS_REGISTERS_UNUSED.md#reg-1609), [PM04_Cmp_Hours (High)](MODBUS_REGISTERS.md#reg-1611) read 0 in both dumps, as high words do below 65536 h, so this does not show whether the unit uses them. [PM00_Limit_FansHours](MODBUS_REGISTERS.md#pm00)/[PM03_Limit_CmpHours](MODBUS_REGISTERS_UNUSED.md#pm03) read 20000, the handbook's "2000.0, Hours x10", so the display shows raw ÷ 10 in units of 10 h | dumps (factory, 2026-10-23 11:59 and 20:21); HA history |
| <a id="t30"></a>T30 | 2026-10 | U1 | Power cycle: the unit came back in the on/off state written to [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105). No DEU or INT request was on at the time | owner |
| <a id="t31"></a>T31 | 2026-10-30 | U1 | [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) written 4 → 3: the read-back still showed summer right after the write and showed winter at the next read cycle (20:48:59), a lag as for the other registers (T8, T11). No contact on DI4. 3 → 4 not written | owner; HA history |
| <a id="t32"></a>T32 | 2026-10-22/23 | U1 | Compressor hold in three runs, polls (t1, t2]: request written → compressor on 417–479, 414–475, 450–511 s; damper read → on 389–451, 384–445, 422–483 s; fan on → on 297–419, 295–416, 302–422 s. The third start came 18.3–19.3 min after the previous compressor stop and 58–59 min after the previous start. [CmpStatus](MODBUS_REGISTERS.md#reg-1122) read OFF until ON at each | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t33"></a>T33 | 2026-10-23 | U1 | [CmpStatus](MODBUS_REGISTERS.md#reg-1122) Wait ON six times within one request: seen 13:22:13, 15:02:16, 16:41:13, 17:04:14, 17:12:16, 17:19:13; ON at 13:27:13, 15:07:12, 16:46:15, 17:09:12, 17:16:12, 17:24:12, about 300 s after each stop. Shortest start-to-start 361–480 s (17:09:12 → 17:16:12) | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t34"></a>T34 | 2026-10-23 | U1 | Compressor stops with the request on and no alarm: ON 11:49:15, Wait OFF 13:21:17 at 30.5 %; ON 13:27:13, Wait OFF 15:01:14 at 24.1 %; ON 15:07:12, Wait OFF 16:40:11 at 29.2 %. Evaporator 6 → 15 °C while off. [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) reads 90 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); dump |
| <a id="t35"></a>T35 | 2026-10-22/23 | U1 | Three fan starts: [SupplyFan_Status](MODBUS_REGISTERS.md#reg-1119) OFF and [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) = 0 at the polls 32 s (07:04:53), 29 s (10:43:17) and 61 s (11:42:13) after the damper read on; ON and 50 % together at the next poll. Wait ON was never read | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t36"></a>T36 | 2026-10-23 | U1 | DEU stop, request cleared 11:29:09: [CmpStatus](MODBUS_REGISTERS.md#reg-1122) Wait OFF at 11:29:21 (26.5 %); at 11:29:56 compressor off (1.0 %), V3V + PM off, damper off, fan on at 50 %; fan off and 0 % at 11:30:57 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t37"></a>T37 | 2026-10-23/30 | U1 | After the AL03 stop the valve opened 17:29:12–17:30:47 (180 s after closing, [Pb03_WaitTime_SniffingValve](MODBUS_REGISTERS.md#pb03)), then at 18:30:15, 19:31:17, 20:32:15, 21:34:18, 22:35:15. Modbus OFF read at 22:39:41 on 2026-10-23: no pulse up to at least 2026-10-30 22:29 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); HA history |
| <a id="t38"></a>T38 | 2026-10-23 | U1 | Brine flow lost during a DEU run while the heat pump compressor ran (17:01:35–17:27:29): the heat pump's pump overpowers the unit's small `PM` pump (owner). Water 17.3 °C at 17:01:15, 31.0 at 17:02:12, 45.9 at 17:04:14, 27.1 at 17:09:12, then above 30 °C from (17:10:13, 17:11:12]. AL12 and [CmpStatus](MODBUS_REGISTERS.md#reg-1122) Alarm at 17:11:12, clear at 17:12:16. AL03 at (17:25:12, 17:26:12]: [DehumRequest](MODBUS_REGISTERS.md#reg-1121) off with the Modbus request on; compressor status off, V3V + PM off, damper off, fan Wait OFF at 40 %, fan off 17:27:12; output 45.2 % falling to 0 by 17:29:12. Modbus request cleared 17:30:18; AL03 clear at 17:30:47 with water 34.3 °C | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); owner |
| <a id="t39"></a>T39 | 2026-10-22/23 | U1 | Write to first read-back, with re-reads at 3, 6, 12 and 25 s: [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) on → [DehumRequest](MODBUS_REGISTERS.md#reg-1121) 28, 30, 28 s (not yet at the 12 s re-read); off → 29 s and 12 s (not yet at 6 s); [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) off → [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) 26 s | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t40"></a>T40 | 2026-10-20/30 | U1 | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) and [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) read 0 in the dumps of 2026-10-20 23:53 and 2026-10-23 11:59 and 20:21 and in the read-back up to 2026-10-30, with no change recorded | dumps; [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t41"></a>T41 | 2026-10-23 | U1 | Dumps against the factory dump. During DEU at 11:59: [Packed_DO1](MODBUS_REGISTERS.md#reg-384), [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639), [outAO_Cmp](MODBUS_REGISTERS.md#reg-641), [SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114), [SupplyFan_Status](MODBUS_REGISTERS.md#reg-1119), [DehumRequest](MODBUS_REGISTERS.md#reg-1121), [CmpStatus](MODBUS_REGISTERS.md#reg-1122), [outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126), [outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134), [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140), [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) at their running values, all back at 20:21; [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112) = 0, [outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124) = 1, [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117) = 0, no alarm bit. Setup: [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01), [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02), [PG03_EnableFreeCoolingHeating](MODBUS_REGISTERS_UNUSED.md#pg03), [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00). On: [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104), [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105). Counters [PM01_SupplyFan_Hours](MODBUS_REGISTERS.md#pm01), [PM04_Cmp_Hours](MODBUS_REGISTERS.md#pm04). The clock [CLOCK_RTC](MODBUS_REGISTERS.md#reg-1101)/[CLOCK_RTC (High)](MODBUS_REGISTERS.md#reg-1102) rose by 60.04 h from the dump of 2026-10-20 23:53 to 2026-10-23 11:59 and by 8.42 h to 20:21, so it counts seconds; from 2000-01-01, as the manual's range says, it read 2009-01-01 in the factory dump: it is not set | dumps; [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| <a id="t42"></a>T42 | 2026-12-27 | U1 | Firmware 9.2: `hrds_parameters.py backup` read every parameter of hej.luft's files except the commands and passwords (353 of 372 keys), with no Modbus exception and no value outside the ranges of `MODBUS_REGISTERS.md`. Among them the time slots [F1_Monday_p1](MODBUS_REGISTERS.md#reg-1499) to [F4_Sunday_h4 (High)](MODBUS_REGISTERS.md#reg-1582). A dry-run `restore` of that backup found all 347 writable registers equal. Against hej.luft's `HRDS+30_noDisplay_FW9.2.map` 36 differ; of the 33 of them in the factory dump, 31 still hold the value the unit shipped with. Nothing was written | owner; dump |
| <a id="t43"></a>T43 | 2026-12-28 | U1 | Firmware 9.2: `hrds_load.py --apply` wrote hej.luft's values of 2026-02-25 for the HRDS+ 30, all but [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) and [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01): [PF01_MinTimeOnFan](MODBUS_REGISTERS.md#pf01) 10 s, [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03) 0 s, [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) and [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) 55 %, [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) 30 s, [Pb02_ActiveTime_SniffingValve](MODBUS_REGISTERS.md#pb02) 60 s, [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08) 99 min, [PA11_NumberEvents_WaterFlow](MODBUS_REGISTERS_UNUSED.md#pa11) 3, [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16) 600 s, [PH19_MinPPM_AirQuality](MODBUS_REGISTERS.md#ph19) 16, [PU12_Evaporation_DeadZone](MODBUS_REGISTERS.md#pu12) 1.0 °C, [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) 255 min. Runs before this date used the shipped values ([§6](#6-factory-values-of-unit-u1)). A dry run with the same file afterwards found nothing to write: the unit holds all of them | owner |
| <a id="t44"></a>T44 | 2027-01-01 | U1 | [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11) set to 7.0 °C with the installer number, no request on: the single read right after the write already returned 7.0 °C, and it stayed. One press of [*Refresh installer parameters*](../entity-reference.md#refresh-installer-parameters) (30 reads) took about 30 s, including any wait for a running poll; with *Modbus Polling* off on the Waveshare gateway, 5 to 10 s | owner, seen in Home Assistant |
| <a id="t45"></a>T45 | 2027-01-02 | U1 | Unit OFF, [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) written from Home Assistant to summer (4), then back to winter (3), no contact on DI4. [HB04](MODBUS_REGISTERS.md#hb04), [Mode_OperatingMode](MODBUS_REGISTERS.md#reg-1583) and [ModeStatus](MODBUS_REGISTERS.md#reg-1110) changed together each time (11:27:54 and 11:28:12), a few seconds after the command, whose time was not noted; [ModeStatus](MODBUS_REGISTERS.md#reg-1110) read "summer by digital input", then "winter by digital input" | owner; HA activity log |
| <a id="t46"></a>T46 | 2027-01-02 | U1 | [PM88_Calibration_RemoteFansProbe](MODBUS_REGISTERS.md#pm88) written with `mbpoll` (FC 06), no potentiometer connected. Raw 11: accepted, read 11. Raw 1001: refused with "Slave device or server failure" (exception 04), but the register then read 1000, not 11. Raw 0: accepted, read 0. So the upper limit is raw 1000 and, with the documented ±10 %, the scale is ×0.01. Values below 0 not tried | owner; `mbpoll` output |
| <a id="t47"></a>T47 | 2027-01-02 | U1 | Holding registers from [F1_Monday_p1](MODBUS_REGISTERS.md#reg-1499) read with `mbpoll` (FC 03) through the Waveshare gateway, *Modbus Polling* off: blocks of 10, 64, 100 and 120 registers all answered, each twice. The 79 parameters of the range that the backup of the same day holds had the same values. Larger blocks with FC 04 were not tried. That *Modbus Polling* caused the missing reply in [T9](#t9) fits, but was not tested | owner, `mbpoll` |
| <a id="t48"></a>T48 | 2027-01-02 | U1 | Winter, no requests, unit OFF by BMS ([sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) = 2, [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) = 0), [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0, `OFF/OFF` contact closed, written with `mbpoll`. [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) = 0 and nothing else: [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) read 5 (ON) after 30 s and again 60 s later. [PH02](MODBUS_REGISTERS.md#ph02) = 1, then [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) = 0: [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) read 2 again. In a first run [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) = 1 was also written while [PH02](MODBUS_REGISTERS.md#ph02) was 0: accepted, and still 1 after 60 s. Whether that ON is ignored cannot be told, the unit being on already | owner, `mbpoll`; [#169](https://github.com/mikopp/homeassistant-innova-hrds/issues/169) |
| <a id="t49"></a>T49 | 2027-01-02 | U1 | Winter, unit OFF by BMS, nothing wired to `DEU` and `INT`, written with `mbpoll`. [HA06_AI6_Allocation](MODBUS_REGISTERS.md#ha06) = 6, [HA07_AI7_Allocation](MODBUS_REGISTERS.md#ha07) = 8: [Packed_logicDI1](MODBUS_REGISTERS.md#reg-257) = 43525, so both inputs read 0. Both set to 0: after 10 s [Packed_logicDI1](MODBUS_REGISTERS.md#reg-257) = 43685, so both read 2 and no other input changed. Set back to 6 and 8: 43525 again. [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) stayed 2 (OFF) | owner, `mbpoll`; [#173](https://github.com/mikopp/homeassistant-innova-hrds/issues/173) |

## 3. Details behind the log

Readings of several tests together, for whoever repeats or continues them. All on U1.

**Terminals and outputs as allocated** [T2, T21]

* AI1 (`FAN+`) [HA01_AI1_Allocation](MODBUS_REGISTERS.md#ha01) = 58 (fan potentiometer 0–10 V); AI2 and AI3 (M2, M3) [HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02) = [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) = 0,
  unused; AI4 evaporator probe, AI5 water probe; AI6 and AI7 (M6, M7) [HA06_AI6_Allocation](MODBUS_REGISTERS.md#ha06) = 6 and [HA07_AI7_Allocation](MODBUS_REGISTERS.md#ha07) = 8, the
  DEU and INT contacts; DI1 high-pressure and DI2 low-pressure switch; DI3 (M8) [HB03_DI3_Configuration](MODBUS_REGISTERS.md#hb03) = 2,
  remote on/off; DI4 (M9) [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) = 4, season, no contact wired [T31]; AO2 and AO3 [HC02_AO2_Allocation](MODBUS_REGISTERS.md#hc02) = [HC03_AO3_Allocation](MODBUS_REGISTERS.md#hc03) = 0.
* The expansion inputs ([HB05_DI1_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hb05)–[HB07_DI3_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hb07) and the expansion allocations) are 0; they belong to an optional
  expansion board ([PG05_EnableExpansion](MODBUS_REGISTERS_UNUSED.md#pg05), factory off) [HB 5.3].
* Accepted values: 0–60 for AI1 to AI3, 0–52 for AI4 to AI7, 0–46 for the digital inputs; the digital
  functions are 1–44, the probe and potentiometer functions 45–62 [HB 5.3, input functions]. An analog
  output can be 0 disabled, 1/2 supply fan 0–10 V / PWM, 3/4 return fan, 5/6 compressor, 7 external air
  damper 0–10 V [[V#202]; HB 5.3]. Relay DO1 can be the recirculation damper as NO ([HD01_DO1_Allocation](MODBUS_REGISTERS.md#hd01) = 10) or NC (9)
  [HB 5.3].
* The output that closes the `VMC` contact is DO3 (relay K3), set as a second recirculation-damper output
  ([HD03_DO3_Allocation](MODBUS_REGISTERS.md#hd03) = 10) [HB 5.3; FW; [V#202]].

**What survives a power cycle**

* [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0 and [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) = 1 survived: the first Modbus ON took effect immediately afterwards, which
  [PH01](MODBUS_REGISTERS.md#ph01) back at 1 or [PH02](MODBUS_REGISTERS.md#ph02) back at 0 would have prevented [T7; INFERRED]. [PH01](MODBUS_REGISTERS.md#ph01) and [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) read 0 in
  every dump and read-back over ten days, so the unit does not reset them on its own [T40]. The other
  parameters were not observed directly [INFERRED].
* Neither a DEU nor an INT request was on at the power cycle of T30.

**How late commands show** [T8, T11, T31, T39, T44, T45]

* OFF over Modbus: the register read ON for several polls, then it and [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) changed together
  [T8]; [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) within 26 s [T39].
* [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) on: in [DehumRequest](MODBUS_REGISTERS.md#reg-1121) after more than 12 s and within 30 s, three times out of
  three; off: more than 6 s and within 12 s once, within 29 s once [T11, T39].
* [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04): the new season at the next read cycle [T31], within a few seconds both ways [T45].
* [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11): the new value at the first read after the write, once [T44].

**Start** [T11, T18, T32, T35]

* Fan 32 to 120 s after the damper with [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) = 90 s [T11]. Status OFF and output 0 at every poll between,
  up to 61 s after the damper was seen open; a shorter Wait ON between polls is not excluded [T35].
* Compressor 6.5 to 8 minutes after the request and 5 to 7 after the fan in the first run [T11], 6.4 to 7.4
  and 5 to 6 in the second [T18]. Over three runs 422 to 445 s after the damper was seen open fits all of
  them, also when the previous compressor stop was only 18 minutes back and the previous start 58 minutes
  [T32]. So [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) (180 s) alone is not what held it.

**Stop, at one reading per minute** [T19, T36, T38]

* Compressor in Wait OFF within 29 s of the request ending; compressor off, V3V + PM closed and damper
  closed in the next poll (within 61 s); the fan then in Wait OFF at 40 % ([PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26)) with the damper already
  closed, and off one poll later [T19].
* A second stop ran the same way, with the fan's run-on between two polls (50 % with the damper closed,
  off at the next poll) and the compressor output at 1 % when the status read OFF [T36].
* With [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) = 30 s, readings a minute apart cannot tell whether the damper closed with the request, as
  described for firmware 9.2, or with the valve.

**Fan speed** [T16, T18, T22–T28]

* [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) and the display request [SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114) read the resulting speed: 0 before the start, the minimum [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) (50 %)
  from the poll in which the fan started, 0 when the request ended, with no write from the BMS
  [T16, T22]. The room temperature request [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112) stayed 0 throughout [T16, T18]. No display, [SupplyFan_RemoteRequest](MODBUS_REGISTERS.md#reg-1116) = 0,
  [AI_RemoteSupply](MODBUS_REGISTERS.md#reg-507) = `0x7FFA` like an unwired input, [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03) = 0 [T2, T3]. So no source asked for more than the minimum;
  the owner settled this reading on 2026-12-25.
* [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) during a run: 50 → 45 stayed at 50 % [T24]; 45 → 55 read 55 % in the same poll (≤ 60 s) [T25];
  55 → 50 stayed at 55 % [T26]. Whether it jumps or ramps in [PF11_IncDecStepFans](MODBUS_REGISTERS.md#pf11) steps was not visible. By the same
  logic a lowered maximum ([PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10), [PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09)) should pull the fan down, and restoring it should keep the new
  speed until the request ends [INFERRED].
* [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) written inside the range is acknowledged and reads back as the unit's own value [T23], even at reads
  0.5 s apart [T28]; below the minimum it is refused with exception 04 [T27]. So the unit checks a
  write against the active range and then keeps its own request [INFERRED]. Whether a unit with a display takes
  a write is not known.
* No input has the speed-sensor function 45 or 46, and [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117) read 0 with the fan running: the 0 is the unit's
  value, not a wrong read [T16, T18, T21].

**Compressor** [T12, T18, T33, T34]

* First start: output 15.7, 32.8, 44.0 % (about [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) against [PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27)), evaporator from 18 °C to −3.1 °C in two
  polls; then the output stepped down about 6 % per minute (the handbook's [PE08_PercIncDec_CmpMod](MODBUS_REGISTERS.md#pe08) / [PE09_TimeIncDec_CmpMod](MODBUS_REGISTERS.md#pe09) defaults are 1 %
  every 10 s), and the evaporator settled on [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11) a few minutes later at about 25 %. AL11 stayed clear.
  The MVHR supplied about 100 m³/h on its lowest preset [T12].
* Second start with the MVHR at 140 to 163 m³/h: down to −9.6 °C, settled at 27 % within 6 minutes [T18]. More
  air gave a deeper dip, so too little air is not the cause.
* Wait ON lasted about 5 minutes ([PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01)) after each stop. Starts came less than [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03) after a stop, so [PE03](MODBUS_REGISTERS.md#pe03) is not
  counted from the stop; the shortest start-to-start was 361 to 480 s [T33].
* Stops during a long request: 92, 94 and 93 minutes after each start, at 24 to 31 % output, without an alarm,
  with [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) = 90 [T34]. Since 2026-12-28 [PE32](MODBUS_REGISTERS.md#pe32) is 255 minutes [T43]; a long run with that value would
  confirm it.

**Water** [T13, T17, T18, T20, T37, T38]

* Anti-stagnation with [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07) = 60 s and [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08) = 60 minutes: open about a minute, closed an hour counted from
  closing; the pulse at switch-on is a little longer [T13]. None in 8.5 hours of `off_by_bms` [T14] and
  none in seven days of it [T37].
* With no flow the probe also follows the air through the unit: 16.6 → 18.1 °C together with the evaporator probe
  when warmer MVHR air arrived. It did not rise when the compressor started, so it sits before the condenser
  [T18; INFERRED].
* Flow lost: 17.3 → 45.9 °C within 3 minutes; the compressor stopped and restarted on its timers, AL12 was up for
  one poll, and AL03 ended the request [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16) after the water stayed above [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07). AL03 cleared within 29 s of the
  Modbus request ending [T38].

**No alarm** was set as delivered, OFF by display with no display or probes [T4], in the first run with the
evaporator at −3.1 °C [T12, T15], and in the second at −9.6 °C [T18].

## 4. Not seen yet

On no unit: the stop sequence at better than one reading per minute, an INT cycle, the cold-water path without
compressor, winter operation, a lowered fan maximum ([PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10)) during a run, any display or probe configuration, the
HRDS+ 50 and non-`R` units. The test plans are in [`plans/todo.md`](../../plans/todo.md) and the
[open issues](https://github.com/mikopp/homeassistant-innova-hrds/issues). When a test is done, add a `T` row in
[§2](#2-test-log) and update `UNIT_BEHAVIOUR.md` (ADR-0043).

## 5. Forum posts

On energiesparhaus.at:

| # | Who | What |
|---|-----|------|
| [V#1] | vendor side, 2025-08-24 | HRDS+ 30 and 50 use the same compressor, limited differently by parameters |
| [V#7] | vendor side, 2025-08-24 | The compressor holds the evaporator at [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11) ±1 K; 10–12 °C for cooling with little or no dehumidification; not much below 6.0 °C, or the coils can ice up |
| [V#44] | vendor side, 2025-12-04 | "Immer wenn der Kompressor läuft, ist auch der Umluftbetrieb aktiv"; the inverter's heat sink sits in the recirculation section and is cooled by that air, without recirculation it sits permanently in the airflow; the MVHR air cools the other electronics slightly |
| [V#68] | vendor side, 2026-05-03 | Firmware current from March 2026; user-menu screenshot with the outputs and their relays |
| [V#74] | vendor side, 2026-05-07 | Measured power draw of an HRDS+ 30 |
| [V#76] | vendor side, 2026-05-08 | Dehumidification strictly coupled to recirculation; start order water valve, damper and VMC output, fan after a delay, then compressor |
| [V#78] | vendor side, 2026-05-08 | Fan 0 "bringt ja nichts, weil die Klappe dann trotzdem aufgeht"; unsure whether the outputs (fan and damper, [HD01_DO1_Allocation](MODBUS_REGISTERS.md#hd01)) can be changed while running or need an off/on cycle |
| [V#91] | vendor side, 2026-05-25 | "Über 69,5% bzw. 80Hz bitte auf keinen Fall gehen."; table of compressor speeds and limits ([`UNIT_BEHAVIOUR.md` §6.3](UNIT_BEHAVIOUR.md#63-compressor)); HRDS+ 30 limited to 55 % because of its smaller coils |
| [V#106] | vendor side, 2026-05-31 | Evaporator setpoint not above 12 °C; compressor data sheet: −15 to +12 °C |
| [V#116] | vendor side, 2026-06-20 | Measured supply-air temperatures in three cases; [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) / [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) can be lowered to limit the output, "aber erstmal nicht unter 45,2%", the speed of every compressor start (oil lubrication) |
| [V#118] | vendor side, 2026-06-21 | 1.5–2.0 l/min for dehumidifying, about 4.0–5.0 l/min for additional cooling |
| F#119 | field report, 2026-06-21 | HRDS+ 50 on brine: supply air temperature measured without the compressor ([`UNIT_BEHAVIOUR.md` §3.5](UNIT_BEHAVIOUR.md#35-summer-with-cold-water-no-compressor)) |
| [V#126] | vendor side, 2026-06-29 | Allowed water temperature 7–25 °C; differs from the handbook of December 2026, 10–25 °C [HB 10]. The owner chose the handbook's range on 2026-12-25, as the safer one |
| [V#130] | vendor side, 2026-08-01 | No dehumidifying while the heat pump heats or makes hot water: high-pressure alarm |
| [V#132] | vendor side, 2026-08-04 | Fan speed cannot be set over Modbus; the minimums can be raised |
| [V#136] | vendor side, 2026-08-13 | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0 does not stop the display raising requests; [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0 does |
| [V#149] | vendor side, 2026-08-27 | A plain manifold branch likely starves the unit of water |
| F#156 | field report, 2026-08-31 | HRDS+ 50 on brine: air too cold at the lower ventilation stage unless the flow is reduced |
| [V#160] | vendor side, 2026-09-15 | Water flow and pressure drop per kind of installation |
| [V#162] | vendor side, 2026-09-21 | Unit's pump and heat pump's pump together on brine is usually no problem for the heat pump, if its own pump runs at a fixed speed |
| [V#172] | vendor side, 2026-09-30 | For brine, the parallel branch with its own pump is the "safest" |
| [V#186] | vendor side, 2026-10-18 | The internal valve shuts nothing off; water can always flow through the unit |
| [V#191] | vendor side, 2026-12-07 | Non-return valve in variant 2: gravity brake at least, better spring-loaded |
| [V#193] | vendor side, 2026-12-08 | Throttling is needed mainly with very cool water or brine; a higher flow can make the outlet air too cool |
| [V#198] | vendor side, 2026-12-25 | [PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27) and [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28): "Bitte keine Änderungen zulassen."; [PE06_CmpMod_MinPerc](MODBUS_REGISTERS.md#pe06) / [PE21_MinPerc_CmpIntegration](MODBUS_REGISTERS.md#pe21): "min.20% max. 40%"; [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) / [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22): "min. 46% max. 69,5%"; upper limit of the compressor 80 Hz |
| [V#200] | vendor side, 2026-12-25 | Asked whether [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29) is a fixed value like [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28): "ja, bzw. hat der Level2 eigentlich keine Verwendung bei den HRDS Geräten." Differs from HB 6.3; the owner follows the vendor (2026-12-25) |
| [V#202] | vendor side, 2026-12-29 | Answers to a list of questions: maximum of [SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc) is 70 °C, the Modbus manual mixes °C and °F, and the handbook's parameter table is better checked; [SEtC](MODBUS_REGISTERS.md#setc) is limited by [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07)/[PH08_MaxValue_SetpointCold](MODBUS_REGISTERS.md#ph08), [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) by [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09)/[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10); ramps [PE24_RampSpeed_RPS](MODBUS_REGISTERS.md#pe24)/[PE26_RampSpeedMinStep_RPS](MODBUS_REGISTERS.md#pe26) 0.2 and 0.8 per second, unsure about [PE25_RampSpeedAlarmOFF_RPS](MODBUS_REGISTERS.md#pe25) ("könnte sogar 12 […] sein"); K4 and [outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124) (the register not checked by him); DO1 and DO3 are the same command; AO2/AO3 take no value over Modbus; the 7 minutes come from [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01)–[PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04); [PU02_EnableWinterDehum](MODBUS_REGISTERS.md#pu02) and automatic season with excerpts of the controller manual; [PH11_Modbus_Address](MODBUS_REGISTERS.md#ph11)–[PH14_Modbus_StopBit](MODBUS_REGISTERS.md#ph14) are writable over Modbus, which **corrects** MB p.5; [AI_AirQuality](MODBUS_REGISTERS_UNUSED.md#reg-506) is ppm, only for units with an extract fan; running without recirculation is not really intended |
| [V#203] | vendor side, 2026-12-29 | The parameters greyed out in the handbook's list (HB 5.3) are not used on the HRDS+ and should not be freely accessible to every user; the controller also supports other hardware |
| [V#205] | vendor side, 2026-12-29 | Considers giving the sensible, technically allowed minimum and maximum of each parameter in the technical handbook, and only in the Modbus manual "die absoluten min/max Werte die der Controller zulässt"; so the Modbus manual's ranges are the controller's, not the HRDS+'s. A proposal, not yet done. For running without recirculation he links a user's workaround (post 79 of the thread) and says nothing about the inverter's cooling |
| [V#341] | vendor side, 2025-10-18, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | Minimum airflow of the HRDS+: frost protection of the evaporator, not overheating of the condenser |
| [V#356] | vendor side, 2026-06-28, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | Series connection and a heat pump with ΔT pump control |
| [V#358] | vendor side, 2026-06-28, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | What too little and very much water flow do |

## 6. Factory values of unit U1

What U1 held when it was delivered [T2], against the value hej.luft intends for such a unit: HRDS+ 30,
firmware 9.2, no display ([parameter file](parameter-files/fw9.2/HRDS+30_noDisplay_FW9.2.map) [FW]; other
firmware and sizes: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md)). The handbook's default is the same unless a
footnote says otherwise. A **bold** value of U1 is not what hej.luft intends. *Defined in* names the handbook's
parameter table (`HB 5.3`) and the section that says what the parameter does. Scaling is applied (the dump
holds raw registers).

* **U1 came with 32 other values than hej.luft intends,** of the 280 in both the file and the factory dump
  (without commands and passwords). 26 are in the table. The other six belong to parameters the HRDS+ does not
  use, intended value in brackets: [SDC_SetpointCold_DI](MODBUS_REGISTERS_UNUSED.md#sdc) 28 °C (26), [PS04_MinExtDamperMod](MODBUS_REGISTERS_UNUSED.md#ps04) 0 % (20), [PA11_NumberEvents_WaterFlow](MODBUS_REGISTERS_UNUSED.md#pa11) 5 (3), [PF29_MinSpeedReturnFan](MODBUS_REGISTERS_UNUSED.md#pf29) 40 % (20), [PF30_MaxSpeedReturnFan](MODBUS_REGISTERS_UNUSED.md#pf30) 70 % (75),
  [PF33_ReturnFan_ErrorProbe](MODBUS_REGISTERS_UNUSED.md#pf33) 40 % (30). Another 72 settings of the file, most of them times
  of the time programs, are not in the dump.
* **What changed since:** [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) and [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) were set to 0 for operation without a display [T7]. On 2026-12-28 hej.luft's
  values were loaded for [PF01_MinTimeOnFan](MODBUS_REGISTERS.md#pf01), [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03), [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07), [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22), [Pb02_ActiveTime_SniffingValve](MODBUS_REGISTERS.md#pb02), [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08), [PA11_NumberEvents_WaterFlow](MODBUS_REGISTERS_UNUSED.md#pa11), [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16), [PH19_MinPPM_AirQuality](MODBUS_REGISTERS.md#ph19), [PU12_Evaporation_DeadZone](MODBUS_REGISTERS.md#pu12) and [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) [T43]. [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04)
  and [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) were left out, and the remaining differences were not part of that list.
* Where behaviour could be checked, it followed the handbook with the value U1 had ([PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01), [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07)/[Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08),
  [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28), [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11), [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32)); the delay of the compressor start is not explained yet ([`UNIT_BEHAVIOUR.md` §5.1](UNIT_BEHAVIOUR.md#51-start)).

| Setting | Defined in | hej.luft / handbook | U1 as delivered | Effect of the difference |
|---------|------------|---------------------|-----------------|--------------------------|
| [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) | HB 5.3, MB p.5 | 0 (none) ¹ | **2** (old CNU T+H) | Expects a display that is not there |
| [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) / [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) | HB 5.3, MB p.5 | 0 / 0 ¹ | **1** / 0 | OFF by display; the BMS on/off write is ignored |
| [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) / [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) | MB p.5 | 1 / 1 | 1 / 1 | — |
| [PG03_EnableFreeCoolingHeating](MODBUS_REGISTERS_UNUSED.md#pg03) | HB 5.3 | 0 | **1** | None expected: free cooling needs a bypass the HRDS+ does not have |
| [PC05_ChangeMode_Type](MODBUS_REGISTERS.md#pc05) | HB 5.3, 3.2 | 0 (manual) | 0 | — |
| [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) | MB p.6, HB 4.5 | 4 | 4 (contact normally open, open = summer) | Season reads summer with the `E/I` terminal open |
| [PC09_SummerCommutationAir](MODBUS_REGISTERS.md#pc09) / [PC10_WinterCommutationAir](MODBUS_REGISTERS.md#pc10) | HB 5.3 | 20.0 / 10.0 °C | 20.0 / 10.0 °C | — |
| [PC11_PriorityChangeMode_Display](MODBUS_REGISTERS.md#pc11), [PC12_Enable_OnOFF_by_INT_DEU](MODBUS_REGISTERS.md#pc12), [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03), [PA57_Type_HighHumidityAlarm](MODBUS_REGISTERS.md#pa57), [PU02_EnableWinterDehum](MODBUS_REGISTERS.md#pu02), [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03) | HB 5.3 | 0 | 0 | — |
| [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07) / [PH08_MaxValue_SetpointCold](MODBUS_REGISTERS.md#ph08) | HB 5.3 | 14.0 / 28.0 °C | **28.0** / 28.0 °C | [SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc) pinned to 28.0 °C ([Actual_Setpoint](MODBUS_REGISTERS.md#reg-1111) read 28.0) |
| [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09) / [PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10) | HB 5.3 | 14.0 / 14.0 °C | 14.0 / 14.0 °C | [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) pinned to 14.0 °C |
| [PH29_Min_Humidity_Setpoint](MODBUS_REGISTERS.md#ph29) / [PH30_Max_Humidity_Setpoint](MODBUS_REGISTERS.md#ph30) | HB 5.3 | 0 / 100 % | **55** / **65** % | [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01) limited to 55–65 % |
| [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) | HB 5.3, 6.1.1 | 1 (yes) | 1 | — |
| [PU07_Dehumidity_Diff](MODBUS_REGISTERS.md#pu07) | HB 5.3, 6.1.1 | 5 % | **3 %** | Narrower DEU hysteresis |
| [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) / [PU09_EnableCmpSecondStep](MODBUS_REGISTERS.md#pu09) / [PU10_DehumOutBandTime](MODBUS_REGISTERS.md#pu10) | HB 5.3, 6.3 | 10.0 °C / 1 / 120 min | 10.0 °C / 1 / 120 min | — |
| [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11) | HB 5.3, 6.3 | 6.0 °C | 6.0 °C | — |
| [PU12_Evaporation_DeadZone](MODBUS_REGISTERS.md#pu12) | HB 5.3, 6.3 | 1.0 °C | **1.5 °C** | Wider evaporator dead band |
| [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13) | HB 5.3, 6.1.1 (7.2) | 22.0 °C | **10.0 °C** | DEU allowed down to 10 °C room T |
| [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) | HB 5.3, 7.4 | 30.0 °C | 30.0 °C | — |
| [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) | HB 5.3, 7.4; MB p.7 | 20.0 °C | **10.0 °C** | Winter heating with cooler water |
| [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16) | HB 5.3, 7.4 | 600 s | **900 s** | AL03/AL04 take longer to raise |
| [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) | HB 5.3, 7.4 | 2.0 °C | 2.0 °C | — |
| [PA19_Setpoint_HighHumWarning](MODBUS_REGISTERS.md#pa19) / [PA20_Diff_HighHumWarning](MODBUS_REGISTERS.md#pa20) | HB 5.3, 7.4 | 70 / 5 % | **75** / **1** % | Humidity warning AL02 later and with less hysteresis; needs a humidity probe |
| [PA30_BypassTime_LowPressure](MODBUS_REGISTERS.md#pa30) / [PA31_Delay_LowPressureAlarm](MODBUS_REGISTERS.md#pa31) | HB 5.3, 7.4 | 120 / 30 s | 120 / 30 s | — |
| [PA42_Delay_AntifreezeAlarm](MODBUS_REGISTERS.md#pa42) / [PA43_Setpoint_AntiFreezeAlarm](MODBUS_REGISTERS.md#pa43) / [PA44_Diff_AntifFreeze](MODBUS_REGISTERS.md#pa44) | HB 5.3, 7.4 | 5 s / 3.0 °C / 2.0 °C | 5 s / 3.0 °C / 2.0 °C | — |
| [PA58_MaxTime_DehumByDI](MODBUS_REGISTERS.md#pa58) | HB 5.3, 7.4 | 999 min | **0 min** | The `DEU` contact is not monitored: no AL02 if it stays closed; no contact is wired on U1 |
| [PA59_AlarmRelaySigMode](MODBUS_REGISTERS.md#pa59) | HB 5.3 | 0 (always) | **1** (only in summer) | The `ALL` alarm contact does not work in winter |
| [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) | HB 5.3, 6.2 | 20 s | **90 s** | Fan starts 90 s after the damper opens |
| [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01) / [PE02_TminOnCmp](MODBUS_REGISTERS.md#pe02) / [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03) | HB 5.3, 6.3 | 300 / 20 / 420 s | 300 / 20 / 420 s | — |
| [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) | HB 5.3, 6.3 | 120 s | **180 s** | Longer fan to compressor delay (not what held the first start, T11) |
| [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) / [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) | HB 5.3, 6.3 | 55 % (HRDS+ 30), 68 % (HRDS+ 50) | **50 %** / **50 %** | Compressor capped at 50 % instead of 55 % |
| [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) / [PE30_Time_Level1](MODBUS_REGISTERS.md#pe30) | HB 5.3, 6.3 | 52 rps / 60 s | 52 rps / 60 s | — |
| [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) | HB 5.3, 6.3 | 255 min | **90 min** | The compressor stops for its oil return after 90 minutes at low speed instead of 255 [T34] |
| [PF01_MinTimeOnFan](MODBUS_REGISTERS.md#pf01) / [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03) | HB 5.3, 6.2 | 10 / 0 s | **60** / **30** s | Longer fan minimum run and a run-on |
| [PF07_MinSpeedSupplyFan_VMC](MODBUS_REGISTERS.md#pf07) | HB 5.3 | 20 % | **30 %** | None seen: higher lower limit for the run-on speed [PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26), which is above it |
| [PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26) | HB 5.3, 6.2 | 40 % | 40 % | — |
| [PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27) / [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28), [PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09) / [PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10) | HB 5.3, 6.2 | 50 / 50 %, 85 / 85 % | 50 / 50 %, 85 / 85 % | — |
| [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) | HB 5.3, 6.4 | 30 s ² | 30 s | — |
| [Pb02_ActiveTime_SniffingValve](MODBUS_REGISTERS.md#pb02) / [Pb03_WaitTime_SniffingValve](MODBUS_REGISTERS.md#pb03) | HB 5.3, 6.4 | 60 s / 3 min | **360 s** / 3 min | Longer valve opening in each sniffing step |
| [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07) / [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08) | HB 5.3, 6.4 | 60 s / 99 min | 60 s / **60 min** | Pulse every 61 min instead of every 100 min ([Pb08](MODBUS_REGISTERS.md#pb08) is minutes in the handbook's parameter table) |
| [PH19_MinPPM_AirQuality](MODBUS_REGISTERS.md#ph19) | HB 5.3 | 16 (HRDS+ 30), 18 (HRDS+ 50) | **15** | Not the intended size code; no effect on operation (no air-quality probe) |
| [HD05_DO5_Allocation](MODBUS_REGISTERS.md#hd05) | HB 5.3 | 12 (water valve) | 12 (water valve) | — |

¹ For a unit without a display. The handbook's defaults are for one with a display: [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) 1,
[HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) 6 (CNU2 T+H).

² hej.luft's value for firmware 9.2, and 250 s for 9.3 / 9.4; the handbook has 255 s. Why:
[`UNIT_BEHAVIOUR.md` §1.3](UNIT_BEHAVIOUR.md#13-firmware-versions).

[V#1]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_1#894751
[V#7]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_1#894759
[V#44]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_3#907283
[V#68]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#926662
[V#74]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#927145
[V#76]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#927205
[V#78]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_4#927224
[V#91]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_5#928787
[V#106]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#929229
[V#116]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#930842
[V#118]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#930885
[V#126]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_7#931665
[V#130]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_7#935024
[V#132]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_7#935362
[V#136]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_7#936360
[V#149]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_8#937749
[V#160]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_8#939137
[V#162]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_9#939726
[V#172]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_9#940362
[V#186]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#941901
[V#191]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#946044
[V#193]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#946159
[V#198]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947511
[V#200]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947520
[V#202]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947813
[V#203]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947815
[V#205]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947833
[V#341]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_17#901680
[V#356]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_18#931560
[V#358]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_18#931566
