# HRDS+ — Modbus Register Definition

Machine-readable extraction of the Modbus register map for the **hej.luft HRDS+**
air-dehumidification module (made by INNOVA S.r.l.), taken from
[`HRDS+_Modbus_RTU_RS485_DE.pdf`](HRDS+_Modbus_RTU_RS485_DE.pdf) (Stand: Mai 2026).

This file is the **single source of truth for the registers**: which exist,
their addresses, names, encodings, ranges and value meanings. It is written to
be read by both humans and agents. If a value here disagrees with the PDF, the
PDF wins — please fix this file.

What the unit *does* with these registers (states, sequences, seasons,
variants) is in [`UNIT_BEHAVIOUR.md`](UNIT_BEHAVIOUR.md), what was tested on
hardware in [`UNIT_EVIDENCE.md`](UNIT_EVIDENCE.md). How the Home Assistant integration
uses them is in [`../adr/`](../adr/README.md) and [`../../README.md`](../../README.md),
not here.

**How it is organised.** Like the unit's own menus: first how to talk to the
unit and how to set it up ([§1](#1-transport-and-framing) to [§4](#4-setup)), then what you read and use every day
([§5](#5-operation-the-user-menu-and-live-values), the user menu and the live values), then the settings behind the
passwords: maintenance ([§6](#6-maintenance-menu-level-2)), installer ([§7](#7-installer-menu-level-3)) and manufacturer ([§8](#8-manufacturer-menu-level-4)). Within a
menu the registers are grouped by topic (fans, compressor, alarms, …) as in
the handbook's parameter list. Every register is in exactly one place; those the HRDS+ does
**not** use are on their own page, [`MODBUS_REGISTERS_UNUSED.md`](MODBUS_REGISTERS_UNUSED.md), under the same section numbers.
[§9](#9-address-map) maps the address ranges to the sections, [§10](#10-common-operations) has recipes, and [§3](#3-menus-and-parameter-groups) explains the
menu levels and the code groups (`PF`, `PE`, `HA`, …).

**Referring to a register.** Every register has one full name, and documents
name it only by that, as a link. The address, encoding and values are one click
away, in its row here.

| The register has | Full name and link | Anchor |
|---|---|---|
| a parameter code | `[PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02)` | the code in lower case |
| no code | `[Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105)` | `reg-` and the decimal address |
| a 32-bit value in two words | `[PM04_Cmp_Hours](MODBUS_REGISTERS.md#pm04)`, without "(Low)" | that of the low word |

* The full name is the Modbus manual's, as in the column *Name / code*. Where the
  manual gives a parameter only a code ([HA01_AI1_Allocation](#ha01)), or a name without its code at the
  front, the row adds "here" and the name this project gives it, made from the
  code and what the handbook calls the parameter. **A name after "here" is not the
  manufacturer's**; do not search for it in his documents.
* After the full name, the code alone is enough in the same paragraph, list item
  or table row: first `[PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02)`, then
  `[PH02](MODBUS_REGISTERS.md#ph02)`.
* A range gives both ends in full, each as a link; the registers between them are
  not listed: [PE06_CmpMod_MinPerc](#pe06) to [PE09_TimeIncDec_CmpMod](#pe09).
* In the register tables of this page and its sub page, the row's own name has no
  link. Every other register in a row, also in the range, is a link as anywhere
  else. The meaning does not start by repeating the row's own name.
* A table whose first column is `Address` has the link on the address, and the row
  needs no full name; only
  [the list of hej.luft's values](VENDOR_PARAMETERS.md#every-parameter) is such a
  table.
* Code blocks and commands hold names without a link. A section is linked as
  ``[`MODBUS_REGISTERS.md` §7.2](MODBUS_REGISTERS.md#72-fans-pf)``.

---

## 1. Transport and framing

The HRDS+ control board speaks **Modicon Modbus RTU over RS-485**. A
Modbus-TCP gateway (if fitted) exposes the same register model over TCP port 502.

Factory serial defaults:

| Setting       | Default | Register        |
|---------------|---------|-----------------|
| Modbus address| `1`     | [PH11_Modbus_Address](#ph11) |
| Baud rate     | `9600`  | [PH12_Modbus_Baud](#ph12) — `0=1200,1=2400,2=4800,3=9600,4=19200,5=28800,6=38400,7=57600` |
| Parity        | `None`  | [PH13_Modbus_Parity](#ph13) — `0=None,1=Odd,2=Even` |
| Stop bits     | `1`     | [PH14_Modbus_StopBit](#ph14) — `0=1 stop bit,1=2 stop bits` |

> The Modbus manual says that these four can only be changed at the display
> (Installer menu → MODBUS, password `2`) or with the service software. hej.luft
> corrects it: writing them over Modbus works too, but the connection is lost
> until the gateway uses the new settings [V#202]. Power-cycle the unit after
> changing them.

* **No coils / discrete inputs.** Read-only values are input registers (FC 04),
  read-write values holding registers (FC 03/06/16). 0/1 flags are analog
  registers, not bits [MB p.5].
* **Wide, sparse address space (≈0x0100–0x077A).** A single block read of the
  whole range exceeds Modbus' 125-register-per-request limit, so read in
  contiguous chunks per function code.
* **Keep the chunks small.** The controller answers 120 holding registers at once
  ([UNIT_EVIDENCE T47](UNIT_EVIDENCE.md#t47)), but a gateway in between may not: an
  earlier 120-register read got no reply at all, while 10-register reads covered the
  whole map ([T9](UNIT_EVIDENCE.md#t9)). The cause was not tested.
* The manual's own list is chapter 6, "FULL MODBUS REGISTER LIST" of
  `HRDS+_Modbus_RTU_RS485_DE.pdf`, in address order; this file holds the same
  registers, arranged by topic ([§9](#9-address-map) maps the address ranges).

## 2. Addressing and data types

* **`Addr HEX` / `Addr DEC`** in the tables below are the *direct* protocol
  addresses. Use them as they are with pymodbus (`address=` takes `Addr DEC`); do
  **not** apply a `-1` offset.
* All registers are **16-bit, big-endian**.
* **Function codes** (this is how Read/Write is split):
  * **`R/O` → FC 04** "Read Input Registers" [MB p.5].
  * **`R/W` → FC 03** "Read Holding Registers" [MB p.5]. The manual names no
    write function; the writes are the standard Modbus FC 06 (one register)
    and FC 16 (several).
* **The `Access` column** is the register's mode in the manual's list, nothing
  else. A few "high word" rows have no mode in the manual; their mode is the
  one of the neighbouring low word.
* **Everything is analog.** The manufacturer explicitly states that even 0/1
  status flags are analog registers — **there are no Modbus coils or discrete
  inputs** on this device.
* **The `Range` column and its footnotes.** The controller is a general one for
  many machines, and the Modbus manual gives the range the controller accepts
  [V#205]. The handbook's parameter list (HB 5.3) gives nearly the same ranges.
  * <a id="range-hrds"></a>**¹ HRDS+ range:** comes from hej.luft, specifically for
    the HRDS+ ([V#198], [V#200]; [PU11_Evaporation_Setpoint](#pu11): [V#106] and [VC]). Stay
    inside it; the integration offers nothing else. The controller's wider range
    follows it.
  * <a id="range-controller"></a>**² Controller range:** the only one known.
    The unit accepts all of it, but **not every value may be suitable for the
    HRDS+**. hej.luft's value for each parameter is in
    [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md).
  * Without a footnote: read-only values, times and dates, and ranges set by two
    other parameters.
* **Signed vs unsigned:** registers whose `Min` is negative (e.g. temperatures
  with `Min -3276.8`) are **INT16**; the rest are **UINT16**.
* **Scaling** (derived from the `Min/Max`/`Default` columns and the in-text
  notes):
  * Temperatures: value ×0.1 °C (e.g. raw `245` → `24.5 °C`). Range shown as
    `-3276.8 … 3276.7` ⇒ INT16 ÷10.
  * Setpoints ([SEtC_SummerSetpoint](#setc), [SEtH_WinterSetpoint](#seth), [Actual_Setpoint](#reg-1111)): ×0.1 °C.
  * **Fan speeds / analog-out percentages: value ×0.01 %** — *write two implied
    decimals*. e.g. `40 %` is the raw value `4000`; `85 %` is `8500`.
  * Humidity ([PU01_Humidity_Setpoint](#pu01), [AI_HretRoom](#reg-505), warning setpoint): integer **%RH**, no scale.
  * Working hours ([PM00_Limit_FansHours](#pm00)…[PM04_Cmp_Hours](#pm04)): raw = whole hours in two words, low word first
    ([UNIT_EVIDENCE T29](UNIT_EVIDENCE.md#t29)). The display's "Hours x10" shows raw ÷ 10, so
    the shipped limit raw `20000` ("2000.0") is 20000 h.
  * A date or time is a 32-bit value in two words (low word at the lower
    address). The manual gives the range but not the encoding; the clock
    ([CLOCK_RTC](#reg-1101)/[CLOCK_RTC (High)](#reg-1102)) counts seconds since 2000-01-01 00:00
    ([UNIT_EVIDENCE T41](UNIT_EVIDENCE.md#t41)).
  * The scale of the installer parameters ([§6](#6-maintenance-menu-level-2) to [§8](#8-manufacturer-menu-level-4)) was checked against a
    real unit's raw read-back where it held a value other than 0, except for 21 rows that take the scale of their
    neighbours: [PF22_DeltaReturnFan_Defrost](MODBUS_REGISTERS_UNUSED.md#pf22), [PS03_DelayOff_ExtDamper](MODBUS_REGISTERS_UNUSED.md#ps03), [PA54_RTCalarm_SignalType](#pa54), [PH15_RestoreDefault](#ph15), [PH18_HistoryReset](#ph18),
    [PE23_CmpMod_DiffIntegration](MODBUS_REGISTERS_UNUSED.md#pe23), [PE29_Frequency_Level2](#pe29), [PT05_RecircDamper_RelayStatus_Test](#pt05)–[PT11_Cmp_Perc_Test](#pt11), [PH31_EpjGraphBacklightMode](#ph31)–[PH35_Sun_Icon_Mode](#ph35), [PA61_ExtDamperLimit_Diff](MODBUS_REGISTERS_UNUSED.md#pa61), [PA62_MaxTime_DEU_ExtDampLimit](MODBUS_REGISTERS_UNUSED.md#pa62).
    [PA20_Diff_HighHumWarning](#pa20) is ×1: hej.luft's [parameter files](VENDOR_PARAMETERS.md) hold it as a whole 5 %.
  * **[PE24_RampSpeed_RPS](#pe24)–[PE26_RampSpeedMinStep_RPS](#pe26) scale.** The Modbus manual gives raw 0…200 for the
    handbook's 0…20 rps range, which fits ×0.1 (the reference unit's raw
    2 / 12 / 8 = 0.2 / 1.2 / 0.8 rps). The technical handbook (Dec. 2026)
    and the EVCO parameter driver show the raw values as rps without a
    decimal. The vendor gives the real ramps of [PE24](#pe24) and [PE26](#pe26) as 0.2 and
    0.8 per second, which fits ×0.1; for [PE25_RampSpeedAlarmOFF_RPS](#pe25) he is not sure (1.2 or 12).
    The rows below use ×0.1 ([#94](https://github.com/mikopp/homeassistant-innova-hrds/issues/94)).
  * [PE23_CmpMod_DiffIntegration](MODBUS_REGISTERS_UNUSED.md#pe23) and [PA22_NumberEvents_HighHum](MODBUS_REGISTERS_UNUSED.md#pa22) are not in hej.luft's parameter definitions `AA09`
    ([`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md#parameter-definitions)).
  * The parameters named "differential" here (for example [PE18_Diff_HPprealarm](MODBUS_REGISTERS_UNUSED.md#pe18),
    [Pb05_Diff_Preheating](MODBUS_REGISTERS_UNUSED.md#pb05), [PS07_DiffFreeCoolingHeating](MODBUS_REGISTERS_UNUSED.md#ps07), [PA17_Diff_TemperatureAlarm](#pa17), [PA34_Diff_HPalarm](MODBUS_REGISTERS_UNUSED.md#pa34), [PA44_Diff_AntifFreeze](#pa44)) are called
    "Hysterese" in the German handbook.

## 3. Menus and parameter groups

The unit has four menus behind the display, each with its own password
[HB 5.2.4]. The handbook's parameter list (§5.3) groups the parameters by
topic inside each menu and names them with a two- or three-letter **code**: the
first letters are the group (`PF` = fans), then comes a number. The Modbus
manual puts the same code in front of its register names, as in
[PF28_MinSpeedFan_Dehum](#pf28).
This page follows that order.

| Level | Menu in the handbook | Password | Contains | Section |
|-------|----------------------|----------|----------|---------|
| 1 | User menu (`USEr`) | none | Setpoints [SEtC_SummerSetpoint](#setc), [SEtH_WinterSetpoint](#seth), [PU01_Humidity_Setpoint](#pu01); band setpoints [SCC_Comfort_SetpointCold](#scc) to [FRN_ReturnFan_Night](MODBUS_REGISTERS_UNUSED.md#frn); user password [PSd1_UserPassword](#psd1) | [§5.2](#52-setpoints) |
| 2 | Maintenance menu (`MAIn`) | `1` ([PSd2_MaintainPassword](#psd2)) | `PM`: hour counters, manual settings, probe calibration | [§6](#6-maintenance-menu-level-2) |
| 3 | Installer menu (`InSt`) | `2` ([PSd3_InstallerPassword](#psd3)) | `PC` control, `PF` fans, `PE` compressor, `Pb` water valves, `PU` dehumidification, `PS` dampers, `Pr` heat recovery, `PA` protection, `PH` other, `PT` test | [§7](#7-installer-menu-level-3) |
| 4 | Manufacturer menu (`COnS`) | `10` ([PSd4_CostructorPassword](#psd4)), only while the unit is OFF | `PG` configuration, `HA`/`HB`/`HC`/`HD` hardware: allocation of analog inputs, digital inputs, analog outputs, digital outputs | [§8](#8-manufacturer-menu-level-4) |

The handbook warns that changes in levels 2 to 4 can make the unit operate
unsafely and void the warranty; the live values and the user menu need no
password.

**Parameters the HRDS+ does not use.** The controller also supports other hardware
(return fan, air quality probe, defrost, external damper, rotary heat exchanger,
expansion I/O). Its parameters are greyed out in the handbook's list and should
not be changed [V#203]. They have registers all the same, listed in
[`MODBUS_REGISTERS_UNUSED.md`](MODBUS_REGISTERS_UNUSED.md).

#### Greyed-out parameters that stay on this page

A used function, an optional probe or contact depends on these, so they are listed
here although the handbook greys them out:

| Parameters | Why |
|---|---|
| [PM20_SupplyFan_Manual](#pm20), [PM21_Enable_CmpManual](#pm21) | Show the manual fan request and a compressor forced on at the display |
| [PC06_ChangeoverProbe](#pc06), [PC09_SummerCommutationAir](#pc09), [PC10_WinterCommutationAir](#pc10) | Belong to the automatic season change ([PC05_ChangeMode_Type](#pc05)), which is not intended for the HRDS+ [V#202] |
| [PF07_MinSpeedSupplyFan_VMC](#pf07), [PF08_MaxSpeedSupplyFan_VMC](#pf08) | Limit the run-on speed [PF26_SupplyFan_PostSpeed](#pf26) |
| [PF13_TimeDZ_Integration](#pf13) | Step time of the fan control chosen with [PF31_IntegrationType](#pf31) |
| [PF23_SupplyFan_ForcedByDI](#pf23) | Fan speed forced by an added contact |
| [PA04_Delay_ProbeAlarm](#pa04), [PA05_ProbeAlarm_SignalType](#pa05) | Alarms of the probes that are fitted |
| [PH19_MinPPM_AirQuality](#ph19) | hej.luft's size code |
| [SCC_Comfort_SetpointCold](#scc) to [ONH_Night_OffsetHot](#onh), [FSC_SupplyFan_Comfort](#fsc) to [FSN_SupplyFan_Night](#fsn) | Setpoints of the time programs, which are off as shipped ([PH03_Enable_Scheduler](#ph03)) |

| Code group | Handbook menu name | Registers |
|------------|--------------------|-----------|
| [PM00_Limit_FansHours](#pm00)–[PM04_Cmp_Hours](#pm04), [PM90_LastMaintainDate](#pm90) | `Cntr`, COUNTERS (Zähler) | hour counters and limits, date of the last maintenance |
| [PM20_SupplyFan_Manual](#pm20)–[PM22_ReturnFan_Manual](MODBUS_REGISTERS_UNUSED.md#pm22) | `MAnU`, MANUAL | manual settings: supply-fan speed of the display, forced compressor, return fan |
| [PM80_Calibration_ReturnRoomProbe](#pm80)–[PM92_Calibration_EvaporationProbe](#pm92) | `CAL`, CALIBRATION | probe offsets |
| `PC` | `rEG`, CONTROL (Regelungen) | sniffing cycles, season change, water temperature limits |
| `PF` | `FAnS`, FANS (Ventilatoren) | fan speeds, bands, timing |
| `PE` | `CMP`, COMPRESSORS | compressor times, output, speed, pressure pre-alarm |
| `Pb` | `VALU`, VALVES (Wasserventil) | valve delays, anti-stagnation, preheating |
| `PU` | `HUM`, DEHUMIDITY (Entfeuchtung) | dehumidify conditions, evaporator setpoint |
| `PS` | `dAMP`, DAMPERS (Klappen) | recirculation and external damper |
| `Pr` | `rECO`, HEAT REC. | heat exchanger |
| `PA` | `SECU`, PROTECTION (Sicherheit) | alarm delays, relays and limits |
| `PH` | `OtHr`, OTHER (MISC) | Modbus link and enables, setpoint limits, display |
| `PT` | `Test` | test mode |
| `PG` | `COnF`, CONFIGURATION | machine type, options |
| `HA`, `HB`, `HC`, `HD` | `Hard-AI`, `Hard-DI`, `Hard-AO`, `Hard-DO` | hardware allocation of analog inputs, digital inputs, analog outputs, digital outputs |

In the address space the parameters from [PM00_Limit_FansHours](#pm00) to [HD11_OpenCollector_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hd11) follow this
menu order; the parameters from [Pb07_ActiveTime_SniffingWaterValve](#pb07) to [PH35_Sun_Icon_Mode](#ph35) were added later and sit in
mixed groups, which is why, for example, [PF27_MinSpeedFan_Integ](#pf27)/[PF28_MinSpeedFan_Dehum](#pf28) (1852/1853) are far from
[PF09_MaxSpeedFan_Integ](#pf09)/[PF10_MaxSpeedFan_Dehum](#pf10) (1646/1647). [§9](#9-address-map) lists the ranges.

## 4. Setup

Modbus write commands are **ignored** unless the matching "by BMS" function is
enabled. An `OFF` command always wins over any `ON` command, regardless of
source (contact, display, Modbus). What to set before control over Modbus
works, and where the register is:

| Step | Register | Set | Why |
|------|----------|-----|-----|
| Modbus link | [PH11_Modbus_Address](#ph11)–[PH14_Modbus_StopBit](#ph14) | at the display | Address, baud rate, parity, stop bits; see [§1](#1-transport-and-framing) |
| No display | [PH01_Enable_OnOffByKey](#ph01) and [HA00_TH_Probe_Source](#ha00) | both `0` | While [PH01](#ph01) is `1` with no display the unit stays OFF by display and an OFF from any source beats a Modbus ON; [HA00](#ha00) names the source of the room temperature and humidity ([§8.2](#82-analog-inputs-ha)) |
| On and off | [PH02_Enable_OnOffByBMS](#ph02) | `1` | Allows the On/Off request [Status_OnOff_byBMS](#reg-1105) |
| Dehumidify request | [PH28_Enable_DehumByBMS](#ph28) | `1` | Allows the DEU request [Status_Dehum_byBMS](#reg-1140) |
| Integration request | [PH27_Enable_IntegByBMS](#ph27) and [PG02_EnableIntegration](#pg02) | `1` | Allows the INT request [Status_Integ_byBMS](#reg-1139); [PG02](#pg02) is the unit's active-cooling option |
| Season without display | [HB04_DI4_Configuration](#hb04) | `4` summer, `3` winter | Other values raise AL25; with a display the season is set there ([PC11_PriorityChangeMode_Display](#pc11)) |

The rows themselves are in [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) (the enables), [§8.1](#81-configuration-pg), [§8.2](#82-analog-inputs-ha) and
[§8.3](#83-digital-inputs-hb). What each setting does is in
[UNIT_BEHAVIOUR §4](UNIT_BEHAVIOUR.md#4-who-controls-it); §10
gives the write sequences.

## 5. Operation: the user menu and live values

Everything here works without a password: the live values of the unit and the
settings of the handbook's user menu.

### 5.1 Unit status, on and off, season and requests

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0450` | 1104 | <a id="reg-1104"></a>`sm_UnitStatus` | R/O | — | — | Whether the unit is on, or what keeps it off: `0=OFF by display`, `1=OFF by DI`, `2=OFF by BMS`, `3=OFF by scheduler`, `4=OFF by RTC`, `5=ON` |
| `0x0451` | 1105 | <a id="reg-1105"></a>`Status_OnOff_byBMS` | R/W | — | — | The on/off command over Modbus: `0=Off`, `1=On`. The unit follows it only while the permission [PH02_Enable_OnOffByBMS](#ph02) is 1. |
| `0x062F` | 1583 | <a id="reg-1583"></a>`Mode_OperatingMode` | R/O | — | — | Season setting: `0=Summer`, `1=Winter`, `2=Auto`. Read-only: shows the result of a season change. |
| `0x0456` | 1110 | <a id="reg-1110"></a>`ModeStatus` | R/O | — | — | Season in use and who set it: `0=Summer manual`, `1=Winter manual`, `2=Summer auto`, `3=Winter auto`, `4=Summer DI`, `5=Winter DI` |
| `0x0461` | 1121 | <a id="reg-1121"></a>`DehumRequest` | R/O | — | — | Whether the unit has a dehumidify request now, from any source: `0=No`, `1=Yes` |
| `0x0473` | 1139 | <a id="reg-1139"></a>`Status_Integ_byBMS` | R/W | — | — | Integration request over Modbus, **cooling in summer, heating in winter**: `0=No`, `1=Yes`. (Requires [PH27_Enable_IntegByBMS](#ph27)=1.) |
| `0x0474` | 1140 | <a id="reg-1140"></a>`Status_Dehum_byBMS` | R/W | — | — | Dehumidify request over Modbus: `0=No`, `1=Yes`. (Requires [PH28_Enable_DehumByBMS](#ph28)=1.) |

**Names.** [Status_OnOff_byBMS](#reg-1105), [Status_Dehum_byBMS](#reg-1140) and [Status_Integ_byBMS](#reg-1139)
are **commands**: the BMS writes them
(R/W) and the unit acts on them only with the matching enable ([PH02_Enable_OnOffByBMS](#ph02),
[PH28_Enable_DehumByBMS](#ph28), [PH27_Enable_IntegByBMS](#ph27)). Despite the prefix they are not status. What the unit
reports is [DehumRequest](#reg-1121), its current dehumidify request **from any source**
(this command, a digital input, the display, its own humidity control), and
[sm_UnitStatus](#reg-1104). The unit's own terms: **DEU** is the dehumidification
request (digital input function 5/6 "Dehumidification request", bit
"Dehum request" of [Packed_logicDI1](#reg-257)), **INT** the integration request (function 7/8 "Heat
regulation request", bit "Integration/thermo request"); "by BMS" is the
manual's word for Modbus [HB 5.3, MB p.5, p.13]. Only DEU can be read back; INT
cannot ([UNIT_BEHAVIOUR §4.3](UNIT_BEHAVIOUR.md#43-requests-deu-and-int)).

> **Integration (INT)** ([Status_Integ_byBMS](#reg-1139)) cools in summer and supports heating in
> winter; **DEU** ([Status_Dehum_byBMS](#reg-1140)) dehumidifies. What each request does in which
> season: [UNIT_BEHAVIOUR §3](UNIT_BEHAVIOUR.md#3-operating-modes).

The enables for these writes are in [§4](#4-setup); the season switch over Modbus
([HB04_DI4_Configuration](#hb04)) is in [§8.3](#83-digital-inputs-hb), the season mode and priority ([PC05_ChangeMode_Type](#pc05),
[PC11_PriorityChangeMode_Display](#pc11)) in [§7.1](#71-control-pc).

**Two registers called "integration".** [Status_Integ_byBMS](#reg-1139) and
[FanIntegration_Request](#reg-1112) both contain the word *integration* but are
unrelated: [Status_Integ_byBMS](#reg-1139) is the **INT request** (cooling in summer, heating support in
winter, written by the BMS); [FanIntegration_Request](#reg-1112) is a read-only "fans integration request", a
fan request in % of the INT fan control ([§5.3](#53-fan-compressor-dampers-and-valves)). It read 0 while the supply
fan ran for a dehumidify request ([UNIT_EVIDENCE T16](UNIT_EVIDENCE.md#t16)).

### 5.2 Setpoints

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0630` | 1584 | <a id="reg-1584"></a><a id="setc"></a>`SEtC_SummerSetpoint` | R/W | INT16 ×0.1 °C | [PH07_MinValue_SetpointCold](#ph07)…[PH08_MaxValue_SetpointCold](#ph08) | Summer (cooling) room setpoint. Default 24.0 °C. The Modbus manual's maximum of 158.0 is in °F (70 °C) [V#202]. |
| `0x0631` | 1585 | <a id="reg-1585"></a><a id="seth"></a>`SEtH_WinterSetpoint` | R/W | INT16 ×0.1 °C | [PH09_MinValue_SetpointHot](#ph09)…[PH10_MaxValue_SetpointHot](#ph10) | Winter (heating) room setpoint. Default 14.0 °C. The Modbus manual's default of 20.0 °C does not fit the HRDS+, and its maximum of 158.0 is °F (70 °C) [V#202] ([UNIT_BEHAVIOUR §4.4](UNIT_BEHAVIOUR.md#44-room-sensors-and-setpoints)). |
| `0x0632` | 1586 | <a id="reg-1586"></a><a id="pu01"></a>`PU01_Humidity_Setpoint` | R/W | ×1 | 0…100 %RH [²](#range-controller) | Humidity setpoint of the unit's own dehumidifying. Default 55 %RH. |
| `0x0457` | 1111 | <a id="reg-1111"></a>`Actual_Setpoint` | R/O | INT16 ×0.1 °C | — | Active room setpoint in use |
| `0x0633` | 1587 | <a id="reg-1587"></a><a id="scc"></a>`SCC_Comfort_SetpointCold` | R/W | INT16 ×0.1 °C | [PH07_MinValue_SetpointCold](#ph07)…[PH08_MaxValue_SetpointCold](#ph08) | Comfort band: room temperature setpoint in summer |
| `0x0634` | 1588 | <a id="reg-1588"></a><a id="sch"></a>`SCH_Comfort_SetpointHot` | R/W | INT16 ×0.1 °C | [PH09_MinValue_SetpointHot](#ph09)…[PH10_MaxValue_SetpointHot](#ph10) | Comfort band: room temperature setpoint in winter |
| `0x0635` | 1589 | <a id="reg-1589"></a><a id="oec"></a>`OEC_Economy_OffsetCold` | R/W | ×0.1 | −20.0…20.0 K [²](#range-controller) | Economy band: offset of the summer setpoint (handbook default 1.0) |
| `0x0636` | 1590 | <a id="reg-1590"></a><a id="oeh"></a>`OEH_Economy_OffsetHot` | R/W | ×0.1 | −20.0…20.0 K [²](#range-controller) | Economy band: offset of the winter setpoint (handbook default −1.0) |
| `0x0637` | 1591 | <a id="reg-1591"></a><a id="onc"></a>`ONC_Night_OffsetCold` | R/W | ×0.1 | −20.0…20.0 K [²](#range-controller) | Night band: offset of the summer setpoint (handbook default 2.0) |
| `0x0638` | 1592 | <a id="reg-1592"></a><a id="onh"></a>`ONH_Night_OffsetHot` | R/W | ×0.1 | −20.0…20.0 K [²](#range-controller) | Night band: offset of the winter setpoint (handbook default −2.0) |
| `0x063B` | 1595 | <a id="reg-1595"></a><a id="fsc"></a>`FSC_SupplyFan_Comfort` | R/W | ×0.01 | 0–100 % [²](#range-controller); handbook [PF07_MinSpeedSupplyFan_VMC](#pf07)..[PF08_MaxSpeedSupplyFan_VMC](#pf08) | Comfort band: supply-fan speed |
| `0x063C` | 1596 | <a id="reg-1596"></a><a id="fse"></a>`FSE_SupplyFan_Economy` | R/W | ×0.01 | 0–100 % [²](#range-controller); handbook [PF07_MinSpeedSupplyFan_VMC](#pf07)..[PF08_MaxSpeedSupplyFan_VMC](#pf08) | Economy band: supply-fan speed |
| `0x063D` | 1597 | <a id="reg-1597"></a><a id="fsn"></a>`FSN_SupplyFan_Night` | R/W | ×0.01 | 0–100 % [²](#range-controller); handbook [PF07_MinSpeedSupplyFan_VMC](#pf07)..[PF08_MaxSpeedSupplyFan_VMC](#pf08) | Night band: supply-fan speed |

> Setpoints only take effect when a display is present **or** external probes
> are connected [MB p.6]. Clamps and automatic thresholds:
> [UNIT_BEHAVIOUR §4.3 and §4.4](UNIT_BEHAVIOUR.md#43-requests-deu-and-int).

[PU01_Humidity_Setpoint](#pu01) is clamped by [PH29_Min_Humidity_Setpoint](#ph29)/[PH30_Max_Humidity_Setpoint](#ph30) ([§7.9](#79-other-modbus-link-enables-limits-and-display-ph)); the room-temperature
limits of the setpoints are [PH07_MinValue_SetpointCold](#ph07)–[PH10_MaxValue_SetpointHot](#ph10) (same section); the
high-humidity warning setpoint [PA19_Setpoint_HighHumWarning](#pa19) is in [§7.8](#78-protection-and-alarm-settings-pa). The band
setpoints are those of the time programs ([§5.7](#57-time-programs-clock-and-holiday)): the comfort, economy and
night bands, with the supply-fan setpoint of each band. The offsets have the
handbook's range; the Modbus manual's ±36.0 is the same in °F.

### 5.3 Fan, compressor, dampers and valves

The live values of the fan, compressor, dampers and valves. The fan's speed
band, its other settings and how the bands apply are in [§7.2](#72-fans-pf); the
compressor's settings are in [§7.3](#73-compressor-pe), the dampers' in [§7.6](#76-dampers-ps), the
valves' in [§7.4](#74-water-valves-pb).

How the airflow behaves (passive MVHR flow, recirculation coupled to every
request, what is known about running without it) is in
[UNIT_BEHAVIOUR §6.1](UNIT_BEHAVIOUR.md#61-fan), in particular
[§6.2 Recirculation is coupled to every request](UNIT_BEHAVIOUR.md#62-recirculation).

**Fan**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x027F` | 639 | <a id="reg-639"></a>`outAO_SupplyFan` | R/O | ×0.01 | 0–100 % | Actual supply-fan analog output %: the speed the fan is driven at |
| `0x045F` | 1119 | <a id="reg-1119"></a>`SupplyFan_Status` | R/O | — | — | What the supply fan does: `0=Disable`, `1=OFF`, `2=Wait ON`, `3=ON`, `4=Wait OFF`, `5=Alarm`. Wait ON: about to start; Wait OFF: running on after a request [HB 6.2] |
| `0x045D` | 1117 | <a id="reg-1117"></a>`actRPMsupplyFan` | R/O | — | 0–65535 rpm | Supply-fan actual RPM. Needs an input allocated to the tachometer (input function 45 or 46, [§8.2](#82-analog-inputs-ha) and [§8.3](#83-digital-inputs-hb)); 0 without one ([UNIT_BEHAVIOUR §6.1](UNIT_BEHAVIOUR.md#61-fan)) |
| `0x0458` | 1112 | <a id="reg-1112"></a>`FanIntegration_Request` | R/O | ×0.01 | 0–100 % | "Fans integration request": the fan request of the integration (INT) fan control ([PF31_IntegrationType](#pf31)) [MB p.14]. Not a 0/1 flag and not the INT request ([Status_Integ_byBMS](#reg-1139)), see [§5.1](#51-unit-status-on-and-off-season-and-requests). Read 0 while the fan ran during two dehumidify requests ([UNIT_BEHAVIOUR T16, T18](UNIT_EVIDENCE.md#2-test-log)) |
| `0x045A` | 1114 | <a id="reg-1114"></a>`SupplyFan_ManualRequest` | R/O | ×0.01 | 0–100 % | Current manual (display) fan request; reads the same as [PM20_SupplyFan_Manual](#pm20) |
| `0x045B` | 1115 | <a id="reg-1115"></a>`Supply_TimeBandsRequest` | R/O | ×0.01 | 0–100 % | Fan speed the time programs ask for [MB p.15] |
| `0x045C` | 1116 | <a id="reg-1116"></a>`SupplyFan_RemoteRequest` | R/O | ×0.01 | 0–100 % | Fan speed the potentiometer (0–10 V input) asks for |

**Compressor**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0281` | 641 | <a id="reg-641"></a>`outAO_Cmp` | R/O | ×0.01 | 0–100 % | Compressor output; 100 % stands for the speed in [PE27_MaxRPS_Cmp](#pe27) |
| `0x0462` | 1122 | <a id="reg-1122"></a>`CmpStatus` | R/O | — | — | What the compressor does: `0=Disable`, `1=Alarm`, `2=Manual`, `3=Wait ON`, `4=ON`, `5=Wait OFF`, `6=OFF`. Wait ON and Wait OFF: a protection time ([PE01_TminOffCmp](#pe01) to [PE04_TminFanCmp](#pe04)) must pass first [HB 6.3] |

**Dampers**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x046E` | 1134 | <a id="reg-1134"></a>`outDO_RecircDamper` | R/O | — | — | Recirculation damper: `0=OFF` (damper closed), `1=ON` (damper open), `2=Disable` (no damper output allocated; expected on a non-`R` unit) |

**Water valves**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0464` | 1124 | <a id="reg-1124"></a>`outDO_WaterCond` | R/O | — | — | Internal water condenser valve (relay K4): `0=OFF`, `1=ON`, `2=Disable`. A real unit reads `1` in standby, against the handbook's description; the vendor assumes that OFF means cooling and ON dehumidifying, not checked [V#202]; see [UNIT_BEHAVIOUR §6.4](UNIT_BEHAVIOUR.md#64-internal-valve). |
| `0x0466` | 1126 | <a id="reg-1126"></a>`outDO_WaterFlow` | R/O | — | — | External water valve V3V (relay K5) — the PM pump output is switched together with it: `0=OFF`, `1=ON`, `2=Disable` (output not configured). |

### 5.4 Sensors and probes

Read-only values, FC 04.

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x01F3` | 499 | <a id="reg-499"></a>`AI_TreturnRoom` | R/O | INT16 ×0.1 °C | — | Return/room air temperature (needs display or external probe) |
| `0x01F5` | 501 | <a id="reg-501"></a>`AI_Twater` | R/O | INT16 ×0.1 °C | — | Water-circuit temperature |
| `0x01F9` | 505 | <a id="reg-505"></a>`AI_HretRoom` | R/O | INT16 %RH | — | Return/room relative humidity (needs display or external probe) |
| `0x01FB` | 507 | <a id="reg-507"></a>`AI_RemoteSupply` | R/O | INT16 ×0.01 | — | Signal of the fan potentiometer (0–10 V input) |
| `0x01FF` | 511 | <a id="reg-511"></a>`AI_Tevaporation` | R/O | INT16 ×0.1 °C | — | Evaporator temperature, which the unit modulates the compressor on (inverter-compressor version only) |

**Which probe is on which input**

| Register | Input | Probe | Notes |
|----------|-------|-------|-------|
| [AI_TreturnRoom](#reg-499) | AI2 (M2) when [HA02_AI2_Allocation](#ha02) = 45, or the display | NTC 10 kΩ @ 25 °C, B 3435 | Probe fault: AL28 |
| [AI_Twater](#reg-501) | AI5 (M5), factory wired | — | Probe fault: AL30 |
| [AI_HretRoom](#reg-505) | AI3 (M3) when [HA03_AI3_Allocation](#ha03) = 53/54, or the display | 4–20 mA (`53`) or 0–10 V (`54`), 0–100 %RH | Probe fault: AL34 |
| [AI_Tevaporation](#reg-511) | AI4 (M4), factory wired | — | Inverter version only; probe fault: AL39 |

The high- and low-pressure switches (DI1/DI2, the frost thermostat on DI2's
input) are digital inputs with no analog register; they raise AL12 / AL11.
Sources: [HB 6.3, 6.7, 7.3]; [MB p.7].

What each probe drives, and how the unit behaves with and without a display
or probes: [UNIT_BEHAVIOUR §4.4](UNIT_BEHAVIOUR.md#44-room-sensors-and-setpoints).
The source of the room temperature and humidity is [HA00_TH_Probe_Source](#ha00) ([§8.2](#82-analog-inputs-ha)).

**Probe fault bits**

| Alarm | Register | Bit |
|-------|----------|-----|
| AL28 — room temperature probe fault | [PackedAlarm_2](#reg-769) | 11 |
| AL34 — room humidity probe fault | [PackedAlarm_3](#reg-770) | 1 |

**Unwired analog inputs read a sentinel, not a temperature**

Observed on an HRDS+ 30 with no display and no external probes ([HA00_TH_Probe_Source](#ha00) = 2,
[PH01_Enable_OnOffByKey](#ph01) = 1): [AI_TreturnRoom](#reg-499), [AI_Toutdoor](MODBUS_REGISTERS_UNUSED.md#reg-500), [AI_Texhaust](MODBUS_REGISTERS_UNUSED.md#reg-502),
[AI_Tdischarge](MODBUS_REGISTERS_UNUSED.md#reg-503), [AI_HretRoom](#reg-505) and [AI_AirQuality](MODBUS_REGISTERS_UNUSED.md#reg-506) all read raw
`32772` (`0x8004`); register [AI_RemoteSupply](#reg-507) read `32762` (`0x7FFA`). Decoded as INT16 ×0.1
that is **-3276.4 °C** (and -32764 %RH), which is never a real reading. The
factory-wired [AI_Twater](#reg-501) and [AI_Tevaporation](#reg-511) read normally.

This sentinel is empirical, not in the manufacturer tables. A window of
`0x7FF0..0x800F` covers both observed words and cannot collide with a real
reading (±3276 °C). Negative temperatures are fine (-1.0 °C = `0xFFF6`). What a
wired but broken probe reads is not known yet.

### 5.5 Digital and analog I/O status

The device packs digital inputs/outputs into 16-bit registers using **2 bits
per signal** (`bitN..bitN+1`); a non-zero pair means active, except that an
input without a function reads 2 in [Packed_logicDI1](#reg-257) (seen for `DEU` and `INT`,
[T49](UNIT_EVIDENCE.md#t49)). The exception to the packing is
[Packed_DI](#reg-256), one bit per input. The analog outputs are in [§5.3](#53-fan-compressor-dampers-and-valves).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0100` | 256 | <a id="reg-256"></a>`Packed_DI` | R/O | — | — | bit0=DI01, bit1=DI02, bit2=DI03, bit3=DI04, bit4=DI01 Exp, bit5=DI02 Exp, bit6=DI03 Exp (1 bit per input) |
| `0x0101` | 257 | <a id="reg-257"></a>`Packed_logicDI1` | R/O | — | — | bit0-1=Remote on/off, bit2-3=Summer/Winter, bit4-5=Dehum request, bit6-7=Integration/thermo request, bit8-9=Water flow switch, bit10-11=Supply fan flow switch, bit12-13=Return fan flow switch, bit14-15=Supply air filter. Per input: `0`=open, `1`=closed, `2`=no function allocated ([T49](UNIT_EVIDENCE.md#t49)) |
| `0x0102` | 258 | <a id="reg-258"></a>`Packed_logicDI2` | R/O | — | — | bit0-1=Return air filter, bit2-3=Forced fan, bit4-5=Thermal supply fan, bit6-7=Thermal return fan, bit8-9=Tacho supply fan, bit10-11=Tacho return fan, bit12-13=Low pressure, bit14-15=High pressure |
| `0x0103` | 259 | <a id="reg-259"></a>`Packed_logicDI3` | R/O | — | — | bit0-1=Thermal compressor, bit2-3=Fire/smoke alarm, bit4-5=Phase sequence, bit6-7=Antifreeze, bit8-9=Generic alarm, bit10-11=Generic warning, bit12-13=Economy, bit14-15=Only ventilation |
| `0x0180` | 384 | <a id="reg-384"></a>`Packed_DO1` | R/O | — | — | bit0-1=Supply fan, bit2-3=Return fan, bit4-5=Compressor (K6), bit6-7=External damper, bit8-9=Recirculation damper (K1), bit10-11=External water valve or pump (K5), bit12-13=Water condensation valve (K4) (`0=Integration,1=Dehumidify`), bit14-15=Air condensation valve |
| `0x0181` | 385 | <a id="reg-385"></a>`Packed_DO2` | R/O | — | — | bit0-1=Heat exchanger, bit2-3=Free-cooling bypass, bit4-5=On/Off, bit6-7=Summer/Winter, bit8-9=Serious alarm, bit10-11=Light alarm, bit12-13=High humidity |

### 5.6 Alarms

**Active alarms** (R/O, FC 04). Each bit = one alarm code. Bit set ⇒ alarm active.

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x044F` | 1103 | <a id="reg-1103"></a>`OR_Alarms` | R/O | — | — | `1` while at least one alarm is active, otherwise `0` |
| `0x0300` | 768 | <a id="reg-768"></a>`PackedAlarm_1` | R/O | — | — | bit00=AL01 … bit15=AL16 |
| `0x0301` | 769 | <a id="reg-769"></a>`PackedAlarm_2` | R/O | — | — | bit00=AL17 … bit15=AL32 |
| `0x0302` | 770 | <a id="reg-770"></a>`PackedAlarm_3` | R/O | — | — | bit00=AL33, bit01=AL34, bit02=AL35, bit03=AL36 [MB p.10; p.14 has it as reserved], bit04=AL37, bit05=AL38, bit06=AL39 |

**Alarm codes.** What triggers each alarm, what it stops and how it resets:
[UNIT_BEHAVIOUR §7](UNIT_BEHAVIOUR.md#7-protections-and-alarms).

| Code | Description |
|------|-------------|
| AL02 | High humidity |
| AL03 | High summer water temperature |
| AL04 | Low winter water temperature |
| AL11 | Compressor low-pressure / frost-thermostat |
| AL12 | Compressor high-pressure switch |
| AL16 | Water-circuit antifreeze |
| AL18 | Generic alarm |
| AL19 | Generic warning |
| AL22 | Dirty filters |
| AL25 | I/O configuration error |
| AL26 | RTC clock failed/disconnected |
| AL28 | Room/return temperature probe fault |
| AL29 | Outdoor temperature probe fault |
| AL30 | Water temperature probe fault |
| AL34 | Room/return humidity probe fault |
| AL36 | Fan potentiometer fault |
| AL39 | Evaporator temperature probe fault |

**Alarm reset registers** (R/W). Only these alarms have a reset register; the
others reset themselves or at the unit. The alarm delays, relays and limits are
in [§7.8](#78-protection-and-alarm-settings-pa).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x030B` | 779 | <a id="reg-779"></a>`BMS_AL01` | R/W | — | — | Write `1` to reset AL01 |
| `0x030C` | 780 | <a id="reg-780"></a>`BMS_AL02` | R/W | — | — | Write `1` to reset AL02 |
| `0x030D` | 781 | <a id="reg-781"></a>`BMS_AL07` | R/W | — | — | Write `1` to reset AL07 |
| `0x030E` | 782 | <a id="reg-782"></a>`BMS_AL08` | R/W | — | — | Write `1` to reset AL08 |
| `0x030F` | 783 | <a id="reg-783"></a>`BMS_AL09` | R/W | — | — | Write `1` to reset AL09 |
| `0x0310` | 784 | <a id="reg-784"></a>`BMS_AL10` | R/W | — | — | Write `1` to reset AL10 |
| `0x0311` | 785 | <a id="reg-785"></a>`BMS_AL11` | R/W | — | — | Write `1` to reset AL11 |
| `0x0312` | 786 | <a id="reg-786"></a>`BMS_AL12` | R/W | — | — | Write `1` to reset AL12 |
| `0x0313` | 787 | <a id="reg-787"></a>`BMS_AL13` | R/W | — | — | Write `1` to reset AL13 |
| `0x0314` | 788 | <a id="reg-788"></a>`BMS_AL14` | R/W | — | — | Write `1` to reset AL14 |
| `0x0315` | 789 | <a id="reg-789"></a>`BMS_AL15` | R/W | — | — | Write `1` to reset AL15 |
| `0x0316` | 790 | <a id="reg-790"></a>`BMS_AL17` | R/W | — | — | Write `1` to reset AL17 |
| `0x0317` | 791 | <a id="reg-791"></a>`BMS_AL18` | R/W | — | — | Write `1` to reset AL18 |
| `0x0318` | 792 | <a id="reg-792"></a>`BMS_AL19` | R/W | — | — | Write `1` to reset AL19 |
| `0x0319` | 793 | <a id="reg-793"></a>`BMS_AL21` | R/W | — | — | Write `1` to reset AL21 |
| `0x031A` | 794 | <a id="reg-794"></a>`BMS_AL26` | R/W | — | — | Write `1` to reset AL26 |

**Filter alarm AL22 is reset by writing `0` to [PM01_SupplyFan_Hours](#pm01).**

### 5.7 Time programs, clock and holiday

Four daily time bands (F1 to F4) for each weekday. A mode register holds
`0=Disable`, `1=OFF`, `2=Comfort`, `3=Economy` or `4=Night`; a start time of
day takes two words (low word first). The time programs are enabled with
[PH03_Enable_Scheduler](#ph03) ([§7.9](#79-other-modbus-link-enables-limits-and-display-ph)); the setpoints and fan speeds of the bands are in
[§5.2](#52-setpoints). The active band is [ActualBand_TB](#reg-1106).

**Clock, active band and holiday**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x044D` | 1101 | <a id="reg-1101"></a>`CLOCK_RTC (Low)` | R/W | — | 01.01.2000 … 19.01.2068 03:14:07 | Real-time clock, low word of a 32-bit value |
| `0x044E` | 1102 | <a id="reg-1102"></a>`CLOCK_RTC (High)` | R/W | — | — | Real-time clock, high word |
| `0x0452` | 1106 | <a id="reg-1106"></a>`ActualBand_TB` | R/O | — | — | Active time band: `0=Disable`, `1=OFF`, `2=Comfort`, `3=Economy`, `4=Night`, `5=Holiday`, `6=Economy DI` |
| `0x0453` | 1107 | <a id="reg-1107"></a>`StartHoliday_BMS` | R/W | — | 0–1 [²](#range-controller) | Start command for the holiday period |
| `0x0454` | 1108 | <a id="reg-1108"></a>`Holiday_end (Low)` | R/O | — | 01.01.2000 … 19.01.2068 03:14:07 | Holiday end date and time, low word of a 32-bit value |
| `0x0455` | 1109 | <a id="reg-1109"></a>`Holiday_end (High)` | R/O | — | — | Holiday end date and time, high word |
| `0x05D9` | 1497 | <a id="reg-1497"></a>`Holiday_Days` | R/W | — | 0–255 [²](#range-controller) | Length of the holiday period: days |
| `0x05DA` | 1498 | <a id="reg-1498"></a>`Holiday_Hours` | R/W | — | 0–23 [²](#range-controller) | Length of the holiday period: hours |

**Time program slots**

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x05DB` | 1499 | <a id="reg-1499"></a>`F1_Monday_p1` | R/W | — | 0–4 [²](#range-controller) | Monday F1 mode |
| `0x05DC` | 1500 | <a id="reg-1500"></a>`F1_Monday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Monday F1 start time, low word |
| `0x05DD` | 1501 | <a id="reg-1501"></a>`F1_Monday_h1` (High) | R/W | — | — | Monday F1 start time, high word |
| `0x05DE` | 1502 | <a id="reg-1502"></a>`F2_Monday_p2` | R/W | — | 0–4 [²](#range-controller) | Monday F2 mode |
| `0x05DF` | 1503 | <a id="reg-1503"></a>`F2_Monday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Monday F2 start time, low word |
| `0x05E0` | 1504 | <a id="reg-1504"></a>`F2_Monday_h2` (High) | R/W | — | — | Monday F2 start time, high word |
| `0x05E1` | 1505 | <a id="reg-1505"></a>`F3_Monday_p3` | R/W | — | 0–4 [²](#range-controller) | Monday F3 mode |
| `0x05E2` | 1506 | <a id="reg-1506"></a>`F3_Monday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Monday F3 start time, low word |
| `0x05E3` | 1507 | <a id="reg-1507"></a>`F3_Monday_h3` (High) | R/W | — | — | Monday F3 start time, high word |
| `0x05E4` | 1508 | <a id="reg-1508"></a>`F4_Monday_p4` | R/W | — | 0–4 [²](#range-controller) | Monday F4 mode |
| `0x05E5` | 1509 | <a id="reg-1509"></a>`F4_Monday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Monday F4 start time, low word |
| `0x05E6` | 1510 | <a id="reg-1510"></a>`F4_Monday_h4` (High) | R/W | — | — | Monday F4 start time, high word |
| `0x05E7` | 1511 | <a id="reg-1511"></a>`F1_Tuesday_p1` | R/W | — | 0–4 [²](#range-controller) | Tuesday F1 mode |
| `0x05E8` | 1512 | <a id="reg-1512"></a>`F1_Tuesday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Tuesday F1 start time, low word |
| `0x05E9` | 1513 | <a id="reg-1513"></a>`F1_Tuesday_h1` (High) | R/W | — | — | Tuesday F1 start time, high word |
| `0x05EA` | 1514 | <a id="reg-1514"></a>`F2_Tuesday_p2` | R/W | — | 0–4 [²](#range-controller) | Tuesday F2 mode |
| `0x05EB` | 1515 | <a id="reg-1515"></a>`F2_Tuesday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Tuesday F2 start time, low word |
| `0x05EC` | 1516 | <a id="reg-1516"></a>`F2_Tuesday_h2` (High) | R/W | — | — | Tuesday F2 start time, high word |
| `0x05ED` | 1517 | <a id="reg-1517"></a>`F3_Tuesday_p3` | R/W | — | 0–4 [²](#range-controller) | Tuesday F3 mode |
| `0x05EE` | 1518 | <a id="reg-1518"></a>`F3_Tuesday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Tuesday F3 start time, low word |
| `0x05EF` | 1519 | <a id="reg-1519"></a>`F3_Tuesday_h3` (High) | R/W | — | — | Tuesday F3 start time, high word |
| `0x05F0` | 1520 | <a id="reg-1520"></a>`F4_Tuesday_p4` | R/W | — | 0–4 [²](#range-controller) | Tuesday F4 mode |
| `0x05F1` | 1521 | <a id="reg-1521"></a>`F4_Tuesday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Tuesday F4 start time, low word |
| `0x05F2` | 1522 | <a id="reg-1522"></a>`F4_Tuesday_h4` (High) | R/W | — | — | Tuesday F4 start time, high word |
| `0x05F3` | 1523 | <a id="reg-1523"></a>`F1_Wednesday_p1` | R/W | — | 0–4 [²](#range-controller) | Wednesday F1 mode |
| `0x05F4` | 1524 | <a id="reg-1524"></a>`F1_Wednesday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Wednesday F1 start time, low word |
| `0x05F5` | 1525 | <a id="reg-1525"></a>`F1_Wednesday_h1` (High) | R/W | — | — | Wednesday F1 start time, high word |
| `0x05F6` | 1526 | <a id="reg-1526"></a>`F2_Wednesday_p2` | R/W | — | 0–4 [²](#range-controller) | Wednesday F2 mode |
| `0x05F7` | 1527 | <a id="reg-1527"></a>`F2_Wednesday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Wednesday F2 start time, low word |
| `0x05F8` | 1528 | <a id="reg-1528"></a>`F2_Wednesday_h2` (High) | R/W | — | — | Wednesday F2 start time, high word |
| `0x05F9` | 1529 | <a id="reg-1529"></a>`F3_Wednesday_p3` | R/W | — | 0–4 [²](#range-controller) | Wednesday F3 mode |
| `0x05FA` | 1530 | <a id="reg-1530"></a>`F3_Wednesday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Wednesday F3 start time, low word |
| `0x05FB` | 1531 | <a id="reg-1531"></a>`F3_Wednesday_h3` (High) | R/W | — | — | Wednesday F3 start time, high word |
| `0x05FC` | 1532 | <a id="reg-1532"></a>`F4_Wednesday_p4` | R/W | — | 0–4 [²](#range-controller) | Wednesday F4 mode |
| `0x05FD` | 1533 | <a id="reg-1533"></a>`F4_Wednesday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Wednesday F4 start time, low word |
| `0x05FE` | 1534 | <a id="reg-1534"></a>`F4_Wednesday_h4` (High) | R/W | — | — | Wednesday F4 start time, high word |
| `0x05FF` | 1535 | <a id="reg-1535"></a>`F1_Thursday_p1` | R/W | — | 0–4 [²](#range-controller) | Thursday F1 mode |
| `0x0600` | 1536 | <a id="reg-1536"></a>`F1_Thursday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Thursday F1 start time, low word |
| `0x0601` | 1537 | <a id="reg-1537"></a>`F1_Thursday_h1` (High) | R/W | — | — | Thursday F1 start time, high word |
| `0x0602` | 1538 | <a id="reg-1538"></a>`F2_Thursday_p2` | R/W | — | 0–4 [²](#range-controller) | Thursday F2 mode |
| `0x0603` | 1539 | <a id="reg-1539"></a>`F2_Thursday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Thursday F2 start time, low word |
| `0x0604` | 1540 | <a id="reg-1540"></a>`F2_Thursday_h2` (High) | R/W | — | — | Thursday F2 start time, high word |
| `0x0605` | 1541 | <a id="reg-1541"></a>`F3_Thursday_p3` | R/W | — | 0–4 [²](#range-controller) | Thursday F3 mode |
| `0x0606` | 1542 | <a id="reg-1542"></a>`F3_Thursday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Thursday F3 start time, low word |
| `0x0607` | 1543 | <a id="reg-1543"></a>`F3_Thursday_h3` (High) | R/W | — | — | Thursday F3 start time, high word |
| `0x0608` | 1544 | <a id="reg-1544"></a>`F4_Thursday_p4` | R/W | — | 0–4 [²](#range-controller) | Thursday F4 mode |
| `0x0609` | 1545 | <a id="reg-1545"></a>`F4_Thursday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Thursday F4 start time, low word |
| `0x060A` | 1546 | <a id="reg-1546"></a>`F4_Thursday_h4` (High) | R/W | — | — | Thursday F4 start time, high word |
| `0x060B` | 1547 | <a id="reg-1547"></a>`F1_Friday_p1` | R/W | — | 0–4 [²](#range-controller) | Friday F1 mode |
| `0x060C` | 1548 | <a id="reg-1548"></a>`F1_Friday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Friday F1 start time, low word |
| `0x060D` | 1549 | <a id="reg-1549"></a>`F1_Friday_h1` (High) | R/W | — | — | Friday F1 start time, high word |
| `0x060E` | 1550 | <a id="reg-1550"></a>`F2_Friday_p2` | R/W | — | 0–4 [²](#range-controller) | Friday F2 mode |
| `0x060F` | 1551 | <a id="reg-1551"></a>`F2_Friday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Friday F2 start time, low word |
| `0x0610` | 1552 | <a id="reg-1552"></a>`F2_Friday_h2` (High) | R/W | — | — | Friday F2 start time, high word |
| `0x0611` | 1553 | <a id="reg-1553"></a>`F3_Friday_p3` | R/W | — | 0–4 [²](#range-controller) | Friday F3 mode |
| `0x0612` | 1554 | <a id="reg-1554"></a>`F3_Friday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Friday F3 start time, low word |
| `0x0613` | 1555 | <a id="reg-1555"></a>`F3_Friday_h3` (High) | R/W | — | — | Friday F3 start time, high word |
| `0x0614` | 1556 | <a id="reg-1556"></a>`F4_Friday_p4` | R/W | — | 0–4 [²](#range-controller) | Friday F4 mode |
| `0x0615` | 1557 | <a id="reg-1557"></a>`F4_Friday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Friday F4 start time, low word |
| `0x0616` | 1558 | <a id="reg-1558"></a>`F4_Friday_h4` (High) | R/W | — | — | Friday F4 start time, high word |
| `0x0617` | 1559 | <a id="reg-1559"></a>`F1_Saturday_p1` | R/W | — | 0–4 [²](#range-controller) | Saturday F1 mode |
| `0x0618` | 1560 | <a id="reg-1560"></a>`F1_Saturday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Saturday F1 start time, low word |
| `0x0619` | 1561 | <a id="reg-1561"></a>`F1_Saturday_h1` (High) | R/W | — | — | Saturday F1 start time, high word |
| `0x061A` | 1562 | <a id="reg-1562"></a>`F2_Saturday_p2` | R/W | — | 0–4 [²](#range-controller) | Saturday F2 mode |
| `0x061B` | 1563 | <a id="reg-1563"></a>`F2_Saturday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Saturday F2 start time, low word |
| `0x061C` | 1564 | <a id="reg-1564"></a>`F2_Saturday_h2` (High) | R/W | — | — | Saturday F2 start time, high word |
| `0x061D` | 1565 | <a id="reg-1565"></a>`F3_Saturday_p3` | R/W | — | 0–4 [²](#range-controller) | Saturday F3 mode |
| `0x061E` | 1566 | <a id="reg-1566"></a>`F3_Saturday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Saturday F3 start time, low word |
| `0x061F` | 1567 | <a id="reg-1567"></a>`F3_Saturday_h3` (High) | R/W | — | — | Saturday F3 start time, high word |
| `0x0620` | 1568 | <a id="reg-1568"></a>`F4_Saturday_p4` | R/W | — | 0–4 [²](#range-controller) | Saturday F4 mode |
| `0x0621` | 1569 | <a id="reg-1569"></a>`F4_Saturday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Saturday F4 start time, low word |
| `0x0622` | 1570 | <a id="reg-1570"></a>`F4_Saturday_h4` (High) | R/W | — | — | Saturday F4 start time, high word |
| `0x0623` | 1571 | <a id="reg-1571"></a>`F1_Sunday_p1` | R/W | — | 0–4 [²](#range-controller) | Sunday F1 mode |
| `0x0624` | 1572 | <a id="reg-1572"></a>`F1_Sunday_h1` (Low) | R/W | — | 0:00:00–23:59:59 | Sunday F1 start time, low word |
| `0x0625` | 1573 | <a id="reg-1573"></a>`F1_Sunday_h1` (High) | R/W | — | — | Sunday F1 start time, high word |
| `0x0626` | 1574 | <a id="reg-1574"></a>`F2_Sunday_p2` | R/W | — | 0–4 [²](#range-controller) | Sunday F2 mode |
| `0x0627` | 1575 | <a id="reg-1575"></a>`F2_Sunday_h2` (Low) | R/W | — | 0:00:00–23:59:59 | Sunday F2 start time, low word |
| `0x0628` | 1576 | <a id="reg-1576"></a>`F2_Sunday_h2` (High) | R/W | — | — | Sunday F2 start time, high word |
| `0x0629` | 1577 | <a id="reg-1577"></a>`F3_Sunday_p3` | R/W | — | 0–4 [²](#range-controller) | Sunday F3 mode |
| `0x062A` | 1578 | <a id="reg-1578"></a>`F3_Sunday_h3` (Low) | R/W | — | 0:00:00–23:59:59 | Sunday F3 start time, low word |
| `0x062B` | 1579 | <a id="reg-1579"></a>`F3_Sunday_h3` (High) | R/W | — | — | Sunday F3 start time, high word |
| `0x062C` | 1580 | <a id="reg-1580"></a>`F4_Sunday_p4` | R/W | — | 0–4 [²](#range-controller) | Sunday F4 mode |
| `0x062D` | 1581 | <a id="reg-1581"></a>`F4_Sunday_h4` (Low) | R/W | — | 0:00:00–23:59:59 | Sunday F4 start time, low word |
| `0x062E` | 1582 | <a id="reg-1582"></a>`F4_Sunday_h4` (High) | R/W | — | — | Sunday F4 start time, high word |

### 5.8 Display, language and user password

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x063E` | 1598 | <a id="reg-1598"></a><a id="bkm"></a>`BKM_EvjBacklightMode` | R/W | — | 0–3 [²](#range-controller) | Backlight of an Evj or Epj display: `0` off, `1` on, `2` timed by [BKT_EvjBacklightTimeout](#bkt) [HB 5.3]. For the CNU2 see [PH31_EpjGraphBacklightMode](#ph31) |
| `0x063F` | 1599 | <a id="reg-1599"></a><a id="bku"></a>`BKU_EvjBacklightPerc` | R/W | — | 0–100 % [²](#range-controller) | Backlight brightness of an Evj or Epj display |
| `0x0640` | 1600 | <a id="reg-1600"></a><a id="bkt"></a>`BKT_EvjBacklightTimeout` | R/W | — | 0–241 [²](#range-controller) | Time until the backlight of an Evj or Epj display goes off, in seconds [HB 5.3] |
| `0x0767` | 1895 | <a id="reg-1895"></a><a id="lng"></a>`LNG_Language` | R/W | — | 0–2 [²](#range-controller) | Display language: `0=English`, `1=Italiano`, `2=Spanish` |
| `0x0641` | 1601 | <a id="reg-1601"></a><a id="psd1"></a>`PSd1_UserPassword` | R/W | — | −999…9999 [²](#range-controller) | User password |

## 6. Maintenance menu (level 2)

Level 2, password `1` ([PSd2_MaintainPassword](#psd2)). The hour counters, the manual settings
(the display's supply-fan speed [PM20_SupplyFan_Manual](#pm20), the forced compressor [PM21_Enable_CmpManual](#pm21)) and the probe calibration. The manual lists every hour counter
([PM00_Limit_FansHours](#pm00)–[PM04_Cmp_Hours](#pm04)) as a 32-bit value in two words with the unit "hours ×10"; on
the reference unit the low word holds whole hours and the high words read 0, as they must
below 65536 h. The range is the manual's 9999.0 in whole hours; the integration uses only
the low word, so up to 65535 h
([UNIT_EVIDENCE T29](UNIT_EVIDENCE.md#t29)).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0642` | 1602 | <a id="pm00"></a><a id="reg-1602"></a>`PM00_Limit_FansHours (Low)` | R/W | ×1 | 0…99990 h [²](#range-controller) | Fan hours alarm limit (the display shows ÷ 10): at this many hours in [PM01_SupplyFan_Hours](#pm01) the filter alarm AL22 comes [MB p.9] |
| `0x0643` | 1603 | <a id="reg-1603"></a>`PM00_Limit_FansHours (High)` | R/W | — | — | High word of [PM00_Limit_FansHours](#pm00) |
| `0x0644` | 1604 | <a id="pm01"></a><a id="reg-1604"></a>`PM01_SupplyFan_Hours (Low)` | R/W | ×1 | 0…99990 h [²](#range-controller) | Supply fan hours (0 resets AL22): running-hours counter; write 0 to reset the filter alarm |
| `0x0645` | 1605 | <a id="reg-1605"></a>`PM01_SupplyFan_Hours (High)` | R/W | — | — | High word of [PM01_SupplyFan_Hours](#pm01) |
| `0x064A` | 1610 | <a id="pm04"></a><a id="reg-1610"></a>`PM04_Cmp_Hours (Low)` | R/W | ×1 | 0…99990 h [²](#range-controller) | Compressor hours |
| `0x064B` | 1611 | <a id="reg-1611"></a>`PM04_Cmp_Hours (High)` | R/W | — | — | High word of [PM04_Cmp_Hours](#pm04) |
| `0x064C` | 1612 | <a id="reg-1612"></a><a id="pm90"></a>`PM90_LastMaintainDate (Low)` | R/W | — | 01.01.2008 00:00:01 … 19.01.2068 03:14:07 | Last maintenance date, low word of a 32-bit value |
| `0x064D` | 1613 | <a id="reg-1613"></a>`PM90_LastMaintainDate (High)` | R/W | — | — | Last maintenance date, high word |
| `0x064E` | 1614 | <a id="reg-1614"></a><a id="pm20"></a>`PM20_SupplyFan_Manual` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Supply-fan manual setpoint of the **display**. Listed R/W in the raw parameter table [MB p.18], defined "via Display (read only)" in the handbook (PM20, §5.3); the unit sets it itself, a written value does not hold, one outside the band answers exception 04 ([UNIT_BEHAVIOUR §6.1](UNIT_BEHAVIOUR.md#61-fan); evidence [T22, T23, T27, T28](UNIT_EVIDENCE.md#2-test-log)). Not a fan-speed command |
| `0x064F` | 1615 | <a id="pm21"></a><a id="reg-1615"></a>`PM21_Enable_CmpManual` | R/W | ×1 | 0…1 [²](#range-controller) | Compressor forced: `1` forces the compressor to run [HB 5.3] |
| `0x0650` | 1616 | <a id="reg-1616"></a><a id="pm80"></a>`PM80_Calibration_ReturnRoomProbe` | R/W | ×0.1 | -10…10 °C [²](#range-controller) | Room temperature probe offset: corrects the reading of [AI_TreturnRoom](#reg-499) |
| `0x0652` | 1618 | <a id="reg-1618"></a><a id="pm82"></a>`PM82_Calibration_WaterProbe` | R/W | ×0.1 | -10…10 °C [²](#range-controller) | Water temperature probe offset: corrects the reading of [AI_Twater](#reg-501) |
| `0x0656` | 1622 | <a id="reg-1622"></a><a id="pm86"></a>`PM86_Calibration_HreturnRoomProbe` | R/W | ×1 | -10…10 % [²](#range-controller) | Room humidity probe offset: corrects the reading of [AI_HretRoom](#reg-505) |
| `0x0658` | 1624 | <a id="reg-1624"></a><a id="pm88"></a>`PM88_Calibration_RemoteFansProbe` | R/W | ×0.01 | -10…10 % [²](#range-controller) | Fan potentiometer offset (calibration): corrects the reading of [AI_RemoteSupply](#reg-507) |
| `0x065A` | 1626 | <a id="reg-1626"></a><a id="psd2"></a>`PSd2_MaintainPassword` | R/W | — | −999…9999 [²](#range-controller) | Maintenance password |
| `0x0749` | 1865 | <a id="reg-1865"></a><a id="pm92"></a>`PM92_Calibration_EvaporationProbe` | R/W | ×0.1 | -10…10 °C [²](#range-controller) | Evaporator probe offset: corrects the reading of [AI_Tevaporation](#reg-511) |

## 7. Installer menu (level 3)

Level 3, password `2` ([PSd3_InstallerPassword](#psd3)). Groups in the handbook's order. How the
settings behave in operation is in [UNIT_BEHAVIOUR](UNIT_BEHAVIOUR.md); the
parameters' defaults and what the tested unit was delivered with are in
[UNIT_EVIDENCE §6](UNIT_EVIDENCE.md#6-factory-values-of-unit-u1).

### 7.1 Control (PC)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x065F` | 1631 | <a id="pc05"></a><a id="reg-1631"></a>`PC05_ChangeMode_Type` | R/W | ×1 | 0…2 [²](#range-controller) | Season change (0 manual, 1 manual+auto, 2 auto): who changes between summer and winter |
| `0x0660` | 1632 | <a id="pc06"></a><a id="reg-1632"></a>`PC06_ChangeoverProbe` | R/W | ×1 | 0…1 [²](#range-controller) | Auto season probe (0 water, 1 room): which temperature decides an automatic season change |
| `0x0661` | 1633 | <a id="pc07"></a><a id="reg-1633"></a>`PC07_SummerCommutationWater` | R/W | ×0.1 | 0…70 °C [²](#range-controller) | Max water temperature for dehumidify / summer integration. Above it AL03 blocks both; dehumidifying only while [PU03_EnableDehumHighTemp](#pu03) = 0 [MB p.7, p.12] |
| `0x0662` | 1634 | <a id="pc08"></a><a id="reg-1634"></a>`PC08_WinterCommutationWater` | R/W | ×0.1 | 0…70 °C [²](#range-controller) | Min water temperature for winter integration (below it AL04 blocks heating) |
| `0x0663` | 1635 | <a id="pc09"></a><a id="reg-1635"></a>`PC09_SummerCommutationAir` | R/W | ×0.1 | 0…70 °C [²](#range-controller) | Auto summer above room temperature: above this room temperature the unit changes to summer by itself, if [PC05_ChangeMode_Type](#pc05) = 2 and [PC06_ChangeoverProbe](#pc06) = 1 [HB 5.3] |
| `0x0664` | 1636 | <a id="pc10"></a><a id="reg-1636"></a>`PC10_WinterCommutationAir` | R/W | ×0.1 | 0…70 °C [²](#range-controller) | Auto winter below room temperature: below this room temperature the unit changes to winter by itself, if [PC05_ChangeMode_Type](#pc05) = 2 and [PC06_ChangeoverProbe](#pc06) = 1 [HB 5.3] |
| `0x0756` | 1878 | <a id="reg-1878"></a><a id="pc11"></a>`PC11_PriorityChangeMode_Display` | R/W | — | — | Who may change the season when a display is connected: `0=Display`, `1=DI/Digital-IN`. |
| `0x0766` | 1894 | <a id="reg-1894"></a><a id="pc12"></a>`PC12_Enable_OnOFF_by_INT_DEU` | R/W | — | — | `1` = a DEU/INT request on the **digital inputs** starts the unit even with the OFF/OFF contact open. |

### 7.2 Fans (PF)

Fan-speed registers are percentages with two implied decimals (write `4000`
for 40 %). Min/Max apply to the modulation band used in each mode. The live
fan registers (output, status, requests) are in [§5.3](#53-fan-compressor-dampers-and-valves).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0666` | 1638 | <a id="reg-1638"></a><a id="pf01"></a>`PF01_MinTimeOnFan` | R/W | — | 0-999 s [²](#range-controller) | Minimum fan run time: once started, the fan stays on this long even if the request ends earlier [HB 6.2]. |
| `0x0668` | 1640 | <a id="reg-1640"></a><a id="pf03"></a>`PF03_MinTimePostFan` | R/W | — | 0-999 s [²](#range-controller) | Fan run-on after the compressor stops (`0` disables it). The fan also keeps running until the external water valve is closed ([Pb01_DelayOff_WaterValve](#pb01)) [HB 6.2]. |
| `0x066C` | 1644 | <a id="reg-1644"></a><a id="pf07"></a>`PF07_MinSpeedSupplyFan_VMC` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Supply-fan min speed in VMC (ventilation-only) mode. Also at most [PF08_MaxSpeedSupplyFan_VMC](#pf08) [HB 5.3] |
| `0x066D` | 1645 | <a id="pf08"></a><a id="reg-1645"></a>`PF08_MaxSpeedSupplyFan_VMC` | R/W | ×0.01 | 0…100 % [²](#range-controller) | Supply fan max speed (VMC): in ventilation-only mode. Also at least [PF07_MinSpeedSupplyFan_VMC](#pf07) [HB 5.3] |
| `0x066E` | 1646 | <a id="reg-1646"></a><a id="pf09"></a>`PF09_MaxSpeedFan_Integ` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Default 85.00 %. Supply-fan max speed in integration (cooling in summer, heating in winter). Also at least [PF27_MinSpeedFan_Integ](#pf27) [HB 5.3] |
| `0x066F` | 1647 | <a id="reg-1647"></a><a id="pf10"></a>`PF10_MaxSpeedFan_Dehum` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Default 85.00 %. Supply-fan max speed in dehumidify. Also at least [PF28_MinSpeedFan_Dehum](#pf28) [HB 5.3] |
| `0x0670` | 1648 | <a id="pf11"></a><a id="reg-1648"></a>`PF11_IncDecStepFans` | R/W | ×1 | 1…100 % [²](#range-controller) | Fan speed step: how much the speed changes at a time, by the room temperature during integration or by the display's keys [HB 5.3, 6.2] |
| `0x0671` | 1649 | <a id="pf12"></a><a id="reg-1649"></a>`PF12_DeadZone_Integration` | R/W | ×0.1 | 0…20 °C [²](#range-controller) | Room temperature dead band: integration starts and stops at this distance from the setpoint ([UNIT_BEHAVIOUR §4.3](UNIT_BEHAVIOUR.md#43-requests-deu-and-int)) |
| `0x0672` | 1650 | <a id="pf13"></a><a id="reg-1650"></a>`PF13_TimeDZ_Integration` | R/W | ×1 | 1…100 s [²](#range-controller) | Fan speed step interval (integration): the room temperature changes the fan speed by one step ([PF11_IncDecStepFans](#pf11)) each time this has passed [HB 5.3] |
| `0x067C` | 1660 | <a id="pf23"></a><a id="reg-1660"></a>`PF23_SupplyFan_ForcedByDI` | R/W | ×0.01 | 0…100 % [²](#range-controller) | Supply fan speed forced by DI: the speed while a digital input forces the fan (input function 19 or 20, [§8.2](#82-analog-inputs-ha)) |
| `0x0665` | 1637 | <a id="pf26"></a><a id="reg-1637"></a>`PF26_SupplyFan_PostSpeed` | R/W | ×0.01 | 0…100 % [²](#range-controller) | Supply fan post-run speed: while the fan runs on after a request ([PF03_MinTimePostFan](#pf03)). Also between [PF07_MinSpeedSupplyFan_VMC](#pf07) and [PF08_MaxSpeedSupplyFan_VMC](#pf08) [HB 5.3] |
| `0x073C` | 1852 | <a id="reg-1852"></a><a id="pf27"></a>`PF27_MinSpeedFan_Integ` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Default 50.00 %. Supply-fan min speed in integration (cooling in summer, heating in winter). Also at most [PF09_MaxSpeedFan_Integ](#pf09) [HB 5.3] |
| `0x073D` | 1853 | <a id="reg-1853"></a><a id="pf28"></a>`PF28_MinSpeedFan_Dehum` | R/W | ×0.01 | 0–100 % [²](#range-controller) | Default 50.00 %. Supply-fan min speed in dehumidify. Also at most [PF10_MaxSpeedFan_Dehum](#pf10) [HB 5.3] |
| `0x0740` | 1856 | <a id="pf31"></a><a id="reg-1856"></a>`PF31_IntegrationType` | R/W | ×1 | 0…2 [²](#range-controller) | Integration fan control (0 temperature, 1 max of manual/remote, 2 max of all): what sets the fan speed during integration. `0`: the room temperature; `1`: the higher of display and potentiometer; `2`: the highest of all three [HB 5.3] |

> The Modbus table does not state the [PF01_MinTimeOnFan](#pf01)/[PF03_MinTimePostFan](#pf03) unit. Seconds: with
> [PF03](#pf03) = 30 the fan ran on for under a minute on the reference unit
> ([UNIT_EVIDENCE T19](UNIT_EVIDENCE.md#t19)).

**How the bands apply.** The min/max pairs are per-mode bands; the handbook
scales display and 0–10 V requests linearly into the active band (§6.2). A unit
with neither runs at the band minimum; there, a minimum raised during a run
raises [SupplyFan_ManualRequest](#reg-1114)/[PM20_SupplyFan_Manual](#pm20), a lowered one leaves them
([UNIT_EVIDENCE T24–T26](UNIT_EVIDENCE.md#t24)). No register takes a fan-speed request from the BMS;
the band registers are the only fan-speed registers the Modbus manual's fan
chapter lists as writable [MB p.7]. Other writable fan setpoints, each tied to
a condition: [FSC_SupplyFan_Comfort](#fsc)/[FSE_SupplyFan_Economy](#fse)/[FSN_SupplyFan_Night](#fsn) (time bands, need time programs
[PH03_Enable_Scheduler](#ph03)) [MB p.18], [PF23_SupplyFan_ForcedByDI](#pf23) (forced by a digital input with input
function 19 or 20) [MB p.20], [PF26_SupplyFan_PostSpeed](#pf26) (run-on). Behaviour:
[UNIT_BEHAVIOUR §6.1](UNIT_BEHAVIOUR.md#61-fan).

### 7.3 Compressor (PE)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x067F` | 1663 | <a id="pe01"></a><a id="reg-1663"></a>`PE01_TminOffCmp` | R/W | ×1 | 0…999 s [²](#range-controller) | Compressor minimum off time: after a stop the compressor stays off at least this long [HB 6.3] |
| `0x0680` | 1664 | <a id="pe02"></a><a id="reg-1664"></a>`PE02_TminOnCmp` | R/W | ×1 | 0…999 s [²](#range-controller) | Compressor minimum on time: once started, the compressor runs at least this long [HB 6.3] |
| `0x0681` | 1665 | <a id="pe03"></a><a id="reg-1665"></a>`PE03_TonOnCmp` | R/W | ×1 | 0…999 s [²](#range-controller) | Minimum time between compressor starts, from one start to the next [HB 6.3] |
| `0x0682` | 1666 | <a id="pe04"></a><a id="reg-1666"></a>`PE04_TminFanCmp` | R/W | ×1 | 0…999 s [²](#range-controller) | Delay fan start to compressor start, when dehumidifying [HB 6.3] |
| `0x0683` | 1667 | <a id="pe05"></a><a id="reg-1667"></a>`PE05_Enable_SecuBypass` | R/W | ×1 | 0…1 [²](#range-controller) | Compressor safety-time bypass: `1` ignores the protection times [PE01_TminOffCmp](#pe01) to [PE04_TminFanCmp](#pe04) [HB 5.3, 6.3] |
| `0x0684` | 1668 | <a id="pe06"></a><a id="reg-1668"></a>`PE06_CmpMod_MinPerc` | R/W | ×0.01 | 20…40 % [¹](#range-hrds); controller 0…100 % | Compressor min output (dehumidify). Also at most [PE07_CmpMod_MaxPerc](#pe07) [HB 5.3] |
| `0x0685` | 1669 | <a id="pe07"></a><a id="reg-1669"></a>`PE07_CmpMod_MaxPerc` | R/W | ×0.01 | 46…69.5 % [¹](#range-hrds); controller 0…100 % | Compressor max output (dehumidify). Also at least [PE06_CmpMod_MinPerc](#pe06) [HB 5.3] |
| `0x0686` | 1670 | <a id="pe08"></a><a id="reg-1670"></a>`PE08_PercIncDec_CmpMod` | R/W | ×0.01 | 1…100 % [²](#range-controller) | Compressor output step: how much the output changes at a time to hold [PU11_Evaporation_Setpoint](#pu11) [HB 6.3] |
| `0x0687` | 1671 | <a id="pe09"></a><a id="reg-1671"></a>`PE09_TimeIncDec_CmpMod` | R/W | ×1 | 1…100 s [²](#range-controller) | Compressor output step interval: the output changes by one step ([PE08_PercIncDec_CmpMod](#pe08)) each time this has passed [HB 6.3] |
| `0x073B` | 1851 | <a id="pe21"></a><a id="reg-1851"></a>`PE21_MinPerc_CmpIntegration` | R/W | ×0.01 | 20…40 % [¹](#range-hrds); controller 0…100 % | Compressor min output (integration). Also at most [PE22_MaxPerc_CmpIntegration](#pe22) [HB 5.3] |
| `0x074F` | 1871 | <a id="pe22"></a><a id="reg-1871"></a>`PE22_MaxPerc_CmpIntegration` | R/W | ×0.01 | 46…69.5 % [¹](#range-hrds); controller 0…100 % | Compressor max output (integration). Also at least [PE21_MinPerc_CmpIntegration](#pe21) [HB 5.3] |
| `0x0757` | 1879 | <a id="pe24"></a><a id="reg-1879"></a>`PE24_RampSpeed_RPS` | R/W | ×0.1 | 0…20 rps [²](#range-controller) | Compressor speed ramp: how fast the speed rises and falls in normal operation [HB 6.3] |
| `0x0758` | 1880 | <a id="pe25"></a><a id="reg-1880"></a>`PE25_RampSpeedAlarmOFF_RPS` | R/W | ×0.1 | 0…20 rps [²](#range-controller) | Compressor ramp-down on alarm or off: how fast the compressor slows down when a blocking alarm or OFF stops it [HB 6.3] |
| `0x0759` | 1881 | <a id="pe26"></a><a id="reg-1881"></a>`PE26_RampSpeedMinStep_RPS` | R/W | ×0.1 | 0…20 rps [²](#range-controller) | Ramp to and from minimum step: how fast the compressor goes between standstill and its minimum speed [HB 6.3] |
| `0x075A` | 1882 | <a id="pe27"></a><a id="reg-1882"></a>`PE27_MaxRPS_Cmp` | R/W | ×1 | 115 rps, fixed [¹](#range-hrds); controller 0…200 rps | Compressor max speed, the speed 100 % output stands for; never change it |
| `0x075B` | 1883 | <a id="pe28"></a><a id="reg-1883"></a>`PE28_Frequency_Level1` | R/W | ×1 | 52 rps, fixed [¹](#range-hrds); controller 0…200 rps | Compressor step 1 speed: the speed at every start, held for [PE30_Time_Level1](#pe30) [HB 6.3]; never change it |
| `0x075C` | 1884 | <a id="reg-1884"></a><a id="pe29"></a>`PE29_Frequency_Level2` | R/W | ×1 | 80 rps, fixed [¹](#range-hrds); controller 0…200 rps | Compressor step 2 speed; step 2 is not used on the HRDS+ [V#200]. 80 rps is also the most the compressor's data sheet allows ([UNIT_BEHAVIOUR §6.3](UNIT_BEHAVIOUR.md#63-compressor)); never change it |
| `0x075D` | 1885 | <a id="pe30"></a><a id="reg-1885"></a>`PE30_Time_Level1` | R/W | ×1 | 0…255 s [²](#range-controller) | Minimum time at step 1: how long the compressor is held at [PE28_Frequency_Level1](#pe28) at a start, and when it rises past that speed [HB 6.3] |
| `0x075F` | 1887 | <a id="pe32"></a><a id="reg-1887"></a>`PE32_MaxTime_UnderLevel1` | R/W | ×1 | 0…255 min [²](#range-controller) | Maximum time below step 1: after this long below [PE28_Frequency_Level1](#pe28) the compressor stops and restarts after its protection times, so that its oil returns [HB 6.3] |
| `0x0760` | 1888 | <a id="pe33"></a><a id="reg-1888"></a>`PE33_EnableRPSControl` | R/W | ×1 | 0…1 [²](#range-controller) | Compressor speed (rps) control: `1` switches on the three speed ramps [PE24_RampSpeed_RPS](#pe24) to [PE26_RampSpeedMinStep_RPS](#pe26) [HB 6.3] |

### 7.4 Water valves (Pb)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0693` | 1683 | <a id="pb01"></a><a id="reg-1683"></a>`Pb01_DelayOff_WaterValve` | R/W | ×1 | 0…999 s [²](#range-controller) | Water valve close delay: the valve stays open this long after the last request, so that water flows while the compressor stops [HB 6.4] |
| `0x0694` | 1684 | <a id="pb02"></a><a id="reg-1684"></a>`Pb02_ActiveTime_SniffingValve` | R/W | ×1 | 1…999 s [²](#range-controller) | Valve sniffing active time (temperature alarm): after AL03 or AL04 the valve opens this long to check the water again [HB 6.4] |
| `0x0695` | 1685 | <a id="pb03"></a><a id="reg-1685"></a>`Pb03_WaitTime_SniffingValve` | R/W | ×1 | 1…99 min [²](#range-controller) | Valve sniffing wait time (temperature alarm): after AL03 or AL04 the valve stays closed this long between two checks [HB 6.4] |
| `0x0739` | 1849 | <a id="pb07"></a><a id="reg-1849"></a>`Pb07_ActiveTime_SniffingWaterValve` | R/W | ×1 | 1…999 s [²](#range-controller) | Anti-stagnation valve active time: the valve opens this long so that the water does not stand still [HB 6.4] |
| `0x073A` | 1850 | <a id="pb08"></a><a id="reg-1850"></a>`Pb08_WaitTime_SniffingWaterValve` | R/W | ×1 | 1…99 min [²](#range-controller) | Anti-stagnation valve wait time: the valve stays closed this long between two such openings [HB 6.4] |

### 7.5 Dehumidification (PU)

What these mean for an external controller (minimum run times, [PU13_MinTRoom_disableDEU](#pu13)
vetoing a dehumidify request, [PU07_Dehumidity_Diff](#pu07) as the unit's own hysteresis):
[UNIT_BEHAVIOUR §4.3](UNIT_BEHAVIOUR.md#43-requests-deu-and-int). The
humidity setpoint [PU01_Humidity_Setpoint](#pu01) is in [§5.2](#52-setpoints).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0699` | 1689 | <a id="reg-1689"></a><a id="pu02"></a>`PU02_EnableWinterDehum` | R/W | — | — | Whether the unit dehumidifies in winter: `0=No`, `1=With water`, `2=Without water`. 2 does not work on the HRDS+; 1 is forbidden on brine ([UNIT_BEHAVIOUR §3.7](UNIT_BEHAVIOUR.md#37-dehumidify-in-winter)) |
| `0x069A` | 1690 | <a id="pu03"></a><a id="reg-1690"></a>`PU03_EnableDehumHighTemp` | R/W | ×1 | 0…1 [²](#range-controller) | Dehumidify during high-temperature alarm: `1` keeps dehumidifying although AL03 is active (water above [PC07_SummerCommutationWater](#pc07)) [HB 7.3] |
| `0x069C` | 1692 | <a id="reg-1692"></a><a id="pu05"></a>`PU05_ForceDehumInCooling` | R/W | — | — | Force dehumidify when cooling requested: `1` lets an integration request in summer also start the compressor; with `0` it does not ask for dehumidifying [HB 6.3] |
| `0x069E` | 1694 | <a id="reg-1694"></a><a id="pu07"></a>`PU07_Dehumidity_Diff` | R/W | — | 0-100 %RH [²](#range-controller) | Hysteresis of the unit's own dehumidifying: the automatic DEU request comes on above [PU01_Humidity_Setpoint](#pu01) + PU07 and goes off below [PU01](#pu01). |
| `0x069F` | 1695 | <a id="pu08"></a><a id="reg-1695"></a>`PU08_SetpointOnlyWaterDehum` | R/W | ×0.1 | 0…30 °C [²](#range-controller) | Cold-water-only dehumidify below water temperature: in summer, with colder water, the compressor stays off and the water alone dries the air [HB 6.3] |
| `0x06A0` | 1696 | <a id="pu09"></a><a id="reg-1696"></a>`PU09_EnableCmpSecondStep` | R/W | ×1 | 0…1 [²](#range-controller) | Compressor as second step: when cold water alone dries ([PU08_SetpointOnlyWaterDehum](#pu08)), `1` adds the compressor after [PU10_DehumOutBandTime](#pu10) if the request is still on [HB 6.3] |
| `0x06A1` | 1697 | <a id="pu10"></a><a id="reg-1697"></a>`PU10_DehumOutBandTime` | R/W | ×1 | 0…240 min [²](#range-controller) | Delay before compressor second step: how long cold water dries alone before the compressor joins, if [PU09_EnableCmpSecondStep](#pu09) = 1 [HB 6.3] |
| `0x0751` | 1873 | <a id="pu11"></a><a id="reg-1873"></a>`PU11_Evaporation_Setpoint` | R/W | ×0.1 | 5…12 °C [¹](#range-hrds); controller 0…68 °C | Evaporator temperature setpoint: the unit modulates the compressor to hold it [HB 6.3]. The 68 is probably °F (20 °C) [INFERRED] |
| `0x0752` | 1874 | <a id="pu12"></a><a id="reg-1874"></a>`PU12_Evaporation_DeadZone` | R/W | ×0.1 | 0.1…10 °C [²](#range-controller) | Evaporator dead band. The handbook and the Modbus manual print 18.0, a °F value [INFERRED from [PA17_Diff_TemperatureAlarm](#pa17) and [PA44_Diff_AntifFreeze](#pa44), where the handbook has 10.0] |
| `0x0761` | 1889 | <a id="reg-1889"></a><a id="pu13"></a>`PU13_MinTRoom_disableDEU` | R/W | ×0.1 | 0–30.0 °C [²](#range-controller) | Room temperature below which the unit does not dehumidify and the compressor does not start [HB 6.3]. |
| `0x0762` | 1890 | <a id="reg-1890"></a><a id="pu14"></a>`PU14_TRoomDIFF_enableDEU` | R/W | ×0.1 | 0.1–20.0 °C [²](#range-controller) | How far above [PU13_MinTRoom_disableDEU](#pu13) the room must be before the unit dehumidifies again. |

### 7.6 Dampers (PS)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06A2` | 1698 | <a id="reg-1698"></a><a id="ps01"></a>`PS01_PreStartTime_RecircDamper` | R/W | ×1 | 0…9999 s [²](#range-controller) | Damper pre-start time before the fan starts (handbook default 20; a real unit read 90). |

### 7.7 Heat recovery (Pr)

The HRDS+ has no heat exchanger: [Pr01_SetpointDiff_Recover](MODBUS_REGISTERS_UNUSED.md#pr01) to [Pr10_PwmDefrost_RotaryHE](MODBUS_REGISTERS_UNUSED.md#pr10) are in
[`MODBUS_REGISTERS_UNUSED.md` §7.7](MODBUS_REGISTERS_UNUSED.md#77-heat-recovery-pr).

### 7.8 Protection and alarm settings (PA)

An alarm can be reported as light or as serious. As shipped, only serious alarms have a
relay: K2 ([HD02_DO2_Allocation](#hd02)) [HB 5.3].

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06B5` | 1717 | <a id="reg-1717"></a><a id="pa01"></a>`PA01_Enable_FansHoursAlarm` | R/W | ×1 | 0…1 [²](#range-controller) | Fan hours alarm: `1` raises AL22 when [PM01_SupplyFan_Hours](#pm01) reaches [PM00_Limit_FansHours](#pm00) [HB 5.3, MB p.9] |
| `0x06B7` | 1719 | <a id="reg-1719"></a><a id="pa03"></a>`PA03_HoursAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Hours alarm relay (0 none, 1 light, 2 serious): which relay the working hours alarm switches |
| `0x06B8` | 1720 | <a id="reg-1720"></a><a id="pa04"></a>`PA04_Delay_ProbeAlarm` | R/W | ×1 | 0…240 s [²](#range-controller) | Probe alarm delay: how long a probe must be faulty before its alarm comes |
| `0x06B9` | 1721 | <a id="reg-1721"></a><a id="pa05"></a>`PA05_ProbeAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Probe alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06C4` | 1732 | <a id="pa16"></a><a id="reg-1732"></a>`PA16_Delay_TemperatureAlarm` | R/W | ×1 | 1…999 s [²](#range-controller) | High/low water temperature alarm delay: how long the water must be too warm (AL03) or too cold (AL04) before the alarm comes [HB 7.4] |
| `0x06C5` | 1733 | <a id="pa17"></a><a id="reg-1733"></a>`PA17_Diff_TemperatureAlarm` | R/W | ×0.1 | 0.1…10 °C [²](#range-controller) | High/low water temperature alarm differential: how far the water must be back inside the limits [PC07_SummerCommutationWater](#pc07) or [PC08_WinterCommutationWater](#pc08) before the alarm ends [MB p.7] |
| `0x06C6` | 1734 | <a id="reg-1734"></a><a id="pa18"></a>`PA18_TempAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | High/low water temperature alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06C7` | 1735 | <a id="pa19"></a><a id="reg-1735"></a>`PA19_Setpoint_HighHumWarning` | R/W | ×1 | 0…100 %RH [²](#range-controller) | High humidity warning setpoint: above it the warning AL02 is triggered. Default 70 %RH. Also at least [PU01_Humidity_Setpoint](#pu01) [HB 5.3] |
| `0x06C8` | 1736 | <a id="reg-1736"></a><a id="pa20"></a>`PA20_Diff_HighHumWarning` | R/W | ×1 | 0…100 % [²](#range-controller) | High humidity warning differential: hysteresis of [PA19_Setpoint_HighHumWarning](#pa19) [HB 5.3] |
| `0x06C9` | 1737 | <a id="pa21"></a><a id="reg-1737"></a>`PA21_OutbandTime_HighHumAlarm` | R/W | ×1 | 0…60 min [²](#range-controller) | High humidity time before alarm: how long the humidity must be too high before AL02 comes [MB p.6] |
| `0x06D2` | 1746 | <a id="pa30"></a><a id="reg-1746"></a>`PA30_BypassTime_LowPressure` | R/W | ×1 | 0…999 s [²](#range-controller) | Low-pressure alarm bypass time: after a compressor start the low-pressure switch is ignored this long ([UNIT_BEHAVIOUR §7](UNIT_BEHAVIOUR.md#7-protections-and-alarms)) |
| `0x06D3` | 1747 | <a id="pa31"></a><a id="reg-1747"></a>`PA31_Delay_LowPressureAlarm` | R/W | ×1 | 0…999 s [²](#range-controller) | Low-pressure alarm delay: how long the low-pressure switch must report before AL11 comes ([UNIT_BEHAVIOUR §7](UNIT_BEHAVIOUR.md#7-protections-and-alarms)) |
| `0x06D4` | 1748 | <a id="pa32"></a><a id="reg-1748"></a>`PA32_NumberEvents_LPalarm` | R/W | ×1 | 0…5 [²](#range-controller) | Low-pressure alarms per hour before manual reset: after this many, AL11 must be reset by hand [MB p.12] |
| `0x06D7` | 1751 | <a id="pa35"></a><a id="reg-1751"></a>`PA35_NumberEvents_HPalarm` | R/W | ×1 | 0…5 [²](#range-controller) | High-pressure alarms per hour before manual reset: after this many, AL12 must be reset by hand [MB p.12] |
| `0x06D8` | 1752 | <a id="reg-1752"></a><a id="pa36"></a>`PA36_PressureAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Pressure alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06DE` | 1758 | <a id="pa42"></a><a id="reg-1758"></a>`PA42_Delay_AntifreezeAlarm` | R/W | ×1 | 0…999 s [²](#range-controller) | Antifreeze alarm delay: how long the water must be below [PA43_Setpoint_AntiFreezeAlarm](#pa43) before AL16 comes ([UNIT_BEHAVIOUR §7](UNIT_BEHAVIOUR.md#7-protections-and-alarms)) |
| `0x06DF` | 1759 | <a id="pa43"></a><a id="reg-1759"></a>`PA43_Setpoint_AntiFreezeAlarm` | R/W | ×0.1 | 0…20 °C [²](#range-controller) | Antifreeze water temperature setpoint: below it AL16 stops the fan [HB 7.3] |
| `0x06E0` | 1760 | <a id="pa44"></a><a id="reg-1760"></a>`PA44_Diff_AntifFreeze` | R/W | ×0.1 | 0.1…10 °C [²](#range-controller) | Antifreeze differential: how far above [PA43_Setpoint_AntiFreezeAlarm](#pa43) the water must be before AL16 ends ([UNIT_BEHAVIOUR §7](UNIT_BEHAVIOUR.md#7-protections-and-alarms)) |
| `0x06E1` | 1761 | <a id="reg-1761"></a><a id="pa45"></a>`PA45_AntiFreezeAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Antifreeze alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06E4` | 1764 | <a id="reg-1764"></a><a id="pa48"></a>`PA48_Delay_GenericWarning` | R/W | ×1 | 0…999 s [²](#range-controller) | Generic warning delay: how long the input must report before AL19 comes |
| `0x06E5` | 1765 | <a id="reg-1765"></a><a id="pa49"></a>`PA49_ResetType_GenericWarning` | R/W | ×1 | 0…1 [²](#range-controller) | Generic warning reset type: whether AL19 ends by itself (`0`) or is reset by hand (`1`) [HB 5.3] |
| `0x06E6` | 1766 | <a id="reg-1766"></a><a id="pa50"></a>`PA50_Delay_GenericAlarm` | R/W | ×1 | 0…999 s [²](#range-controller) | Generic alarm delay: how long the input must report before AL18 comes |
| `0x06E7` | 1767 | <a id="reg-1767"></a><a id="pa51"></a>`PA51_ResetType_GenericAlarm` | R/W | ×1 | 0…1 [²](#range-controller) | Generic alarm reset type: whether AL18 ends by itself (`0`) or is reset by hand (`1`) [HB 5.3] |
| `0x06E8` | 1768 | <a id="reg-1768"></a><a id="pa52"></a>`PA52_Enable_RTCalarm` | R/W | ×1 | 0…1 [²](#range-controller) | Clock (RTC) alarm: `1` raises AL26 when the clock has failed |
| `0x06E9` | 1769 | <a id="reg-1769"></a><a id="pa53"></a>`PA53_ResetType_RTCalarm` | R/W | ×1 | 0…1 [²](#range-controller) | Clock alarm reset type: whether AL26 ends by itself (`0`) or is reset by hand (`1`) [HB 5.3] |
| `0x06EA` | 1770 | <a id="reg-1770"></a><a id="pa54"></a>`PA54_RTCalarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | RTC alarm signal type (0 none, 1 light, 2 serious): which alarm relay AL26 switches |
| `0x06EB` | 1771 | <a id="reg-1771"></a><a id="pa55"></a>`PA55_PhasesSequence_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Phase sequence alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x06EC` | 1772 | <a id="reg-1772"></a><a id="pa56"></a>`PA56_ExpansionAlarm_SignalType` | R/W | ×1 | 0…2 [²](#range-controller) | Expansion alarm relay: which alarm relay it switches, `0` none, `1` light alarm, `2` serious alarm |
| `0x0754` | 1876 | <a id="pa57"></a><a id="reg-1876"></a>`PA57_Type_HighHumidityAlarm` | R/W | ×1 | 0…1 [²](#range-controller) | High humidity alarm type (0 display, 1 blocking): whether AL02 is only shown or switches the unit off [MB p.12] |
| `0x0755` | 1877 | <a id="pa58"></a><a id="reg-1877"></a>`PA58_MaxTime_DehumByDI` | R/W | ×1 | 0…999 min [²](#range-controller) | Max dehumidify time forced by DI; 0 = not monitored [HB 7.4]. A `DEU` contact closed for longer counts as too much humidity, and AL02 comes after [PA21_OutbandTime_HighHumAlarm](#pa21) [MB p.6] |
| `0x0763` | 1891 | <a id="reg-1891"></a><a id="pa59"></a>`PA59_AlarmRelaySigMode` | R/W | ×1 | 0…1 [²](#range-controller) | Alarm relay (0 always, 1 summer only): whether the alarm relays also work in winter |
| `0x0768` | 1896 | <a id="pa60"></a><a id="reg-1896"></a>`PA60_AutoReset_Delay_HighHumidity` | R/W | ×1 | 0…9999 s [²](#range-controller) | Auto-reset delay of high humidity block: how long until a blocking AL02 ([PA57_Type_HighHumidityAlarm](#pa57) = 1) is reset by itself [HB 5.3] |

### 7.9 Other: Modbus link, enables, limits and display (PH)

Changing the Modbus link ([PH11_Modbus_Address](#ph11)–[PH14_Modbus_StopBit](#ph14)) cuts the connection ([§1](#1-transport-and-framing)). The enables
[PH01_Enable_OnOffByKey](#ph01), [PH02_Enable_OnOffByBMS](#ph02), [PH27_Enable_IntegByBMS](#ph27) and [PH28_Enable_DehumByBMS](#ph28) are explained in [§4](#4-setup).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x06F1` | 1777 | <a id="reg-1777"></a><a id="ph01"></a>`PH01_Enable_OnOffByKey` (also `Enable_OnOffByDisplay`) | R/W | — | — | Set `0` if no wired display is present. While `1` with no display the unit stays off permanently ([sm_UnitStatus](#reg-1104) = `0`, OFF by display), and an OFF from any source beats a Modbus ON. Factory value is `1`. `0` does not stop a fitted display's automatic requests. See [UNIT_BEHAVIOUR §4.1](UNIT_BEHAVIOUR.md#41-on--off). |
| `0x06F2` | 1778 | <a id="reg-1778"></a><a id="ph02"></a>`PH02_Enable_OnOffByBMS` | R/W | — | — | The permission to switch the unit on and off over Modbus: `0=Disabled,1=Enabled`. The on/off command itself is [Status_OnOff_byBMS](#reg-1105). |
| `0x06F3` | 1779 | <a id="reg-1779"></a><a id="ph03"></a>`PH03_Enable_Scheduler` (also `PH03_EnableTimePrograms`) | R/W | — | — | Time programs: `0=No`, `1=Yes`. They can switch the unit OFF (status `off_by_scheduler`). |
| `0x06F4` | 1780 | <a id="reg-1780"></a><a id="ph04"></a>`PH04_HolidayType` | R/W | ×1 | 0…1 [²](#range-controller) | Unit state on holiday (0 off, 1 on) |
| `0x06F5` | 1781 | <a id="reg-1781"></a><a id="ph05"></a>`PH05_TemperatureUM` | R/W | — | — | Unit of all temperatures: `0=°C`, `1=°F` |
| `0x06F6` | 1782 | <a id="reg-1782"></a><a id="ph06"></a>`PH06_PressureUM` | R/W | ×1 | 0…1 [²](#range-controller) | Pressure unit (0 bar, 1 psi) |
| `0x06F7` | 1783 | <a id="ph07"></a><a id="reg-1783"></a>`PH07_MinValue_SetpointCold` | R/W | ×0.1 | -15…70 °C [²](#range-controller) | Summer setpoint min. Also at most [PH08_MaxValue_SetpointCold](#ph08) [HB 5.3] |
| `0x06F8` | 1784 | <a id="ph08"></a><a id="reg-1784"></a>`PH08_MaxValue_SetpointCold` | R/W | ×0.1 | -15…70 °C [²](#range-controller) | Summer setpoint max. Also at least [PH07_MinValue_SetpointCold](#ph07) [HB 5.3] |
| `0x06F9` | 1785 | <a id="ph09"></a><a id="reg-1785"></a>`PH09_MinValue_SetpointHot` | R/W | ×0.1 | -15…70 °C [²](#range-controller) | Winter setpoint min. Also at most [PH10_MaxValue_SetpointHot](#ph10) [HB 5.3] |
| `0x06FA` | 1786 | <a id="ph10"></a><a id="reg-1786"></a>`PH10_MaxValue_SetpointHot` | R/W | ×0.1 | -15…70 °C [²](#range-controller) | Winter setpoint max (caps the unit's own heating, factory 14 °C): upper limit of [SEtH_WinterSetpoint](#seth). Also at least [PH09_MinValue_SetpointHot](#ph09) [HB 5.3] |
| `0x06ED` | 1773 | <a id="ph11"></a><a id="reg-1773"></a>`PH11_Modbus_Address` | R/W | ×1 | 1…247 [²](#range-controller) | Modbus address |
| `0x06EE` | 1774 | <a id="reg-1774"></a><a id="ph12"></a>`PH12_Modbus_Baud` | R/W | ×1 | 0…7 [²](#range-controller) | Modbus baud rate code, values in [§1](#1-transport-and-framing) |
| `0x06EF` | 1775 | <a id="reg-1775"></a><a id="ph13"></a>`PH13_Modbus_Parity` | R/W | ×1 | 0…2 [²](#range-controller) | Modbus parity code, values in [§1](#1-transport-and-framing) |
| `0x06F0` | 1776 | <a id="reg-1776"></a><a id="ph14"></a>`PH14_Modbus_StopBit` | R/W | ×1 | 0…1 [²](#range-controller) | Modbus stop bits code, values in [§1](#1-transport-and-framing) |
| `0x06FB` | 1787 | <a id="reg-1787"></a><a id="ph15"></a>`PH15_RestoreDefault` | R/W | ×1 | 0…1 [²](#range-controller) | Restore default (restores the factory settings) |
| `0x06FC` | 1788 | <a id="reg-1788"></a><a id="ph16"></a>`PH16_CAN_1st_BaudRate` | R/W | ×1 | 1…4 [²](#range-controller) | CAN baud rate code: `1` 20, `2` 50, `3` 125, `4` 500 kbit/s. The CAN bus connects the CNU2 display [MB p.4, p.23] |
| `0x06FD` | 1789 | <a id="ph17"></a><a id="reg-1789"></a>`PH17_CAN_1st_MyNode` | R/W | ×1 | 1…127 [²](#range-controller) | CAN node: address of the controller on the CAN bus, which connects the CNU2 display [HB 5.3, MB p.4] |
| `0x06FE` | 1790 | <a id="reg-1790"></a><a id="ph18"></a>`PH18_HistoryReset` | R/W | ×1 | 0…1 [²](#range-controller) | History reset (clears the alarm history) |
| `0x06FF` | 1791 | <a id="reg-1791"></a><a id="ph19"></a>`PH19_MinPPM_AirQuality` | R/W | ×1 | 0…9999 [²](#range-controller) | Air quality probe min. The HRDS+ has no air-quality probe; hej.luft uses the value as a size code (16 = HRDS+ 30, 18 = HRDS+ 50) |
| `0x074C` | 1868 | <a id="reg-1868"></a><a id="ph26"></a>`PH26_RefrigerationType` | R/W | ×1 | 0…19 [²](#range-controller) | Refrigerant code: `6` is R410A, the gas of the HRDS+ [HB 5.3] |
| `0x074D` | 1869 | <a id="reg-1869"></a><a id="ph27"></a>`PH27_Enable_IntegByBMS` | R/W | — | — | The permission for the integration (INT) request over Modbus: set `1` to allow it. The request itself is [Status_Integ_byBMS](#reg-1139). |
| `0x074E` | 1870 | <a id="reg-1870"></a><a id="ph28"></a>`PH28_Enable_DehumByBMS` | R/W | — | — | The permission for the dehumidify (DEU) request over Modbus: set `1` to allow it. The request itself is [Status_Dehum_byBMS](#reg-1140). |
| `0x0764` | 1892 | <a id="reg-1892"></a><a id="ph29"></a>`PH29_Min_Humidity_Setpoint` | R/W | ×1 | 0…100 %RH [²](#range-controller) | Lowest humidity setpoint ([PU01_Humidity_Setpoint](#pu01)) the unit accepts, %RH. Also at most [PH30_Max_Humidity_Setpoint](#ph30) [HB 5.3] |
| `0x0765` | 1893 | <a id="reg-1893"></a><a id="ph30"></a>`PH30_Max_Humidity_Setpoint` | R/W | ×1 | 0…100 %RH [²](#range-controller) | Highest humidity setpoint ([PU01_Humidity_Setpoint](#pu01)) the unit accepts, %RH. Also at least [PH29_Min_Humidity_Setpoint](#ph29) [HB 5.3] |
| `0x0772` | 1906 | <a id="reg-1906"></a><a id="ph31"></a>`PH31_EpjGraphBacklightMode` | R/W | ×1 | 1…2 [²](#range-controller) | Epj Graph backlight mode (1 on, 2 timed). Epj Graph is the CNU2 display [HB 5.3] |
| `0x0773` | 1907 | <a id="reg-1907"></a><a id="ph32"></a>`PH32_EpjGraphBacklightTimeout` | R/W | ×1 | 0…240 [²](#range-controller) | Epj Graph backlight timeout: seconds until the backlight of the CNU2 display goes off [HB 5.3] |
| `0x0774` | 1908 | <a id="reg-1908"></a><a id="ph33"></a>`PH33_Enable_EpjGraph_OnOff_LED` | R/W | ×1 | 0…1 [²](#range-controller) | Epj Graph on/off LED: `1` uses the on/off light of the CNU2 display [HB 5.3] |
| `0x0775` | 1909 | <a id="reg-1909"></a><a id="ph34"></a>`PH34_Enable_EpjGraph_Alarm_LED` | R/W | ×1 | 0…1 [²](#range-controller) | Epj Graph alarm LED: `1` uses the alarm light of the CNU2 display [HB 5.3] |
| `0x077A` | 1914 | <a id="reg-1914"></a><a id="ph35"></a>`PH35_Sun_Icon_Mode` | R/W | ×1 | 0…1 [²](#range-controller) | Summer/winter icon (0 sun = summer, 1 sun = winter): what the sun on the display stands for |
| `0x0704` | 1796 | <a id="reg-1796"></a><a id="psd3"></a>`PSd3_InstallerPassword` | R/W | — | −999…9999 [²](#range-controller) | Installer password |
| `0x0753` | 1875 | <a id="reg-1875"></a><a id="psdm"></a>`PSdM_ImportExportPassword` | R/W | — | −999…9999 [²](#range-controller) | Import/export parameters password |

### 7.10 Test mode (PT)

For a technician's service test only: outside test mode these values do nothing. The integration
shows [PT01_Testmode_ability](#pt01) and uses no other, and backup and restore skip them all. The ×1 of [PT02_Discharge_FanSpeed_Test](#pt02), [PT03_Return_FanSpeed_Test](#pt03), [PT04_ExtDamperPerc_Test](#pt04) and
[PT11_Cmp_Perc_Test](#pt11) follows the sources, which print whole numbers. No unit has confirmed it, and none needs to:
**settled, not an open question** ([#140](https://github.com/mikopp/homeassistant-innova-hrds/issues/140), closed as not planned).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0769` | 1897 | <a id="reg-1897"></a><a id="pt01"></a>`PT01_Testmode_ability` | R/W | ×1 | 0…1 [²](#range-controller) | Test mode enabled |
| `0x076A` | 1898 | <a id="reg-1898"></a><a id="pt02"></a>`PT02_Discharge_FanSpeed_Test` | R/W | ×1 | 0…100 % [²](#range-controller) | Supply fan speed in test mode |
| `0x076B` | 1899 | <a id="reg-1899"></a><a id="pt03"></a>`PT03_Return_FanSpeed_Test` | R/W | ×1 | 0…100 % [²](#range-controller) | Return fan speed in test mode |
| `0x076C` | 1900 | <a id="reg-1900"></a><a id="pt04"></a>`PT04_ExtDamperPerc_Test` | R/W | ×1 | 0…100 % [²](#range-controller) | External damper in test mode |
| `0x076D` | 1901 | <a id="reg-1901"></a><a id="pt05"></a>`PT05_RecircDamper_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Recirculation damper relay in test mode |
| `0x076E` | 1902 | <a id="reg-1902"></a><a id="pt06"></a>`PT06_SevAlarm_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Serious alarm relay in test mode |
| `0x076F` | 1903 | <a id="reg-1903"></a><a id="pt07"></a>`PT07_FreeCoolHeat_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Free-cooling/heating bypass relay in test mode |
| `0x0770` | 1904 | <a id="reg-1904"></a><a id="pt08"></a>`PT08_WaterCond_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Water condensation valve relay in test mode |
| `0x0771` | 1905 | <a id="reg-1905"></a><a id="pt09"></a>`PT09_WaterFlow_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Water valve relay in test mode |
| `0x0778` | 1912 | <a id="reg-1912"></a><a id="pt10"></a>`PT10_Cmp_RelayStatus_Test` | R/W | ×1 | 0…1 [²](#range-controller) | Compressor relay in test mode |
| `0x0779` | 1913 | <a id="reg-1913"></a><a id="pt11"></a>`PT11_Cmp_Perc_Test` | R/W | ×1 | 0…100 % [²](#range-controller) | Compressor percentage in test mode |

## 8. Manufacturer menu (level 4)

Level 4, password `10` ([PSd4_CostructorPassword](#psd4)), reachable only while the unit is OFF. The
machine type and options, and the allocation of the controller's inputs and
outputs to functions. The function codes of the inputs are in
[§8.2](#82-analog-inputs-ha), those of the outputs in
[§8.4](#84-analog-outputs-hc) and [§8.5](#85-digital-outputs-hd); the allocation
of the reference unit is in
[UNIT_EVIDENCE §3](UNIT_EVIDENCE.md#3-details-behind-the-log).

### 8.1 Configuration (PG)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0705` | 1797 | <a id="reg-1797"></a><a id="pg01"></a>`PG01_MachineType` | R/W | — | — | Fan arrangement: `0=supply fan only`, `1=supply fan + exhaust fan` (handbook PG01: „Entfeuchter nur mit Zuluftventilator“ / „mit Zuluft- und Abluftventilator“). Always `0` on the HRDS+: the handbook greys out the value `1` [HB 5.3], and hej.luft's files hold `0` ([list](VENDOR_PARAMETERS.md)). No entity. **Not** a flag for the recirculation fan: use [outDO_RecircDamper](#reg-1134) for that ([UNIT_BEHAVIOUR §1.2](UNIT_BEHAVIOUR.md#12-variants)). |
| `0x0706` | 1798 | <a id="reg-1798"></a><a id="pg02"></a>`PG02_EnableIntegration` | R/W | — | — | The integration (INT) function, **cooling in summer and heating in winter**: `0` switches it off in both seasons, `1` allows it ([UNIT_BEHAVIOUR §1.2](UNIT_BEHAVIOUR.md#12-variants)) |
| `0x070A` | 1802 | <a id="reg-1802"></a><a id="psd4"></a>`PSd4_CostructorPassword` | R/W | — | −999…9999 [²](#range-controller) | Manufacturer password |

### 8.2 Analog inputs (HA)

**Probe source: [HA00_TH_Probe_Source](#ha00).** It tells the controller which source
to use for room temperature and humidity (handbook §5.3, §6.7).

| [HA00_TH_Probe_Source](#ha00) value | Meaning | Room T source | Room H source |
|-----------|---------|---------------|---------------|
| `0` | None / external probes | AI2 (M2) if allocated with code 45 | AI3 (M3) if allocated with code 53/54 |
| `1` | CNU display (Evj), T only | CNU built-in NTC | — |
| `2` | CNU display (Evj), T + H | CNU built-in NTC | CNU built-in humidity |
| `3` | EPJ display, T only | EPJ built-in NTC | — |
| `4` | EPJ display, T + H | EPJ built-in NTC | EPJ built-in humidity |
| `5` | CNU2 display (Epj Graph), T only | CNU2 built-in NTC | — (AI3 probe possible) |
| `6` | CNU2 display (Epj Graph), T + H **(factory default)** | CNU2 built-in NTC | CNU2 built-in humidity |

Required pairs (handbook §5.1, §8.1): with CNU2 [PH01_Enable_OnOffByKey](#ph01) = 1, [HA00_TH_Probe_Source](#ha00) = 6; without
CNU2 [PH01](#ph01) = 0, [HA00](#ha00) = 0. A real unit without a display shipped with
[HA00](#ha00) = 2. Which probe sits on which input: [§5.4](#54-sensors-and-probes).

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x070B` | 1803 | <a id="reg-1803"></a><a id="ha00"></a>`T/H Probe Source` (HA00) (here `HA00_TH_Probe_Source`) | R/W | — | — | Source for temp/humidity probes: `0=None`, `6=CNU2 display` (factory default; a unit seen in the field read `2`). Set `0` if no display. With a display, `0` ends its automatic requests, and its room temperature and humidity are lost. All values: §8.2. |
| `0x070C` | 1804 | <a id="ha01"></a><a id="reg-1804"></a>HA01 (here `HA01_AI1_Allocation`) | R/W | ×1 | 0…60 [²](#range-controller) | AI1 allocation (fan potentiometer) |
| `0x070D` | 1805 | <a id="reg-1805"></a><a id="ha02"></a>`HA02_AI2_Allocation` | R/W | — | — | Analog input 2 allocation. `0`=unused, `45`=room temperature probe. A probe code with nothing wired raises AL28. |
| `0x070E` | 1806 | <a id="reg-1806"></a><a id="ha03"></a>`HA03_AI3_Allocation` | R/W | — | — | Analog input 3 allocation. `0`=unused, `53`/`54`=room humidity probe. A probe code with nothing wired raises AL34. |
| `0x070F` | 1807 | <a id="ha04"></a><a id="reg-1807"></a>HA04 (here `HA04_AI4_Allocation`) | R/W | ×1 | 0…52 [²](#range-controller) | AI4 allocation (evaporator temperature) |
| `0x0710` | 1808 | <a id="ha05"></a><a id="reg-1808"></a>HA05 (here `HA05_AI5_Allocation`) | R/W | ×1 | 0…52 [²](#range-controller) | AI5 allocation (water temperature) |
| `0x0711` | 1809 | <a id="ha06"></a><a id="reg-1809"></a>HA06 (here `HA06_AI6_Allocation`) | R/W | ×1 | 0…52 [²](#range-controller) | AI6 allocation (dehumidify request DI) |
| `0x0712` | 1810 | <a id="ha07"></a><a id="reg-1810"></a>HA07 (here `HA07_AI7_Allocation`) | R/W | ×1 | 0…52 [²](#range-controller) | AI7 allocation (integration request DI) |

Functions of the analog and digital inputs [HB 5.3]; NC = normally closed, NO = normally open.
[HA02_AI2_Allocation](#ha02), [HA03_AI3_Allocation](#ha03), [HB03_DI3_Configuration](#hb03) and [HB04_DI4_Configuration](#hb04) use the same codes; the values that
make sense there are in their rows. Each row's range limits which codes it takes.

| [HA01_AI1_Allocation](#ha01), [HA04_AI4_Allocation](#ha04) to [HA07_AI7_Allocation](#ha07), [HB01_DI1_Allocation](#hb01), [HB02_DI2_Allocation](#hb02) value | Meaning |
|---|---|
| `0` | Disabled |
| `1` | Remote ON/OFF NC |
| `2` | Remote ON/OFF NO |
| `3` | Summer/Winter NC |
| `4` | Summer/Winter NO |
| `5` | Dehumidification request NC |
| `6` | Dehumidification request NO |
| `7` | Heat regulation request NC |
| `8` | Heat regulation request NO |
| `9` | Water flow switch NC |
| `10` | Water flow switch NO |
| `11` | Supply air flow switch NC |
| `12` | Supply air flow switch NO |
| `13` | Return air flow switch NC |
| `14` | Return air flow switch NO |
| `15` | Supply filters differential pressure switch NC |
| `16` | Supply filters differential pressure switch NO |
| `17` | Return filters differential pressure switch NC |
| `18` | Return filters differential pressure switch NO |
| `19` | Fans forced by DI NC |
| `20` | Fans forced by DI NO |
| `21` | Supply fan thermal switch NC |
| `22` | Supply fan thermal switch NO |
| `23` | Return fan thermal switch NC |
| `24` | Return fan thermal switch NO |
| `25` | Low pressure NC |
| `26` | Low pressure NO |
| `27` | High pressure NC |
| `28` | High pressure NO |
| `29` | Compressor thermal switch NC |
| `30` | Compressor thermal switch NO |
| `31` | Fire/smoke NC |
| `32` | Fire/smoke NO |
| `33` | Phase sequence NC |
| `34` | Phase sequence NO |
| `35` | Antifreeze NC |
| `36` | Antifreeze NO |
| `37` | Generic alarm NC |
| `38` | Generic alarm NO |
| `39` | Generic warning NC |
| `40` | Generic warning NO |
| `41` | Economy NC |
| `42` | Economy NO |
| `43` | Ventilation only NC |
| `44` | Ventilation only NO |
| `45` | Return/room temperature (AI) or supply fan tachometer (DI) |
| `46` | Outside temperature (AI) or return fan tachometer (DI) |
| `47` | Water temperature |
| `48` | Exhaust temperature |
| `49` | Compressor discharge gas temperature |
| `50` | Temperature Free-Cooling |
| `51` | Compressor defrost temperature |
| `52` | Evaporator temperature |
| `53` | Room humidity 4-20 mA |
| `54` | Room humidity 0-10 V |
| `55` | Air quality 4-20 mA |
| `56` | Air quality 0-10 V |
| `57` | Fan potentiometer 4-20 mA |
| `58` | Fan potentiometer 0-10 V |
| `59` | High pressure 4-20 mA |
| `60` | High pressure 0-5 V |
| `61` | Evaporator pressure 4-20 mA |
| `62` | Evaporator pressure 0-10 V |

### 8.3 Digital inputs (HB)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x071E` | 1822 | <a id="hb01"></a><a id="reg-1822"></a>HB01 (here `HB01_DI1_Allocation`) | R/W | ×1 | 0…46 [²](#range-controller) | DI1 allocation (high pressure) |
| `0x071F` | 1823 | <a id="hb02"></a><a id="reg-1823"></a>HB02 (here `HB02_DI2_Allocation`) | R/W | ×1 | 0…46 [²](#range-controller) | DI2 allocation (low pressure) |
| `0x0720` | 1824 | <a id="reg-1824"></a><a id="hb03"></a>`DI3_Configuration` (HB03) (here `HB03_DI3_Configuration`) | R/W | — | — | Remote ON/OFF contact (OFF/OFF terminals): `0=unused`, `1=normally closed`, `2=normally open`. With the contact open the unit is forced OFF (`off_by_di`). |
| `0x0721` | 1825 | <a id="reg-1825"></a><a id="hb04"></a>`DI4_Configuration`(HB04) (here `HB04_DI4_Configuration`) | R/W | — | — | Season change w/o display: `4=Summer (DI4 N/O)`, `3=Winter (DI4 N/C)`. **Only 3 or 4 are valid — other values raise alarm AL25.** |

### 8.4 Analog outputs (HC)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x0725` | 1829 | <a id="reg-1829"></a><a id="hc01"></a>HC01 (here `HC01_AO1_Allocation`) | R/W | ×1 | 0…7 [²](#range-controller) | AO1 allocation (compressor) |
| `0x0726` | 1830 | <a id="reg-1830"></a><a id="hc02"></a>HC02 (here `HC02_AO2_Allocation`) | R/W | ×1 | 0…7 [²](#range-controller) | AO2 allocation. Free as shipped (0). It takes a function of the controller, never a value: Modbus cannot set the output ([UNIT_BEHAVIOUR §2.4](UNIT_BEHAVIOUR.md#24-terminals)) |
| `0x0727` | 1831 | <a id="hc03"></a><a id="reg-1831"></a>HC03 (here `HC03_AO3_Allocation`) | R/W | ×1 | 0…7 [²](#range-controller) | AO3 allocation. Free as shipped (0). It takes a function of the controller, never a value: Modbus cannot set the output ([UNIT_BEHAVIOUR §2.4](UNIT_BEHAVIOUR.md#24-terminals)) |
| `0x0728` | 1832 | <a id="reg-1832"></a><a id="hc04"></a>HC04 (here `HC04_AO4_Allocation`) | R/W | ×1 | 0…7 [²](#range-controller) | AO4 allocation (supply fan). Shipped with `1` |

Functions of the analog outputs [HB 5.3]:

| [HC01_AO1_Allocation](#hc01) to [HC04_AO4_Allocation](#hc04) value | Meaning |
|---|---|
| `0` | Disabled |
| `1` | 0-10 V supply fan |
| `2` | PWM supply fan |
| `3` | 0-10 V return fan |
| `4` | PWM return fan |
| `5` | 0-10 V compressor |
| `6` | PWM compressor |
| `7` | 0-10 V external air damper |

### 8.5 Digital outputs (HD)

| Addr HEX | Addr DEC | Name / code | Access | Scale | Range / values | Meaning |
|----------|----------|-------------|--------|-------|----------------|---------|
| `0x072E` | 1838 | <a id="reg-1838"></a><a id="hd01"></a>HD01 (here `HD01_DO1_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO1 allocation (recirculation damper). Shipped with `10` |
| `0x072F` | 1839 | <a id="reg-1839"></a><a id="hd02"></a>HD02 (here `HD02_DO2_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO2 allocation (serious alarm) |
| `0x0730` | 1840 | <a id="reg-1840"></a><a id="hd03"></a>HD03 (here `HD03_DO3_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO3 allocation (VMC contact, switches with the recirculation damper). Shipped with the same function as [HD01_DO1_Allocation](#hd01), recirculation damper NO |
| `0x0731` | 1841 | <a id="reg-1841"></a><a id="hd04"></a>HD04 (here `HD04_DO4_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO4 allocation (water condensation valve) |
| `0x0732` | 1842 | <a id="hd05"></a><a id="reg-1842"></a>HD05 (here `HD05_DO5_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO5 allocation (external water valve / pump) |
| `0x0733` | 1843 | <a id="reg-1843"></a><a id="hd06"></a>HD06 (here `HD06_DO6_Allocation`) | R/W | ×1 | 0…30 [²](#range-controller) | DO6 allocation (compressor) |

Functions of the relay outputs [HB 5.3]; NC = normally closed, NO = normally open:

| [HD01_DO1_Allocation](#hd01) to [HD06_DO6_Allocation](#hd06) value | Meaning |
|---|---|
| `0` | Disabled |
| `1` | Supply fan NC |
| `2` | Supply fan NO |
| `3` | Return fan NC |
| `4` | Return fan NO |
| `5` | Compressor NC |
| `6` | Compressor NO |
| `7` | External air damper NC |
| `8` | External air damper NO |
| `9` | Recirculation damper NC |
| `10` | Recirculation damper NO |
| `11` | Water valve NC |
| `12` | Water valve NO |
| `13` | Water condensation valve NC |
| `14` | Water condensation valve NO |
| `15` | Air condensation valve NC |
| `16` | Air condensation valve NO |
| `17` | Heat recovery exchanger NC |
| `18` | Heat recovery exchanger NO |
| `19` | Bypass Free-Cooling/Free-Heating NC |
| `20` | Bypass Free-Cooling/Free-Heating NO |
| `21` | ON/OFF NC |
| `22` | ON/OFF NO |
| `23` | Summer/Winter NC |
| `24` | Summer/Winter NO |
| `25` | Serious alarm NC |
| `26` | Serious alarm NO |
| `27` | Minor alarm NC |
| `28` | Minor alarm NO |
| `29` | High humidity NC |
| `30` | High humidity NO |

## 9. Address map

Every register is in exactly one section; the ones the HRDS+ does not use are in the
section of the same number in [`MODBUS_REGISTERS_UNUSED.md`](MODBUS_REGISTERS_UNUSED.md). Addresses in sorted order, with the
section that holds them; a run ends where the next address belongs to another
section.

| Addresses | Section | From … to |
|-----------|---------|-----------|
| 256–385 | [§5.5](#55-digital-and-analog-io-status) | [Packed_DI](#reg-256) … [Packed_DO2](#reg-385) |
| 499–512 | [§5.4](#54-sensors-and-probes) | [AI_TreturnRoom](#reg-499) … [AI_EvaporationPressure](MODBUS_REGISTERS_UNUSED.md#reg-512) |
| 639–642 | [§5.3](#53-fan-compressor-dampers-and-valves) | [outAO_SupplyFan](#reg-639) … [outAO_ExternalDamper](MODBUS_REGISTERS_UNUSED.md#reg-642) |
| 768–794 | [§5.6](#56-alarms) | [PackedAlarm_1](#reg-768) … [BMS_AL26](#reg-794) |
| 1101–1102 | [§5.7](#57-time-programs-clock-and-holiday) | [CLOCK_RTC](#reg-1101) … [CLOCK_RTC (High)](#reg-1102) |
| 1103 | [§5.6](#56-alarms) | [OR_Alarms](#reg-1103) |
| 1104–1105 | [§5.1](#51-unit-status-on-and-off-season-and-requests) | [sm_UnitStatus](#reg-1104) … [Status_OnOff_byBMS](#reg-1105) |
| 1106–1109 | [§5.7](#57-time-programs-clock-and-holiday) | [ActualBand_TB](#reg-1106) … [Holiday_end (High)](#reg-1109) |
| 1110 | [§5.1](#51-unit-status-on-and-off-season-and-requests) | [ModeStatus](#reg-1110) |
| 1111 | [§5.2](#52-setpoints) | [Actual_Setpoint](#reg-1111) |
| 1112–1120 | [§5.3](#53-fan-compressor-dampers-and-valves) | [FanIntegration_Request](#reg-1112) … [ReturnFan_Status](MODBUS_REGISTERS_UNUSED.md#reg-1120) |
| 1121 | [§5.1](#51-unit-status-on-and-off-season-and-requests) | [DehumRequest](#reg-1121) |
| 1122–1138 | [§5.3](#53-fan-compressor-dampers-and-valves) | [CmpStatus](#reg-1122) … [Return_RemoteRequest](MODBUS_REGISTERS_UNUSED.md#reg-1138) |
| 1139–1140 | [§5.1](#51-unit-status-on-and-off-season-and-requests) | [Status_Integ_byBMS](#reg-1139) … [Status_Dehum_byBMS](#reg-1140) |
| 1497–1582 | [§5.7](#57-time-programs-clock-and-holiday) | [Holiday_Days](#reg-1497) … [F4_Sunday_h4 (High)](#reg-1582) |
| 1583 | [§5.1](#51-unit-status-on-and-off-season-and-requests) | [Mode_OperatingMode](#reg-1583) |
| 1584–1597 | [§5.2](#52-setpoints) | [SEtC_SummerSetpoint](#setc) … [FSN_SupplyFan_Night](#fsn) |
| 1598–1601 | [§5.8](#58-display-language-and-user-password) | [BKM_EvjBacklightMode](#bkm) … [PSd1_UserPassword](#psd1) |
| 1602–1626 | [§6](#6-maintenance-menu-level-2) | [PM00_Limit_FansHours](#pm00) … [PSd2_MaintainPassword](#psd2) |
| 1627–1636 | [§7.1](#71-control-pc) | [PC01_Enable_SniffingMode](MODBUS_REGISTERS_UNUSED.md#pc01) … [PC10_WinterCommutationAir](#pc10) |
| 1637–1660 | [§7.2](#72-fans-pf) | [PF26_SupplyFan_PostSpeed](#pf26) … [PF23_SupplyFan_ForcedByDI](#pf23) |
| 1663–1682 | [§7.3](#73-compressor-pe) | [PE01_TminOffCmp](#pe01) … [PE20_TimeIncDec_HPprealarm](MODBUS_REGISTERS_UNUSED.md#pe20) |
| 1683–1688 | [§7.4](#74-water-valves-pb) | [Pb01_DelayOff_WaterValve](#pb01) … [Pb06_MaxTime_Preheating](MODBUS_REGISTERS_UNUSED.md#pb06) |
| 1689–1697 | [§7.5](#75-dehumidification-pu) | [PU02_EnableWinterDehum](#pu02) … [PU10_DehumOutBandTime](#pu10) |
| 1698–1706 | [§7.6](#76-dampers-ps) | [PS01_PreStartTime_RecircDamper](#ps01) … [PS09_Time_ExtDamperHighHumidity](MODBUS_REGISTERS_UNUSED.md#ps09) |
| 1707–1716 | [§7.7](#77-heat-recovery-pr) | [Pr01_SetpointDiff_Recover](MODBUS_REGISTERS_UNUSED.md#pr01) … [Pr10_PwmDefrost_RotaryHE](MODBUS_REGISTERS_UNUSED.md#pr10) |
| 1717–1772 | [§7.8](#78-protection-and-alarm-settings-pa) | [PA01_Enable_FansHoursAlarm](#pa01) … [PA56_ExpansionAlarm_SignalType](#pa56) |
| 1773–1796 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PH11_Modbus_Address](#ph11) … [PSd3_InstallerPassword](#psd3) |
| 1797–1802 | [§8.1](#81-configuration-pg) | [PG01_MachineType](#pg01) … [PSd4_CostructorPassword](#psd4) |
| 1803–1821 | [§8.2](#82-analog-inputs-ha) | [HA00_TH_Probe_Source](#ha00) … [HA18_AI2_Evj_Allocation](MODBUS_REGISTERS_UNUSED.md#ha18) |
| 1822–1828 | [§8.3](#83-digital-inputs-hb) | [HB01_DI1_Allocation](#hb01) … [HB07_DI3_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hb07) |
| 1829–1837 | [§8.4](#84-analog-outputs-hc) | [HC01_AO1_Allocation](#hc01) … [HCF3_Compressor_PWM_Frequency](MODBUS_REGISTERS_UNUSED.md#hcf3) |
| 1838–1848 | [§8.5](#85-digital-outputs-hd) | [HD01_DO1_Allocation](#hd01) … [HD11_OpenCollector_Expansion_Allocation](MODBUS_REGISTERS_UNUSED.md#hd11) |
| 1849–1850 | [§7.4](#74-water-valves-pb) | [Pb07_ActiveTime_SniffingWaterValve](#pb07) … [Pb08_WaitTime_SniffingWaterValve](#pb08) |
| 1851 | [§7.3](#73-compressor-pe) | [PE21_MinPerc_CmpIntegration](#pe21) |
| 1852–1857 | [§7.2](#72-fans-pf) | [PF27_MinSpeedFan_Integ](#pf27) … [PF32_ReturnFan_ForcedByDI](MODBUS_REGISTERS_UNUSED.md#pf32) |
| 1858 | [§6](#6-maintenance-menu-level-2) | [PM22_ReturnFan_Manual](MODBUS_REGISTERS_UNUSED.md#pm22) |
| 1859–1861 | [§5.2](#52-setpoints) | [FRC_ReturnFan_Comfort](MODBUS_REGISTERS_UNUSED.md#frc) … [FRN_ReturnFan_Night](MODBUS_REGISTERS_UNUSED.md#frn) |
| 1862–1863 | [§7.2](#72-fans-pf) | [PF33_ReturnFan_ErrorProbe](MODBUS_REGISTERS_UNUSED.md#pf33) … [PF34_ReturnFan_PostSpeed](MODBUS_REGISTERS_UNUSED.md#pf34) |
| 1864–1865 | [§6](#6-maintenance-menu-level-2) | [PM91_Calibration_FreeCoolingProbe](MODBUS_REGISTERS_UNUSED.md#pm91) … [PM92_Calibration_EvaporationProbe](#pm92) |
| 1866–1870 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PH24_MinValEvapPressure](MODBUS_REGISTERS_UNUSED.md#ph24) … [PH28_Enable_DehumByBMS](#ph28) |
| 1871–1872 | [§7.3](#73-compressor-pe) | [PE22_MaxPerc_CmpIntegration](#pe22) … [PE23_CmpMod_DiffIntegration](MODBUS_REGISTERS_UNUSED.md#pe23) |
| 1873–1874 | [§7.5](#75-dehumidification-pu) | [PU11_Evaporation_Setpoint](#pu11) … [PU12_Evaporation_DeadZone](#pu12) |
| 1875 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PSdM_ImportExportPassword](#psdm) |
| 1876–1877 | [§7.8](#78-protection-and-alarm-settings-pa) | [PA57_Type_HighHumidityAlarm](#pa57) … [PA58_MaxTime_DehumByDI](#pa58) |
| 1878 | [§7.1](#71-control-pc) | [PC11_PriorityChangeMode_Display](#pc11) |
| 1879–1888 | [§7.3](#73-compressor-pe) | [PE24_RampSpeed_RPS](#pe24) … [PE33_EnableRPSControl](#pe33) |
| 1889–1890 | [§7.5](#75-dehumidification-pu) | [PU13_MinTRoom_disableDEU](#pu13) … [PU14_TRoomDIFF_enableDEU](#pu14) |
| 1891 | [§7.8](#78-protection-and-alarm-settings-pa) | [PA59_AlarmRelaySigMode](#pa59) |
| 1892–1893 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PH29_Min_Humidity_Setpoint](#ph29) … [PH30_Max_Humidity_Setpoint](#ph30) |
| 1894 | [§7.1](#71-control-pc) | [PC12_Enable_OnOFF_by_INT_DEU](#pc12) |
| 1895 | [§5.8](#58-display-language-and-user-password) | [LNG_Language](#lng) |
| 1896 | [§7.8](#78-protection-and-alarm-settings-pa) | [PA60_AutoReset_Delay_HighHumidity](#pa60) |
| 1897–1905 | [§7.10](#710-test-mode-pt) | [PT01_Testmode_ability](#pt01) … [PT09_WaterFlow_RelayStatus_Test](#pt09) |
| 1906–1909 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PH31_EpjGraphBacklightMode](#ph31) … [PH34_Enable_EpjGraph_Alarm_LED](#ph34) |
| 1910–1911 | [§7.8](#78-protection-and-alarm-settings-pa) | [PA61_ExtDamperLimit_Diff](MODBUS_REGISTERS_UNUSED.md#pa61) … [PA62_MaxTime_DEU_ExtDampLimit](MODBUS_REGISTERS_UNUSED.md#pa62) |
| 1912–1913 | [§7.10](#710-test-mode-pt) | [PT10_Cmp_RelayStatus_Test](#pt10) … [PT11_Cmp_Perc_Test](#pt11) |
| 1914 | [§7.9](#79-other-modbus-link-enables-limits-and-display-ph) | [PH35_Sun_Icon_Mode](#ph35) |

## 10. Common operations

> Requires the matching **[PH02_Enable_OnOffByBMS](#ph02) / [PH27_Enable_IntegByBMS](#ph27) / [PH28_Enable_DehumByBMS](#ph28)** enable register set to `1` first
> (see [§4](#4-setup)). All addresses are decimal Modbus PDU addresses.

**Turn the unit on / off**
1. One-time: write `1` to [PH02_Enable_OnOffByBMS](#ph02).
2. On: write `1` to [Status_OnOff_byBMS](#reg-1105); Off: write `0` to [Status_OnOff_byBMS](#reg-1105).
3. Read back [sm_UnitStatus](#reg-1104); `5` = ON.

**Turn dehumidification on / off**
1. One-time: write `1` to [PH28_Enable_DehumByBMS](#ph28).
2. On: write `1` to [Status_Dehum_byBMS](#reg-1140); Off: write `0`.
3. Read back [DehumRequest](#reg-1121) and [CmpStatus](#reg-1122).

**Turn active cooling (integration) on / off**
1. One-time: write `1` to [PH27_Enable_IntegByBMS](#ph27) and ensure
   [PG02_EnableIntegration](#pg02) = 1 (installer setting). In summer INT cools,
   in winter it supports heating.
2. On: write `1` to [Status_Integ_byBMS](#reg-1139); Off: write `0`.
3. Compressor feedback via [CmpStatus](#reg-1122) (`4`=ON).

**Set the air-flow (fan) speed**
* Dehumidify-mode band: min [PF28_MinSpeedFan_Dehum](#pf28), max [PF10_MaxSpeedFan_Dehum](#pf10). Cooling band: min [PF27_MinSpeedFan_Integ](#pf27),
  max [PF09_MaxSpeedFan_Integ](#pf09). Remember the **×100** encoding (`40 %` → `4000`). [PM20_SupplyFan_Manual](#pm20)
  is the display's setpoint and does not hold a written value ([§5.3](#53-fan-compressor-dampers-and-valves), [§7.2](#72-fans-pf)).
* Actual output: [outAO_SupplyFan](#reg-639) (×0.01 %), RPM: [actRPMsupplyFan](#reg-1117).

**Set the humidity target** — write %RH to [PU01_Humidity_Setpoint](#pu01), clamped by [PH29_Min_Humidity_Setpoint](#ph29)/[PH30_Max_Humidity_Setpoint](#ph30).

**Set the temperature target** — summer [SEtC_SummerSetpoint](#setc), winter [SEtH_WinterSetpoint](#seth) (°C ×0.1).

**Read sensors** — room temp [AI_TreturnRoom](#reg-499) (×0.1 °C), room humidity [AI_HretRoom](#reg-505) (%RH),
water temp [AI_Twater](#reg-501).

**Is the unit on?** — read [sm_UnitStatus](#reg-1104); `5` = ON, anything `0–4` = a specific OFF cause.
A written request reads back late (several polls on a real unit), see
[UNIT_BEHAVIOUR §4.3](UNIT_BEHAVIOUR.md#43-requests-deu-and-int).

**Check errors / status** — read [OR_Alarms](#reg-1103) (any-alarm flag) then [PackedAlarm_1](#reg-768)/[PackedAlarm_2](#reg-769)/[PackedAlarm_3](#reg-770)
(per-bit alarm codes); decode with the alarm codes in [§5.6](#56-alarms).

[V#106]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#929229
[V#198]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947511
[V#200]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_10#947520
[V#202]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947813
[V#203]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947815
[V#205]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_11#947833
