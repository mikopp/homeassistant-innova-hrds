# HRDS+ — registers the HRDS+ does not use

**Do not set anything on this page.** The controller of the HRDS+ is a general
one that also supports other machines and hardware. The registers here exist and
answer over Modbus, but belong to hardware or functions the HRDS+ does not have.
The registers the HRDS+ uses are in [`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md).
Every range here is the controller's, none is meant for the HRDS+.

The page exists because backups, parameter files and diagnostic dumps contain
these registers too, and to explain what they are.

**Where the list comes from.** hej.luft: the unused parameters are greyed out in
the technical handbook's parameter list (HB 5.3) and should not be open to every
user [V#203]. This page holds the greyed-out parameters, except those that a used
function depends on ([listed on the main page](MODBUS_REGISTERS.md#greyed-out-parameters-that-stay-on-this-page)),
the live values of the same missing hardware, and a few more with their own
reason in the table below. "Not wired" describes the unit as delivered.

## Why each one is unused

| Missing hardware or function | Registers | Note |
|---|---|---|
| Return fan | [FRC_ReturnFan_Comfort](#frc), [FRE_ReturnFan_Economy](#fre), [FRN_ReturnFan_Night](#frn), [PM02_ReturnFan_Hours](#pm02), [PM22_ReturnFan_Manual](#pm22), [PF02_TonOtherFan](#pf02), [PF29_MinSpeedReturnFan](#pf29), [PF30_MaxSpeedReturnFan](#pf30), [PF32_ReturnFan_ForcedByDI](#pf32), [PF33_ReturnFan_ErrorProbe](#pf33), [PF34_ReturnFan_PostSpeed](#pf34), [AI_RemoteReturn](#reg-509), [outAO_ReturnFan](#reg-640), [actRPMreturnFan](#reg-1118), [ReturnFan_Status](#reg-1120), [Return_AirQualityRequest](#reg-1135), [Return_ManualRequest](#reg-1136), [Return_TimeBandsRequest](#reg-1137), [Return_RemoteRequest](#reg-1138) | The HRDS+ has one fan |
| Air quality probe | [PM87_Calibration_AirQualityProbe](#pm87), [PF05_SupplyFan_ErrorProbe](#pf05), [PF15_minSetpointAQ](#pf15), [PF16_maxSetpointAQ](#pf16), [PF17_SetpointAQ](#pf17), [PF18_DeadZoneAQ](#pf18), [PF19_TimeDZ_AQ](#pf19), [PH20_MaxPPM_AirQuality](#ph20), [AI_AirQuality](#reg-506), [Supply_AirQualityRequest](#reg-1113) | Only for units with an extract fan, which the HRDS+ does not have [V#202]. The reading [AI_AirQuality](#reg-506) therefore has no entity either: it could only show unknown |
| Heat exchanger | [Pr01_SetpointDiff_Recover](#pr01), [Pr02_Diff_Recover](#pr02), [Pr03_SetPoint_RecoverDefrost](#pr03), [Pr04_DeadZone_DefrostRecover](#pr04), [Pr05_TimeByPass_Recover](#pr05), [Pr06_Setpoint_RecoverStop](#pr06), [Pr07_Diff_RecoverStop](#pr07), [Pr08_SpeedDefrost_RotaryHE](#pr08), [Pr09_TimeDefrost_RotaryHE](#pr09), [Pr10_PwmDefrost_RotaryHE](#pr10), [PF20_FanSpeed_PercDefrost](#pf20), [PF21_FanSpeed_TimeDefrost](#pf21), [PF22_DeltaReturnFan_Defrost](#pf22), [PG04_HeatExchangerType](#pg04), [Status_HeatExchanger](#reg-1129), [tempRecover](#reg-1130), [Efficiency_HeatExchanger](#reg-1131) | Not fitted |
| Compressor defrost | [PM85_Calibration_CmpDefrostProbe](#pm85), [PF04_StopSupplyFanOnDefrost](#pf04), [PE10_DefrostTimeout](#pe10), [PE11_Setpoint_EndDefrost](#pe11), [PE12_DefrostMaxTime](#pe12), [PE13_DrippingTime](#pe13), [PE14_DefrostCountingType](#pe14), [PE15_SetpointDefrostCount](#pe15), [AI_TcmpDefrost](#reg-504), [DefrostStatus](#reg-1123) | No active defrost [HB 6.3] |
| Pressure probes | [PM89_Calibration_HighPressureProbe](#pm89), [PE17_Setpoint_HPprealarm](#pe17), [PE18_Diff_HPprealarm](#pe18), [PE19_IncDecPerc_HPprealarm](#pe19), [PE20_TimeIncDec_HPprealarm](#pe20), [PA33_Setpoint_HPalarm](#pa33), [PA34_Diff_HPalarm](#pa34), [PH21_MinValHighPressure](#ph21), [PH22_MaxValHighPressure](#ph22), [PH24_MinValEvapPressure](#ph24), [PH25_MaxValEvapPressure](#ph25), [AI_HighPressure](#reg-508), [AI_EvaporationPressure](#reg-512) | The unit has pressure switches, no probes [HB 6.3] |
| Exhaust air probe | [AI_Texhaust](#reg-502), [PM83_Calibration_ExhaustProbe](#pm83) | Not fitted, and the handbook describes no way to add it [HB 6.7] |
| Compressor discharge probe | [AI_Tdischarge](#reg-503), [PM84_Calibration_DischargeProbe](#pm84), [PA37_Delay_DischargeHighTemp](#pa37), [PA38_Setpoint_DischargeHighTemp](#pa38), [PA39_Diff_DischargeHighTemp](#pa39), [PA40_NumberEvents_DischargeHighTemp](#pa40), [PA41_DischHighTemp_SignalType](#pa41) | Not fitted, and the handbook describes no way to add it: room temperature and humidity are the probes that can be added [HB 6.7] |
| External air damper | [PS02_PreStartTime_ExtDamper](#ps02), [PS03_DelayOff_ExtDamper](#ps03), [PS04_MinExtDamperMod](#ps04), [PS05_MaxExtDamperMod](#ps05), [PS08_Perc_ExtDamperHighHum](#ps08), [PS09_Time_ExtDamperHighHumidity](#ps09), [PA61_ExtDamperLimit_Diff](#pa61), [PA62_MaxTime_DEU_ExtDampLimit](#pa62), [outAO_ExternalDamper](#reg-642), [ExtDamperModulating](#reg-1127), [ExtDamper_Status](#reg-1128) | Not fitted |
| Free cooling with outdoor air | [PG03_EnableFreeCoolingHeating](#pg03), [PM81_Calibration_OutdoorProbe](#pm81), [PM91_Calibration_FreeCoolingProbe](#pm91), [PS06_SetpointFreeCoolingHeating](#ps06), [PS07_DiffFreeCoolingHeating](#ps07), [AI_Toutdoor](#reg-500), [AI_TfreeCooling](#reg-510), [Request_FreeCoolingHeating](#reg-1132) | The function opens an air bypass by the outdoor temperature. The HRDS+ has neither the bypass nor the probe: the handbook greys both out and marks the outdoor temperature "N/A" [HB 5.2.4, 5.3]. No output is allocated to a bypass, so [PG03](#pg03) should have no effect even where a unit was shipped with it on [INFERRED]. Cooling with cold water and no compressor is something else: [UNIT_BEHAVIOUR §3.5](UNIT_BEHAVIOUR.md#35-summer-with-cold-water-no-compressor) |
| Preheating | [Pb04_Setpoint_Preheating](#pb04), [Pb05_Diff_Preheating](#pb05), [Pb06_MaxTime_Preheating](#pb06), [Preheating](#reg-1133) | Off as shipped (maximum time 0); not described in the handbook |
| Air flow, water flow and filter switches | [PU04_EnableDehumNotFlow](#pu04), [PA06_StartupDelay_AirFlowAlarm](#pa06), [PA07_Delay_AirFlowAlarm](#pa07), [PA08_AirFlowAlarm_SignalType](#pa08), [PA09_StartupDelay_WaterFlowAlarm](#pa09), [PA10_Delay_WaterFlowAlarm](#pa10), [PA11_NumberEvents_WaterFlow](#pa11), [PA12_WaterFlowAlarm_SignalType](#pa12), [PA13_Delay_AirFilterAlarm](#pa13), [PA14_ResetType_AirFilterAlarm](#pa14), [PA15_AirFilterAlarm_SignalType](#pa15) | Not wired; the handbook lists no alarm of theirs |
| Fan tachometer and thermal switches | [PA23_StartupDelay_TachoFan](#pa23), [PA24_Delay_TachoFan](#pa24), [PA25_MaxRPM_TachoFan](#pa25), [PA26_FansAlarm_SignalType](#pa26), [PA27_Delay_ThermalCmpAlarm](#pa27), [PA28_ResetType_ThermalCmpAlarm](#pa28), [PA29_ThermalCmpAlarm_SignalType](#pa29) | Not wired |
| Fire or smoke contact | [PA46_Type_FireAlarm](#pa46), [PA47_FireSmokeAlarm_SignalType](#pa47) | Not wired |
| Compressor hours alarm | [PM03_Limit_CmpHours](#pm03), [PA02_Enable_CmpHoursAlarm](#pa02) | Off as shipped; the hours themselves ([PM04_Cmp_Hours](MODBUS_REGISTERS.md#pm04)) are counted |
| Room air sniffing cycles | [PC01_Enable_SniffingMode](#pc01), [PC02_WaitTime_Sniffing](#pc02), [PC03_ActiveTime_Sniffing](#pc03), [PC04_EnableBothFans_Sniffing](#pc04) | Off as shipped; not described in the handbook |
| Air-cooled condenser | [PE16_SwitchTimeCondValve](#pe16), [outDO_AirCond](#reg-1125) | The condenser is water-cooled |
| Compressor step 2 | [PE31_Time_Level2](#pe31) | Not used on the HRDS units [V#200]; not greyed out in the handbook |
| Setpoints forced by a contact | [SDC_SetpointCold_DI](#sdc), [SDH_SetpointHot_DI](#sdh) | No such contact |
| Controller LED | [PH23_Enable_EvcoLed](#ph23) | — |
| Expansion board | [PG05_EnableExpansion](#pg05), [HA10_AI1_Expansion_Allocation](#ha10), [HA11_AI2_Expansion_Allocation](#ha11), [HA12_AI3_Expansion_Allocation](#ha12), [HA13_AI4_Expansion_Allocation](#ha13), [HA14_AI5_Expansion_Allocation](#ha14), [HA15_AI6_Expansion_Allocation](#ha15), [HA16_AI7_Expansion_Allocation](#ha16), [HB05_DI1_Expansion_Allocation](#hb05), [HB06_DI2_Expansion_Allocation](#hb06), [HB07_DI3_Expansion_Allocation](#hb07), [HC05_AO1_Expansion_Allocation](#hc05), [HC06_AO2_Expansion_Allocation](#hc06), [HD07_DO1_Expansion_Allocation](#hd07), [HD08_DO2_Expansion_Allocation](#hd08), [HD09_DO3_Expansion_Allocation](#hd09), [HD10_DO4_Expansion_Allocation](#hd10), [HD11_OpenCollector_Expansion_Allocation](#hd11) | Not supported on the HRDS+ |
| Inputs of older displays | [HA08_AI1_Epj_Allocation](#ha08), [HA09_AI2_Epj_Allocation](#ha09), [HA17_AI1_Evj_Allocation](#ha17), [HA18_AI2_Evj_Allocation](#ha18) | Epj and Evj displays |
| PWM outputs | [HCF1_SupplyFan_PWM_Frequency](#hcf1), [HCF2_ReturnFan_PWM_Frequency](#hcf2), [HCF3_Compressor_PWM_Frequency](#hcf3) | The unit drives fan and compressor with 0–10 V |
| In no handbook list | [PA22_NumberEvents_HighHum](#pa22), [PE23_CmpMod_DiffIntegration](#pe23) | Also missing in hej.luft's parameter definitions `AA09`; read 0 on the reference unit |

## The registers

Columns, encodings and section numbers are those of
[`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md#2-addressing-and-data-types).

### 5.2 Setpoints

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0639` | 1593 | <a id="reg-1593"></a><a id="sdc"></a>`SDC_SetpointCold_DI` | R/W | INT16 ×0.1 °C | [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07)…[PH08_MaxValue_SetpointCold](MODBUS_REGISTERS.md#ph08) | Cooling setpoint forced by a digital input |
| `0x063A` | 1594 | <a id="reg-1594"></a><a id="sdh"></a>`SDH_SetpointHot_DI` | R/W | INT16 ×0.1 °C | [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09)…[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10) | Heating setpoint forced by a digital input |
| `0x0743` | 1859 | <a id="reg-1859"></a><a id="frc"></a>`FRC_ReturnFan_Comfort` | R/W | ×0.01 | 0–100 % | Comfort band return-fan setpoint |
| `0x0744` | 1860 | <a id="reg-1860"></a><a id="fre"></a>`FRE_ReturnFan_Economy` | R/W | ×0.01 | 0–100 % | Economy band return-fan setpoint |
| `0x0745` | 1861 | <a id="reg-1861"></a><a id="frn"></a>`FRN_ReturnFan_Night` | R/W | ×0.01 | 0–100 % | Night band return-fan setpoint |

### 5.3 Fan, compressor, dampers and valves

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0459` | 1113 | <a id="reg-1113"></a>`Supply_AirQualityRequest` | R/O | ×0.01 | 0–100 % | Supply-fan air-quality request [MB p.14] |
| `0x045E` | 1118 | <a id="reg-1118"></a>`actRPMreturnFan` | R/O | — | 0–65535 rpm | Return-fan actual RPM (no return fan on an HRDS+) |
| `0x0460` | 1120 | <a id="reg-1120"></a>`ReturnFan_Status` | R/O | — | — | `0=Disable`, `1=OFF`, `2=Wait ON`, `3=ON`, `4=Wait OFF`, `5=Alarm` |
| `0x0280` | 640 | <a id="reg-640"></a>`outAO_ReturnFan` | R/O | ×0.01 | 0–100 % | Return-fan output |
| `0x046F` | 1135 | <a id="reg-1135"></a>`Return_AirQualityRequest` | R/O | ×0.01 | 0–100 % | Return-fan air-quality request [MB p.15] |
| `0x0470` | 1136 | <a id="reg-1136"></a>`Return_ManualRequest` | R/O | ×0.01 | 0–100 % | Return-fan manual request |
| `0x0471` | 1137 | <a id="reg-1137"></a>`Return_TimeBandsRequest` | R/O | ×0.01 | 0–100 % | Return-fan time-band request |
| `0x0472` | 1138 | <a id="reg-1138"></a>`Return_RemoteRequest` | R/O | ×0.01 | 0–100 % | Return-fan potentiometer request |
| `0x0463` | 1123 | <a id="reg-1123"></a>`DefrostStatus` | R/O | — | — | Compressor defrost: `0=OFF`, `1=ON`, `2=Dripping` |
| `0x0282` | 642 | <a id="reg-642"></a>`outAO_ExternalDamper` | R/O | ×0.01 | 0–100 % | External damper output |
| `0x0467` | 1127 | <a id="reg-1127"></a>`ExtDamperModulating` | R/O | ×0.01 | 0–100 % | Modulating external damper position |
| `0x0468` | 1128 | <a id="reg-1128"></a>`ExtDamper_Status` | R/O | — | — | External damper: `0=Disable`, `1=OFF`, `2=Wait OFF`, `3=ON` |
| `0x0465` | 1125 | <a id="reg-1125"></a>`outDO_AirCond` | R/O | — | — | Air condenser valve: `0=OFF`, `1=ON`, `2=Disable` |
| `0x0469` | 1129 | <a id="reg-1129"></a>`Status_HeatExchanger` | R/O | — | — | Heat exchanger: `0=Disable`, `1=OFF`, `2=OFF defrost`, `3=OFF free-cooling/free-heating`, `4=ON` |
| `0x046A` | 1130 | <a id="reg-1130"></a>`tempRecover` | R/O | INT16 ×0.1 °C | — | Heat exchanger temperature |
| `0x046B` | 1131 | <a id="reg-1131"></a>`Efficiency_HeatExchanger` | R/O | INT16 ×0.01 | — | Heat exchanger efficiency |
| `0x046C` | 1132 | <a id="reg-1132"></a>`Request_FreeCoolingHeating` | R/O | — | — | `0/1` free-cooling / free-heating request |
| `0x046D` | 1133 | <a id="reg-1133"></a>`Preheating` | R/O | — | — | `0/1` pre-heating function active |

### 5.4 Sensors and probes

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x01F4` | 500 | <a id="reg-500"></a>`AI_Toutdoor` | R/O | INT16 ×0.1 °C | — | Outdoor air temperature |
| `0x01F6` | 502 | <a id="reg-502"></a>`AI_Texhaust` | R/O | INT16 ×0.1 °C | — | Exhaust air temperature |
| `0x01F7` | 503 | <a id="reg-503"></a>`AI_Tdischarge` | R/O | INT16 ×0.1 °C | — | Compressor discharge (hot gas) temperature [HB 5.3, input function 49] |
| `0x01F8` | 504 | <a id="reg-504"></a>`AI_TcmpDefrost` | R/O | INT16 ×0.1 °C | — | Compressor defrost temperature probe |
| `0x01FA` | 506 | <a id="reg-506"></a>`AI_AirQuality` | R/O | INT16 ppm/raw | — | Air quality probe, in ppm |
| `0x01FC` | 508 | <a id="reg-508"></a>`AI_HighPressure` | R/O | INT16 ×0.1 | — | High-pressure condenser probe |
| `0x01FD` | 509 | <a id="reg-509"></a>`AI_RemoteReturn` | R/O | INT16 ×0.01 | — | Remote return-fan potentiometer |
| `0x01FE` | 510 | <a id="reg-510"></a>`AI_TfreeCooling` | R/O | INT16 ×0.1 °C | — | Free-cooling temperature probe |
| `0x0200` | 512 | <a id="reg-512"></a>`AI_EvaporationPressure` | R/O | INT16 ×0.1 | — | Evaporation pressure probe |

## 6. Maintenance menu (level 2)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0646` | 1606 | <a id="reg-1606"></a><a id="pm02"></a>`PM02_ReturnFan_Hours (Low)` | R/W | ×1 | 0…99990 h | Return fan hours (running-hours counter) |
| `0x0647` | 1607 | <a id="reg-1607"></a>`PM02_ReturnFan_Hours (High)` | R/W | — | — | High word of [PM02_ReturnFan_Hours](#pm02) |
| `0x0648` | 1608 | <a id="pm03"></a><a id="reg-1608"></a>`PM03_Limit_CmpHours (Low)` | R/W | ×1 | 0…99990 h | Compressor hours alarm limit |
| `0x0649` | 1609 | <a id="reg-1609"></a>`PM03_Limit_CmpHours (High)` | R/W | — | — | High word of [PM03_Limit_CmpHours](#pm03) |
| `0x0651` | 1617 | <a id="reg-1617"></a><a id="pm81"></a>`PM81_Calibration_OutdoorProbe` | R/W | ×0.1 | -10…10 °C | Outdoor temperature probe offset: corrects the reading of [AI_Toutdoor](#reg-500) |
| `0x0653` | 1619 | <a id="reg-1619"></a><a id="pm83"></a>`PM83_Calibration_ExhaustProbe` | R/W | ×0.1 | -10…10 °C | Exhaust temperature probe offset: corrects the reading of [AI_Texhaust](#reg-502) |
| `0x0654` | 1620 | <a id="reg-1620"></a><a id="pm84"></a>`PM84_Calibration_DischargeProbe` | R/W | ×0.1 | -10…10 °C | Compressor discharge temperature probe offset: corrects the reading of [AI_Tdischarge](#reg-503) |
| `0x0655` | 1621 | <a id="reg-1621"></a><a id="pm85"></a>`PM85_Calibration_CmpDefrostProbe` | R/W | ×0.1 | -10…10 °C | Compressor defrost temperature probe offset: corrects the reading of [AI_TcmpDefrost](#reg-504) |
| `0x0657` | 1623 | <a id="reg-1623"></a><a id="pm87"></a>`PM87_Calibration_AirQualityProbe` | R/W | ×1 | -100…100 ppm | Air quality probe offset: corrects the reading of [AI_AirQuality](#reg-506) |
| `0x0659` | 1625 | <a id="reg-1625"></a><a id="pm89"></a>`PM89_Calibration_HighPressureProbe` | R/W | ×0.1 | -20…20 bar | Compressor pressure probe offset: corrects the reading of [AI_HighPressure](#reg-508) |
| `0x0742` | 1858 | <a id="reg-1858"></a><a id="pm22"></a>`PM22_ReturnFan_Manual` | R/W | ×0.01 | 0…100 % | Return-fan speed set at the display [HB 5.3] |
| `0x0748` | 1864 | <a id="reg-1864"></a><a id="pm91"></a>`PM91_Calibration_FreeCoolingProbe` | R/W | ×0.1 | -10…10 °C | Free-cooling temperature probe offset: corrects the reading of [AI_TfreeCooling](#reg-510) |

### 7.1 Control (PC)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x065B` | 1627 | <a id="reg-1627"></a><a id="pc01"></a>`PC01_Enable_SniffingMode` | R/W | ×1 | 0…1 | Room temperature sniffing cycles: `1` switches them on |
| `0x065C` | 1628 | <a id="reg-1628"></a><a id="pc02"></a>`PC02_WaitTime_Sniffing` | R/W | ×1 | 1…99 min | Room temperature sniffing: wait between two cycles |
| `0x065D` | 1629 | <a id="reg-1629"></a><a id="pc03"></a>`PC03_ActiveTime_Sniffing` | R/W | ×1 | 1…30 min | Room temperature sniffing: length of a cycle |
| `0x065E` | 1630 | <a id="reg-1630"></a><a id="pc04"></a>`PC04_EnableBothFans_Sniffing` | R/W | ×1 | 0…1 | Room temperature sniffing: `0` runs only the return fan, `1` both fans [HB 5.3] |

### 7.2 Fans (PF)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0667` | 1639 | <a id="reg-1639"></a><a id="pf02"></a>`PF02_TonOtherFan` | R/W | ×1 | 0…999 s | Minimum time between the starts of the two fans |
| `0x0669` | 1641 | <a id="reg-1641"></a><a id="pf04"></a>`PF04_StopSupplyFanOnDefrost` | R/W | ×1 | 0…1 | `1` stops the supply fan while the compressor defrosts |
| `0x066A` | 1642 | <a id="reg-1642"></a><a id="pf05"></a>`PF05_SupplyFan_ErrorProbe` | R/W | ×0.01 | 0…100 % | Supply fan speed while the air quality probe is faulty |
| `0x0674` | 1652 | <a id="reg-1652"></a><a id="pf15"></a>`PF15_minSetpointAQ` | R/W | ×1 | 1…9999 ppm | Air quality setpoint min |
| `0x0675` | 1653 | <a id="reg-1653"></a><a id="pf16"></a>`PF16_maxSetpointAQ` | R/W | ×1 | 1…9999 ppm | Air quality setpoint max |
| `0x0676` | 1654 | <a id="reg-1654"></a><a id="pf17"></a>`PF17_SetpointAQ` | R/W | ×1 | 1…9999 ppm | Air quality setpoint |
| `0x0677` | 1655 | <a id="reg-1655"></a><a id="pf18"></a>`PF18_DeadZoneAQ` | R/W | ×1 | 0…1000 ppm | Air quality dead band |
| `0x0678` | 1656 | <a id="reg-1656"></a><a id="pf19"></a>`PF19_TimeDZ_AQ` | R/W | ×1 | 1…100 s | Air quality control: time between two fan speed steps |
| `0x0679` | 1657 | <a id="reg-1657"></a><a id="pf20"></a>`PF20_FanSpeed_PercDefrost` | R/W | ×0.01 | 0…100 % | Heat exchanger defrost: size of a fan speed step |
| `0x067A` | 1658 | <a id="reg-1658"></a><a id="pf21"></a>`PF21_FanSpeed_TimeDefrost` | R/W | ×1 | 1…100 s | Heat exchanger defrost: time between two fan speed steps |
| `0x067B` | 1659 | <a id="reg-1659"></a><a id="pf22"></a>`PF22_DeltaReturnFan_Defrost` | R/W | ×0.01 | 0…100 % | Heat exchanger defrost: difference of the return-fan speed |
| `0x073E` | 1854 | <a id="reg-1854"></a><a id="pf29"></a>`PF29_MinSpeedReturnFan` | R/W | ×0.01 | 0…100 % | Return fan min speed |
| `0x073F` | 1855 | <a id="reg-1855"></a><a id="pf30"></a>`PF30_MaxSpeedReturnFan` | R/W | ×0.01 | 0…100 % | Return fan max speed |
| `0x0741` | 1857 | <a id="reg-1857"></a><a id="pf32"></a>`PF32_ReturnFan_ForcedByDI` | R/W | ×0.01 | 0…100 % | Return fan speed while a digital input forces the fan |
| `0x0746` | 1862 | <a id="reg-1862"></a><a id="pf33"></a>`PF33_ReturnFan_ErrorProbe` | R/W | ×0.01 | 0…100 % | Return fan speed while the air quality probe is faulty |
| `0x0747` | 1863 | <a id="reg-1863"></a><a id="pf34"></a>`PF34_ReturnFan_PostSpeed` | R/W | ×0.01 | 0…100 % | Return fan speed while it runs on after a request |

### 7.3 Compressor (PE)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0688` | 1672 | <a id="reg-1672"></a><a id="pe10"></a>`PE10_DefrostTimeout` | R/W | ×1 | 1…99 h | Compressor defrost: "interval" in the handbook [HB 5.3], "timeout" in the Modbus manual |
| `0x0689` | 1673 | <a id="reg-1673"></a><a id="pe11"></a>`PE11_Setpoint_EndDefrost` | R/W | ×0.1 | 0…20 °C | Compressor defrost: temperature at which it ends |
| `0x068A` | 1674 | <a id="reg-1674"></a><a id="pe12"></a>`PE12_DefrostMaxTime` | R/W | ×1 | 1…99 min | Maximum length of a compressor defrost |
| `0x068B` | 1675 | <a id="reg-1675"></a><a id="pe13"></a>`PE13_DrippingTime` | R/W | ×1 | 0…15 min | Time for the water to drip off after a defrost |
| `0x068C` | 1676 | <a id="reg-1676"></a><a id="pe14"></a>`PE14_DefrostCountingType` | R/W | ×1 | 0…2 | Compressor defrost, what the time count is based on: `0` time with the unit on, `1` time with the compressor on, `2` time with the defrost temperature below [PE15_SetpointDefrostCount](#pe15) [HB 5.3] |
| `0x068D` | 1677 | <a id="reg-1677"></a><a id="pe15"></a>`PE15_SetpointDefrostCount` | R/W | ×0.1 | 0…20 °C | Defrost temperature below which the time count runs, if [PE14_DefrostCountingType](#pe14) = 2 [HB 5.3] |
| `0x068E` | 1678 | <a id="reg-1678"></a><a id="pe16"></a>`PE16_SwitchTimeCondValve` | R/W | ×0.1 | 0…99.9 s | Time to switch between the water and air condenser valves; not used on the HRDS+ (the handbook's "msec" is wrong, [V#198]) |
| `0x068F` | 1679 | <a id="reg-1679"></a><a id="pe17"></a>`PE17_Setpoint_HPprealarm` | R/W | ×0.1 | 16…45 bar | High-pressure pre-alarm: pressure at which it comes, before the alarm [PA33_Setpoint_HPalarm](#pa33) |
| `0x0690` | 1680 | <a id="reg-1680"></a><a id="pe18"></a>`PE18_Diff_HPprealarm` | R/W | ×0.1 | 0.1…10 bar | High-pressure pre-alarm: differential (hysteresis) |
| `0x0691` | 1681 | <a id="reg-1681"></a><a id="pe19"></a>`PE19_IncDecPerc_HPprealarm` | R/W | ×0.01 | 0…100 % | High-pressure pre-alarm: how much the compressor output changes at a time |
| `0x0692` | 1682 | <a id="reg-1682"></a><a id="pe20"></a>`PE20_TimeIncDec_HPprealarm` | R/W | ×1 | 1…999 s | High-pressure pre-alarm: time between two changes of the compressor output |
| `0x0750` | 1872 | <a id="reg-1872"></a><a id="pe23"></a>`PE23_CmpMod_DiffIntegration` | R/W | ×0.1 | 0.1…36.0 | Modulating compressor integration differential. The 36 is probably °F (20 K) [INFERRED] |
| `0x075E` | 1886 | <a id="pe31"></a><a id="reg-1886"></a>`PE31_Time_Level2` | R/W | ×1 | 0…255 s | Minimum time at step 2; not used on the HRDS+ (see [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29)) |

### 7.4 Water valves (Pb)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0696` | 1686 | <a id="reg-1686"></a><a id="pb04"></a>`Pb04_Setpoint_Preheating` | R/W | ×0.1 | 0…30 °C | Preheating setpoint |
| `0x0697` | 1687 | <a id="reg-1687"></a><a id="pb05"></a>`Pb05_Diff_Preheating` | R/W | ×0.1 | 0.1…20 °C | Preheating differential (hysteresis) |
| `0x0698` | 1688 | <a id="reg-1688"></a><a id="pb06"></a>`Pb06_MaxTime_Preheating` | R/W | ×1 | 0…60 min | Longest time preheating may take |

### 7.5 Dehumidification (PU)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x069B` | 1691 | <a id="reg-1691"></a><a id="pu04"></a>`PU04_EnableDehumNotFlow` | R/W | ×1 | 0…1 | `1` keeps dehumidifying although the water flow switch reports an alarm |

### 7.6 Dampers (PS)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06A3` | 1699 | <a id="reg-1699"></a><a id="ps02"></a>`PS02_PreStartTime_ExtDamper` | R/W | ×1 | 0…9999 s | Outdoor damper pre-start time before the fan starts |
| `0x06A4` | 1700 | <a id="reg-1700"></a><a id="ps03"></a>`PS03_DelayOff_ExtDamper` | R/W | ×1 | 0…9999 s | Time the external damper stays open after the fans stop [HB 5.3] |
| `0x06A5` | 1701 | <a id="reg-1701"></a><a id="ps04"></a>`PS04_MinExtDamperMod` | R/W | ×0.01 | 0…100 % | External damper min opening at a high-humidity warning [HB 5.3] |
| `0x06A6` | 1702 | <a id="reg-1702"></a><a id="ps05"></a>`PS05_MaxExtDamperMod` | R/W | ×0.01 | 0…100 % | External damper max opening |
| `0x06A7` | 1703 | <a id="reg-1703"></a><a id="ps06"></a>`PS06_SetpointFreeCoolingHeating` | R/W | ×0.1 | 0…20 °C | Free cooling/heating with outdoor air: setpoint at which it starts |
| `0x06A8` | 1704 | <a id="reg-1704"></a><a id="ps07"></a>`PS07_DiffFreeCoolingHeating` | R/W | ×0.1 | 0…20 °C | Free cooling/heating with outdoor air: differential (hysteresis) |
| `0x06A9` | 1705 | <a id="reg-1705"></a><a id="ps08"></a>`PS08_Perc_ExtDamperHighHum` | R/W | ×0.01 | 1…100 % | High-humidity warning: how much the external damper moves at a time |
| `0x06AA` | 1706 | <a id="reg-1706"></a><a id="ps09"></a>`PS09_Time_ExtDamperHighHumidity` | R/W | ×1 | 1…100 s | High-humidity warning: time between two movements of the external damper |

### 7.7 Heat recovery (Pr)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06AB` | 1707 | <a id="reg-1707"></a><a id="pr01"></a>`Pr01_SetpointDiff_Recover` | R/W | ×0.1 | 0…20 °C | Rotary heat exchanger: setpoint of the differential its control uses |
| `0x06AC` | 1708 | <a id="reg-1708"></a><a id="pr02"></a>`Pr02_Diff_Recover` | R/W | ×0.1 | 0…20 °C | Rotary heat exchanger: hysteresis of its control |
| `0x06AD` | 1709 | <a id="reg-1709"></a><a id="pr03"></a>`Pr03_SetPoint_RecoverDefrost` | R/W | ×0.1 | -15…70 °C | Heat exchanger defrost: temperature at which it starts |
| `0x06AE` | 1710 | <a id="reg-1710"></a><a id="pr04"></a>`Pr04_DeadZone_DefrostRecover` | R/W | ×0.1 | 0…20 °C | Heat exchanger defrost: dead band |
| `0x06AF` | 1711 | <a id="reg-1711"></a><a id="pr05"></a>`Pr05_TimeByPass_Recover` | R/W | ×1 | 1…99 min | Heat exchanger defrost: cycle time of the bypass (cross-flow exchanger) |
| `0x06B0` | 1712 | <a id="reg-1712"></a><a id="pr06"></a>`Pr06_Setpoint_RecoverStop` | R/W | ×0.1 | -15…70 °C | Heat exchanger defrost: temperature at which the exchanger stops |
| `0x06B1` | 1713 | <a id="reg-1713"></a><a id="pr07"></a>`Pr07_Diff_RecoverStop` | R/W | ×0.1 | 0…20 °C | Heat exchanger defrost: hysteresis of that stop |
| `0x06B2` | 1714 | <a id="reg-1714"></a><a id="pr08"></a>`Pr08_SpeedDefrost_RotaryHE` | R/W | ×0.01 | 0…100 % | Rotary heat exchanger defrost: how much the wheel speed changes at a time |
| `0x06B3` | 1715 | <a id="reg-1715"></a><a id="pr09"></a>`Pr09_TimeDefrost_RotaryHE` | R/W | ×1 | 1…100 s | Rotary heat exchanger defrost: time between two changes of the wheel speed |
| `0x06B4` | 1716 | <a id="reg-1716"></a><a id="pr10"></a>`Pr10_PwmDefrost_RotaryHE` | R/W | ×1 | 1…2000 Hz | Rotary heat exchanger defrost: PWM frequency of the wheel [HB 5.3]; the Modbus manual says period |

### 7.8 Protection and alarm settings (PA)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06B6` | 1718 | <a id="reg-1718"></a><a id="pa02"></a>`PA02_Enable_CmpHoursAlarm` | R/W | ×1 | 0…1 | `1` raises an alarm when the compressor hours reach [PM03_Limit_CmpHours](#pm03) |
| `0x06BA` | 1722 | <a id="reg-1722"></a><a id="pa06"></a>`PA06_StartupDelay_AirFlowAlarm` | R/W | ×1 | 0…999 s | Air-flow alarm delay after reset |
| `0x06BB` | 1723 | <a id="reg-1723"></a><a id="pa07"></a>`PA07_Delay_AirFlowAlarm` | R/W | ×1 | 0…999 s | Air-flow alarm delay |
| `0x06BC` | 1724 | <a id="reg-1724"></a><a id="pa08"></a>`PA08_AirFlowAlarm_SignalType` | R/W | ×1 | 0…2 | Air-flow switch alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06BD` | 1725 | <a id="reg-1725"></a><a id="pa09"></a>`PA09_StartupDelay_WaterFlowAlarm` | R/W | ×1 | 0…999 s | Water-flow alarm delay after reset |
| `0x06BE` | 1726 | <a id="reg-1726"></a><a id="pa10"></a>`PA10_Delay_WaterFlowAlarm` | R/W | ×1 | 0…999 s | Water-flow alarm delay |
| `0x06BF` | 1727 | <a id="reg-1727"></a><a id="pa11"></a>`PA11_NumberEvents_WaterFlow` | R/W | ×1 | 0…5 | Water-flow alarms per hour before manual reset |
| `0x06C0` | 1728 | <a id="reg-1728"></a><a id="pa12"></a>`PA12_WaterFlowAlarm_SignalType` | R/W | ×1 | 0…2 | Water-flow switch alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06C1` | 1729 | <a id="reg-1729"></a><a id="pa13"></a>`PA13_Delay_AirFilterAlarm` | R/W | ×1 | 0…999 s | Filter alarm delay |
| `0x06C2` | 1730 | <a id="reg-1730"></a><a id="pa14"></a>`PA14_ResetType_AirFilterAlarm` | R/W | ×1 | 0…1 | Filter pressure switch alarm: ends by itself (`0`) or is reset by hand (`1`) |
| `0x06C3` | 1731 | <a id="reg-1731"></a><a id="pa15"></a>`PA15_AirFilterAlarm_SignalType` | R/W | ×1 | 0…2 | Filter pressure switch alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06CA` | 1738 | <a id="reg-1738"></a><a id="pa22"></a>`PA22_NumberEvents_HighHum` | R/W | ×1 | 0…5 | High-humidity warnings per hour before manual reset [MB p.22] |
| `0x06CB` | 1739 | <a id="pa23"></a><a id="reg-1739"></a>`PA23_StartupDelay_TachoFan` | R/W | ×1 | 0…999 s | Fan speed sensor alarm delay after reset |
| `0x06CC` | 1740 | <a id="reg-1740"></a><a id="pa24"></a>`PA24_Delay_TachoFan` | R/W | ×1 | 0…999 s | Fan speed sensor alarm delay |
| `0x06CD` | 1741 | <a id="pa25"></a><a id="reg-1741"></a>`PA25_MaxRPM_TachoFan` | R/W | ×1 | 0…9999 rpm | Highest fan speed for the speed sensor alarm |
| `0x06CE` | 1742 | <a id="reg-1742"></a><a id="pa26"></a>`PA26_FansAlarm_SignalType` | R/W | ×1 | 0…2 | Fan alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06CF` | 1743 | <a id="reg-1743"></a><a id="pa27"></a>`PA27_Delay_ThermalCmpAlarm` | R/W | ×1 | 0…999 s | Compressor thermal switch alarm delay |
| `0x06D0` | 1744 | <a id="reg-1744"></a><a id="pa28"></a>`PA28_ResetType_ThermalCmpAlarm` | R/W | ×1 | 0…1 | Compressor thermal switch alarm: ends by itself (`0`) or is reset by hand (`1`) |
| `0x06D1` | 1745 | <a id="reg-1745"></a><a id="pa29"></a>`PA29_ThermalCmpAlarm_SignalType` | R/W | ×1 | 0…2 | Compressor thermal switch alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06D5` | 1749 | <a id="reg-1749"></a><a id="pa33"></a>`PA33_Setpoint_HPalarm` | R/W | ×0.1 | 16…45 bar | High-pressure alarm setpoint |
| `0x06D6` | 1750 | <a id="reg-1750"></a><a id="pa34"></a>`PA34_Diff_HPalarm` | R/W | ×0.1 | 0.1…10 bar | High-pressure alarm differential |
| `0x06D9` | 1753 | <a id="reg-1753"></a><a id="pa37"></a>`PA37_Delay_DischargeHighTemp` | R/W | ×1 | 0…999 s | Discharge temperature alarm delay |
| `0x06DA` | 1754 | <a id="reg-1754"></a><a id="pa38"></a>`PA38_Setpoint_DischargeHighTemp` | R/W | ×0.1 | 70…140 °C | Discharge temperature alarm setpoint |
| `0x06DB` | 1755 | <a id="reg-1755"></a><a id="pa39"></a>`PA39_Diff_DischargeHighTemp` | R/W | ×0.1 | 10…30 °C | Discharge temperature alarm differential |
| `0x06DC` | 1756 | <a id="reg-1756"></a><a id="pa40"></a>`PA40_NumberEvents_DischargeHighTemp` | R/W | ×1 | 0…5 | Discharge temperature alarms per hour before manual reset |
| `0x06DD` | 1757 | <a id="reg-1757"></a><a id="pa41"></a>`PA41_DischHighTemp_SignalType` | R/W | ×1 | 0…2 | Compressor discharge temperature alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06E2` | 1762 | <a id="reg-1762"></a><a id="pa46"></a>`PA46_Type_FireAlarm` | R/W | ×1 | 0…1 | What a fire or smoke alarm does: `0` switches off because of fire, `1` extracts smoke [HB 5.3] |
| `0x06E3` | 1763 | <a id="reg-1763"></a><a id="pa47"></a>`PA47_FireSmokeAlarm_SignalType` | R/W | ×1 | 0…2 | Fire or smoke alarm: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x0776` | 1910 | <a id="reg-1910"></a><a id="pa61"></a>`PA61_ExtDamperLimit_Diff` | R/W | ×1 | 0…20 | External damper: humidity difference for reducing the outdoor air [HB 5.3] |
| `0x0777` | 1911 | <a id="reg-1911"></a><a id="pa62"></a>`PA62_MaxTime_DEU_ExtDampLimit` | R/W | ×1 | 0…999 | External damper: a dehumidify request from a contact or Modbus reduces the outdoor air after this many minutes [HB 5.3] |

### 7.9 Other: Modbus link, enables, limits and display (PH)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0700` | 1792 | <a id="reg-1792"></a><a id="ph20"></a>`PH20_MaxPPM_AirQuality` | R/W | ×1 | 0…9999 | Air quality probe max |
| `0x0701` | 1793 | <a id="reg-1793"></a><a id="ph21"></a>`PH21_MinValHighPressure` | R/W | ×0.1 | 5…60 bar | Pressure probe min |
| `0x0702` | 1794 | <a id="reg-1794"></a><a id="ph22"></a>`PH22_MaxValHighPressure` | R/W | ×0.1 | 5…60 bar | Pressure probe max |
| `0x0703` | 1795 | <a id="reg-1795"></a><a id="ph23"></a>`PH23_Enable_EvcoLed` | R/W | ×1 | 0…1 | `1` switches the LED of the EVCO controller on |
| `0x074A` | 1866 | <a id="reg-1866"></a><a id="ph24"></a>`PH24_MinValEvapPressure` | R/W | ×0.1 | 1…60 bar | Evaporation pressure probe min |
| `0x074B` | 1867 | <a id="reg-1867"></a><a id="ph25"></a>`PH25_MaxValEvapPressure` | R/W | ×0.1 | 1…60 bar | Evaporation pressure probe max |

### 8.1 Configuration (PG)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0707` | 1799 | <a id="reg-1799"></a><a id="pg03"></a>`PG03_EnableFreeCoolingHeating` | R/W | — | `0=No`, `1=Yes` | Enables free cooling/heating with outdoor air |
| `0x0708` | 1800 | <a id="reg-1800"></a><a id="pg04"></a>`PG04_HeatExchangerType` | R/W | ×1 | 0…2 | Heat exchanger type: `0` none, `1` cross-flow, `2` rotary |
| `0x0709` | 1801 | <a id="reg-1801"></a><a id="pg05"></a>`PG05_EnableExpansion` | R/W | ×1 | 0…1 | `1` uses an expansion board |

### 8.2 Analog inputs (HA)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0713` | 1811 | <a id="ha08"></a><a id="reg-1811"></a>HA08 (here `HA08_AI1_Epj_Allocation`) | R/W | ×1 | 0…52 | AI1 Epj allocation |
| `0x0714` | 1812 | <a id="reg-1812"></a><a id="ha09"></a>HA09 (here `HA09_AI2_Epj_Allocation`) | R/W | ×1 | 0…52 | AI2 Epj allocation |
| `0x0715` | 1813 | <a id="reg-1813"></a><a id="ha10"></a>HA10 (here `HA10_AI1_Expansion_Allocation`) | R/W | ×1 | 0…60 | AI1 expansion allocation |
| `0x0716` | 1814 | <a id="reg-1814"></a><a id="ha11"></a>HA11 (here `HA11_AI2_Expansion_Allocation`) | R/W | ×1 | 0…60 | AI2 expansion allocation |
| `0x0717` | 1815 | <a id="reg-1815"></a><a id="ha12"></a>HA12 (here `HA12_AI3_Expansion_Allocation`) | R/W | ×1 | 0…52 | AI3 expansion allocation |
| `0x0718` | 1816 | <a id="reg-1816"></a><a id="ha13"></a>HA13 (here `HA13_AI4_Expansion_Allocation`) | R/W | ×1 | 0…52 | AI4 expansion allocation |
| `0x0719` | 1817 | <a id="reg-1817"></a><a id="ha14"></a>HA14 (here `HA14_AI5_Expansion_Allocation`) | R/W | ×1 | 0…52 | AI5 expansion allocation |
| `0x071A` | 1818 | <a id="reg-1818"></a><a id="ha15"></a>HA15 (here `HA15_AI6_Expansion_Allocation`) | R/W | ×1 | 0…52 | AI6 expansion allocation |
| `0x071B` | 1819 | <a id="reg-1819"></a><a id="ha16"></a>HA16 (here `HA16_AI7_Expansion_Allocation`) | R/W | ×1 | 0…52 | AI7 expansion allocation |
| `0x071C` | 1820 | <a id="reg-1820"></a><a id="ha17"></a>HA17 (here `HA17_AI1_Evj_Allocation`) | R/W | ×1 | 0…52 | AI1 Evj allocation |
| `0x071D` | 1821 | <a id="ha18"></a><a id="reg-1821"></a>HA18 (here `HA18_AI2_Evj_Allocation`) | R/W | ×1 | 0…52 | AI2 Evj allocation |

### 8.3 Digital inputs (HB)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0722` | 1826 | <a id="hb05"></a><a id="reg-1826"></a>HB05 (here `HB05_DI1_Expansion_Allocation`) | R/W | ×1 | 0…46 | DI1 expansion allocation |
| `0x0723` | 1827 | <a id="reg-1827"></a><a id="hb06"></a>HB06 (here `HB06_DI2_Expansion_Allocation`) | R/W | ×1 | 0…46 | DI2 expansion allocation |
| `0x0724` | 1828 | <a id="hb07"></a><a id="reg-1828"></a>HB07 (here `HB07_DI3_Expansion_Allocation`) | R/W | ×1 | 0…46 | DI3 expansion allocation |

### 8.4 Analog outputs (HC)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0729` | 1833 | <a id="reg-1833"></a><a id="hc05"></a>HC05 (here `HC05_AO1_Expansion_Allocation`) | R/W | ×1 | 0…7 | AO1 expansion allocation |
| `0x072A` | 1834 | <a id="reg-1834"></a><a id="hc06"></a>HC06 (here `HC06_AO2_Expansion_Allocation`) | R/W | ×1 | 0…7 | AO2 expansion allocation |
| `0x072B` | 1835 | <a id="reg-1835"></a><a id="hcf1"></a>HCF1 (here `HCF1_SupplyFan_PWM_Frequency`) | R/W | ×1 | 10…2000 Hz | Supply fan: frequency of the PWM output |
| `0x072C` | 1836 | <a id="reg-1836"></a><a id="hcf2"></a>HCF2 (here `HCF2_ReturnFan_PWM_Frequency`) | R/W | ×1 | 10…2000 Hz | Return fan: frequency of the PWM output |
| `0x072D` | 1837 | <a id="reg-1837"></a><a id="hcf3"></a>HCF3 (here `HCF3_Compressor_PWM_Frequency`) | R/W | ×1 | 10…2000 Hz | Compressor: frequency of the PWM output |

### 8.5 Digital outputs (HD)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0734` | 1844 | <a id="reg-1844"></a><a id="hd07"></a>HD07 (here `HD07_DO1_Expansion_Allocation`) | R/W | ×1 | 0…30 | DO1 expansion allocation |
| `0x0735` | 1845 | <a id="reg-1845"></a><a id="hd08"></a>HD08 (here `HD08_DO2_Expansion_Allocation`) | R/W | ×1 | 0…30 | DO2 expansion allocation |
| `0x0736` | 1846 | <a id="reg-1846"></a><a id="hd09"></a>HD09 (here `HD09_DO3_Expansion_Allocation`) | R/W | ×1 | 0…30 | DO3 expansion allocation |
| `0x0737` | 1847 | <a id="reg-1847"></a><a id="hd10"></a>HD10 (here `HD10_DO4_Expansion_Allocation`) | R/W | ×1 | 0…30 | DO4 expansion allocation |
| `0x0738` | 1848 | <a id="reg-1848"></a><a id="hd11"></a>HD11 (here `HD11_OpenCollector_Expansion_Allocation`) | R/W | ×1 | 0…30 | Open-collector expansion allocation |

[V#198]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947511
[V#200]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947520
[V#202]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947813
[V#203]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947815
