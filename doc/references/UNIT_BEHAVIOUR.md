# HRDS+ — how the unit behaves

The **single source of truth on what the unit does**: which operation happens
in which state, for which variant, season and probe configuration, and how
it is commanded from the display, the terminals and Modbus.

Scope rules:

* **Only the unit.** Nothing here describes what the Home Assistant
  integration does on top (guards, entities, defaults it writes). That is in
  [`../adr/`](../adr/README.md) (the decisions) and [`../../README.md`](../../README.md)
  (for users).
* **Registers are named, not defined.** Which registers exist, their
  addresses, encodings, ranges and enum values are only in
  [`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md). This file refers to them by
  name or parameter code ([PU08](MODBUS_REGISTERS.md#pu08), `sm_UnitStatus` [1104](MODBUS_REGISTERS.md#reg-1104); how to refer to them: [MODBUS_REGISTERS.md](MODBUS_REGISTERS.md)) and says what the unit
  *does* with them.
* **Every statement carries its evidence.** If a statement has no tag, treat it
  as a bug in this file.
* **Parameters are cited by code, not by value.** The behaviour sections say
  [PS01](MODBUS_REGISTERS.md#ps01), never "90 s". What a parameter is, where it is defined, the
  handbook default and the value the reference unit shipped with are in
  [§15](#15-parameters-source-default-and-shipped-value). A shipped value that differs from the handbook
  default is how that unit was configured, not an error in the handbook.

## 0. Evidence tags and sources

| Tag | Meaning |
|-----|---------|
| `[HB 6.3]` | Technical handbook `HRDS+_Technisches_Handbuch_DE.pdf` (text: `.txt`), section number. The end-user handbook (`HRDS+_Benutzerhandbuch_DE.pdf`) is a word-for-word subset of HB §2.4, §5.2, §7 and §9, so it is cited as HB. |
| `[MB p.7]` | Modbus manual `HRDS+_Modbus_RTU_RS485_DE.pdf`, page. |
| [`V#76`][V#76] | Statement by the vendor side (user ID `Murphy08`; other IDs need the owner's confirmation, ADR-0027) on energiesparhaus.at: post number, linked to the post. Most are in the thread [HRDS+](https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636); the post table in §13 names the thread of the others. |
| [hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details) | A page of hej.luft's website, linked. |
| `[VC]` | Confirmed by the vendor (hej.luft), November and December 2026. |
| `[FW]` | Parameter files and update guide provided by hej.luft. The parameter files and what they contain: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md). |
| `[F#79]` | Field report by another user in the same threads (not verified here): post number. |
| `[T7]` | **Tested**: seen on the reference unit by the repository owner. Each `T` number is an entry in the [evidence log](#13-evidence-log-what-was-seen-on-real-hardware) with date and source. |
| `[INFERRED]` | **Not backed by a source or a test.** Our reading or extrapolation. Open checks are in [`../../plans/todo.md`](../../plans/todo.md). |

When two sources disagree, both are given and the conflict is marked as open
until it is resolved; the newer source does not win by its date. Only a newer
vendor post that clearly says it corrects a document overrides it, and its row
in [§13](#13-evidence-log-what-was-seen-on-real-hardware) says so (ADR-0027).

### Quick index for agents

| Question | Section |
|----------|---------|
| Which variants exist, how to tell them apart | [1](#1-variants) |
| What is physically inside; terminals and outputs | [2](#2-hardware-air-path-water-path-terminals) |
| Who can switch the unit on/off, change season, raise a request | [3](#3-control-sources-and-precedence) |
| State diagram, start and stop sequences | [4](#4-state-model) |
| The full decision procedure as pseudo-code | [5](#5-decision-procedure-agent-readable) |
| Summer / winter operating modes, water temperature effects | [6](#6-summer-operation), [7](#7-winter-operation) |
| With / without display, with / without probes | [8](#8-display-and-probe-configurations) |
| Fan, compressor, water valves in detail | [9](#9-fan), [10](#10-compressor), [11](#11-water-circuit) |
| Alarms and what they stop | [12](#12-alarms-and-what-they-do-to-the-flow) |
| What was tested on real hardware | [13](#13-evidence-log-what-was-seen-on-real-hardware) |
| How to do X at the display / terminals / Modbus; settings | [14](#14-actions-and-settings-display-terminals-modbus) |
| Parameters: source, handbook default, shipped value | [15](#15-parameters-source-default-and-shipped-value) |

---

## 1. Variants

### 1.1 Product code

`HRDS+ 30 H R K DC` [HB 2.4]:

| Field | Values | Meaning |
|-------|--------|---------|
| `HRDS+` | — | Inverter (variable-speed) compressor [HB 2.4] |
| `30` / `50` | size | Total airflow up to 300 / 500 m³/h [HB 2.4]. Capacity tables: [`doc/references/README.md` → Technical data](README.md#technical-data-airflow-capacity-power). |
| `H` | — | Horizontal (ceiling) installation [HB 2.4] |
| `R` | optional | With recirculation: own fan, motorised damper, air filter [HB 2.1 items 8–10 "nur Umluft-Version", HB 2.4] |
| `K` | — | Controller version K [HB 2.4]; an EVCO controller reporting product code `EPB9…` [T1] |
| `DC` | — | Dehumidification and cooling [HB 2.4] |

The handbook lists four part numbers: 30 and 50, each with and without
recirculation, all `K DC` inverter [HB 2.8]. On the K controller, [PG02](MODBUS_REGISTERS.md#pg02) = 0 switches off cooling and
heating ("integration") [HB 6.1.3], which gives the same function set
[INFERRED].

### 1.2 What differs between the variants

| Aspect | `R` (with recirculation, "mit Umluft") | non-`R` ("nur Zuluft") |
|--------|--------------------------|-------------------------|
| Air connections | Supply duct from the MVHR **plus** a room-air inlet [HB 3.7.1] | Supply duct only [HB 3.7.2] |
| Own fan, damper, filter | Yes [HB 2.1] | No [HB 2.1, 3.7.2] |
| Airflow through the coil | MVHR supply + recirculated room air, up to the nominal 300/500 m³/h total [HB 3.7.1] | Only what the MVHR pushes [HB 3.7.2] |
| During DEU / INT | Damper opens, fan runs — always, see [§9.3](#93-recirculation-is-coupled-to-every-request-r-variant) [HB 2.7, 6.5; [V#44], [V#76]] | Runs on MVHR flow alone [HB 3.7.2] |
| `VMC` contact use | Typically to **lower** the MVHR speed during requests (more recirculation share) [HB 4.5] | Typically to **raise** the MVHR speed during requests [HB 4.5] |
| Weight (30 / 50) | 46 / 57 kg [HB 10] | 43 / 54 kg [HB 10] |

How to tell them apart from the controller: no register states size or `R`
[MB, whole register list; INFERRED that none exists beyond what is listed].

* **`R` vs non-`R`:** the damper output `outDO_RecircDamper` ([1134](MODBUS_REGISTERS.md#reg-1134)). On the reference `R` unit it reads `0` (off) in standby [T5] and on while a
  request runs [T11]. That a non-`R` unit
  reads `2` (disabled, output not allocated) is [INFERRED] from the enum; no
  non-`R` unit has been read.
* **[PG01](MODBUS_REGISTERS.md#pg01) is not the `R` flag.** It selects the fan arrangement ("only supply
  fan" / "supply and exhaust fan") [HB 5.3 PG01]. The reference `R` unit reads
  [PG01](MODBUS_REGISTERS.md#pg01) = 0 [T5].
* **Integration function:** [PG02](MODBUS_REGISTERS.md#pg02) (1 = cooling in summer and heating support
  in winter enabled) [HB 6.1.3]. It is an installer setting, not hardware
  detection [HB 6.1.3].
* **30 vs 50:** not readable [INFERRED]. Type plate only [HB 2.3].
* **Controller:** FC 43 device identification returns vendor `EVCO`, product
  code `EPB9ORSINDEU`, firmware `V01.00.09.02` on the reference unit [T1].
  The vendor does not know whether the code differs between variants [VC]. Whether
  other sizes and variants report it is open [INFERRED; `plans/todo.md`].
* **Firmware versions** [VC]:

  | Version | Units | Notes |
  |---------|-------|-------|
  | 4.7 and lower | 2025 models | No CNU2 display support; the recirculation damper sometimes closes too early |
  | 9.2 | 2026 models | CNU2 support, new parameter sets; the same damper fault |
  | 9.3 | units upgraded to it; never went into series production | No known faults; differences from 9.2 below |
  | 9.4 | built from November 2026 | Same functions as 9.3, for a new controller board with plug-in connectors; does not run on the older board |

  9.3 is the last version for boards built before November 2026 [VC]. The version
  "from March 2026" with the damper fix that the vendor describes as in the field
  [V#68] is therefore read as 9.3 installed as an update [INFERRED]. The
  reference unit's revision `V01.00.09.02` [T1] is read as firmware 9.2
  [INFERRED]. Whether 9.4 changes registers is open [`plans/todo.md`].
* **Registers across firmware:** no parameter changes its Modbus address
  between revisions of hej.luft's parameter definitions; the 9.3 parameter
  files (revision `AA09`) use the addresses of [MODBUS_REGISTERS.md](MODBUS_REGISTERS.md) [FW].
* **Firmware update:** it resets every parameter to the controller's generic
  defaults, which do not suit the HRDS+; the parameter file for the size must
  be loaded afterwards, or the values written over Modbus [FW, VC]. The files
  leave [PH02](MODBUS_REGISTERS.md#ph02) at 0, so on/off over Modbus is off afterwards [FW]. Files and
  steps: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md).
* **Firmware 9.3, the main difference:** when a request ends, 9.2 and lower
  close the recirculation damper at once, while the valve / pump output stays
  on for [Pb01](MODBUS_REGISTERS.md#pb01) and the fan runs on with it (whatever [PF03](MODBUS_REGISTERS.md#pf03) says): the fan can
  blow against the closed damper, a slight hiss. 9.3 closes the damper only once
  all requests are satisfied, the compressor is off and the valve is closed
  [FW, VC].
  * On 9.2, [Pb01](MODBUS_REGISTERS.md#pb01) = 30 s keeps this rare and short, at the cost of the compressor
    running a moment without water flow, which Innova considers harmless. On
    9.3, 250 s keeps the water flowing until the compressor has ramped down [VC].
  * Workaround on 9.2: [Pb01](MODBUS_REGISTERS.md#pb01) = 0. The output, the fan and the damper then stop
    as soon as the request ends; the compressor runs on until it is down to
    20 Hz, so the water or brine must keep flowing until then [VC]. Use it only
    where the flow is controlled outside the unit. If the pump or valve is
    driven by the unit's valve / pump output (`PM`, `V3V`), [Pb01](MODBUS_REGISTERS.md#pb01) = 0 stops the
    flow while the compressor still runs [INFERRED from VC]. A pump controlled from
    outside can follow the compressor: on while [1122](MODBUS_REGISTERS.md#reg-1122) reads ON, Wait ON or
    Wait OFF [VC].

### 1.3 Variants seen so far

Only one unit has been read: **HRDS+ 30 `R` `DC`**, no display, no external
probes [T1]. Everything about the HRDS+ 50, non-`R` units, units with a display
or external probes comes from the documents only. The installations the
integration has been used in are in [`doc/tested-setups.md`](../tested-setups.md).

---

## 2. Hardware: air path, water path, terminals

### 2.1 Air path

1. MVHR supply air (and, on `R`, recirculated room air) is mixed and passes
   the **evaporator** of the refrigerant circuit, which cools it below the dew
   point so moisture condenses [HB 2.6].
2. Directly behind it sits the **water register** ("Nachheizregister"), a water
   coil [HB 2.6, 2.6.3].
3. The compressor modulates to hold the evaporator at its setpoint [PU11](MODBUS_REGISTERS.md#pu11),
   independent of the airflow [HB 2.6, 6.3]; seen settling on it [T12].
   * The one setpoint serves both requests. The vendor suggests a low one for
     DEU, 6.0 °C (the default), for the most dehumidification, and a higher one
     for INT cooling, 11 °C: less dehumidification but warmer supply air, so
     less risk of condensation on uninsulated ducts [VC].
   * INT should not run with the setpoint below 8 °C: the supply air gets
     cold enough to condense on the ducts [VC].
   * A home automation can do this today by writing [PU11](MODBUS_REGISTERS.md#pu11) when the request
     changes. Keep it between 5 °C and 12 °C, so the compressor is not
     brought into unpleasant operating conditions [VC].
   * The compressor data sheet gives −15 to +12 °C as the standard evaporating
     temperature; the vendor says not to set the setpoint above 12 °C [V#106].
4. Refrigerant: R410A, hermetically sealed [HB 2.6.3].

### 2.2 Water path

* Water enters the **plate condenser** (refrigerant → water, outside the
  airflow), then an **internal on/off 3-way valve** decides [HB 2.6.1, 2.7]:
  * **open** (series): condenser **and** water register — the condenser heat
    reheats the dried air to slightly below room temperature at the right
    water flow (DEU), or warm heating
    water heats the air (winter INT), and in standby water can flow through
    both [HB 2.7];
  * **closed**: condenser only — all compressor heat leaves with the water,
    the air stays cold (summer INT) [HB 2.7].
  * It is not proportional: supply air is either well below room temperature
    or near it [HB 2.6.1].
* The **external valve V3V** (2-point, 230 V) and the **pump output PM** are
  switched **together** (relay K5) [HB 4.5].
* The unit has **no heat source** and no electric heater: warming is only
  possible with warm water from the building [HB 2.6.2, 2.7].
* Water flow: 1.5–3.0 l/min (30) / 2.5–4.0 l/min (50) at 16 °C inlet, set
  with the internal valve open. At the right flow the DEU supply air is slightly
  below room temperature; more flow lowers it further. The evaporator
  temperature shows whether the flow is enough (§10) [HB 3.8.5, 8.2].
  Throttling is needed mainly with very cool water or brine, because a higher
  flow can make the outlet air colder than wanted [V#193].
* The handbook's range is a recommendation, and going above it on purpose lowers
  the supply air further while dehumidifying [HB 3.8.5]. The vendor's guide values
  are read as the HRDS+ 30's, because the vendor calls 2.5–3.0 l/min the upper end
  of the recommended range [V#160]; the owner settled this on 2026-12-25 ([#115](https://github.com/mikopp/homeassistant-innova-hrds/issues/115)):
  * Dehumidifying: 1.5–2.0 l/min is usually enough [V#118], with supply-only
    operation or cold water such as brine [V#160].
  * With recirculation and 20–21 °C water: about 2.5–3.0 l/min [V#160].
  * To cool the air as well: more than that [V#160], about 4.0–5.0 l/min [V#118].
  * For the 50 the handbook's range applies [HB 3.8.5]. No source gives a hard
    upper limit for either size.
* The pressure drop rises steeply with the flow: about 4–7 kPa at 1.5–2.0 l/min
  and 11–17 kPa at 2.5–3.0 l/min (curve of the HRDS+ 30) [V#160]. It is higher
  than that of an underfloor-heating or concrete-core circuit, so a plain branch
  off the manifold very likely gets too little flow [V#149]; for the low range
  one can be enough, depending on how the circuits are laid out [V#160].
* The internal valve never shuts the water off: water can flow through the unit
  in every operating state, and only in cooling mode does it bypass the register
  in the airflow. Closing the circuit takes an external valve [V#186].
* Too little water makes itself worse: the condenser cannot get rid of the
  heat, the evaporator misses its setpoint, the compressor raises its output
  and adds more heat, until the unit shuts off on high pressure
  ([hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details)). Supply air warmer than the air entering the unit while
  dehumidifying means the flow is already too low [V#358].

Hydraulic installations [HB 3.8.6–3.8.8]:

| Variant | Water | Notes |
|---------|-------|-------|
| 1–3: heating/cooling circuit of a heat pump | 16–20 °C in cooling mode [INFERRED typical] | The heat pump must be in cooling mode for summer DEU/INT; the `VMC` contact can request it [HB 3.8.6]. With domestic hot water priority, open the `OFF` input during DHW [HB 3.8.6]. Variant 1 (parallel to the surface cooling, no extra pump): if the unit's circuit has the higher pressure drop it can get too little water; throttle the surface cooling and adapt the pump, or use variant 2 [HB 3.8.6]. |
| 4–6: brine circuit of a ground-source heat pump (4: in series on the brine inlet side, 5: in series on the outlet side, 6: in a branch parallel to the heat pump) | brine | Independent of the heat pump's mode. **No winter heating possible; active winter dehumidification forbidden (coil freezing); anti-stagnation pulses can blow cold air → switch the unit OFF in winter or drive the brine pump separately** [HB 3.8.7]. In variant 6 the spring-loaded check valve 15 keeps brine from flowing through the module while its pump is off (cold supply air in winter), and the non-return flap 12 prevents wrong circulation when only the module's pump runs [VC]. Set the extra pump (speed step, throttle valve 14) so that the heat pump **and** the unit keep their minimum flow while both pumps run [HB 3.8.7]. |
| 6b: brine circuit, in parallel, for heat pumps with an external 230 V on/off brine pump | brine | No extra pump: a relay lets the `PM` output or the heat pump switch the brine pump; the pump must keep the minimum flow of the heat pump and of the unit with the module's branch open. Same three winter notes [HB 3.8.7]. |
| separate ground loop | brine | Fully independent; same three winter notes [HB 3.8.8]. |
| several (see the variant) | — | Where the module relies on the heat pump's own circulation or brine pump, that pump must run at a constant speed; ΔT or other automatic pump control does not suit it [HB 3.8.6, 3.8.7]. |

The vendor on these connections:

* On a heating/cooling circuit, dehumidifying does not work while the heat pump
  heats or makes hot water: the unit sooner or later shuts off with a
  high-pressure alarm [V#130].
* For brine, the parallel branch with its own pump is the "safest" connection,
  with the fewest problems from brine temperature or heat-pump pump control
  [V#172]. Both pumps running together is usually no problem for the heat pump,
  as long as its own brine pump runs at a fixed speed [V#162]; on the reference
  unit it cost the HRDS+ its flow (§11.4) [T38].
* Series connection in the heating circuit with the unit's own pump (variant 2):
  fit at least a gravity brake as non-return valve 12, better a spring-loaded
  check valve, so that no water flows through the branch while its pump is off
  [V#191].
* Series connection with a heat pump that controls its pump by ΔT: a strong
  extra pump can make the heat pump slow its own down, and when the extra pump
  stops the heat pump's flow stays too low for a while, on brine up to its
  low-pressure alarm. Run the heat pump's pump at a fixed speed or throttle the
  extra pump more [V#356]; the handbook also rules out ΔT control
  [HB 3.8.6, 3.8.7].

### 2.3 Terminals (inputs and outputs)

| Terminal | Direction | Behaviour | Source |
|----------|-----------|-----------|--------|
| `OFF`–`OFF` | input | Closed = unit may be ON, open = forced OFF. Priority over the display. Factory: bridged. NO/NC set by [HB03](MODBUS_REGISTERS.md#hb03). | [HB 4.4, 4.5, 6.6] |
| `E/I` | input | Open = summer, closed = winter (NO). Display has priority unless [PC11](MODBUS_REGISTERS.md#pc11) = 1. NO/NC set by [HB04](MODBUS_REGISTERS.md#hb04). | [HB 4.4, 4.5, 6.6] |
| `DEU` | input | Closed forces a dehumidify request; stays active even with a display. NO/NC by [HA06](MODBUS_REGISTERS.md#ha06). | [HB 4.5, 6.6] |
| `INT` | input | Closed forces an integration request (cool in summer, heat in winter). NO/NC by [HA07](MODBUS_REGISTERS.md#ha07). | [HB 4.5, 6.6] |
| `FAN+`/`FAN−` | input 0–10 V | Fan speed request, linear across the active mode's band (0 V = band minimum, 10 V = band maximum); the higher of 0–10 V and display wins; > 10 V disables the signal. | [HB 4.5] |
| `V3V` | output 230 V | External 2-point valve; opens on a request; anti-stagnation pulses. | [HB 4.5, 6.4] |
| `PM` | output 230 V | Pump; **always switched together with V3V**. | [HB 4.5] |
| `VMC` | potential-free | Closed on every DEU or INT request, opens together with the recirculation damper. For the MVHR speed or the heat pump's cooling mode. It is output DO3 (relay K3), allocated as a second recirculation-damper output ([HD03](MODBUS_REGISTERS.md#hd03) = 10): the controller gives DO1 (damper) and DO3 the same command, also on a blocking alarm and on firmware 9.2 [V#202]. When it opens therefore depends on the firmware (§1.2): on 9.2 at the end of the request, as HB 4.5 says, on 9.3 only after the run-on [Pb01](MODBUS_REGISTERS.md#pb01), up to about 4 minutes later [INFERRED]. No register shows K3 itself, [1134](MODBUS_REGISTERS.md#reg-1134) shows the damper; the contact has not been measured. | [HB 2.7, 4.5, 5.3; FW; [V#68], [V#76], [V#202]] |
| `ALL` | potential-free | Closed while at least one alarm is active. | [HB 4.5] |
| `RS+`/`RS−` | Modbus RTU | Address, baud, parity, stop bits: §14; power-cycle after a change. | [MB p.11] |
| `12 0 C+ D−` | CAN | CNU2 display (A+/B− for the older CNU). | [HB 4.5, 4.6] |

Fixed internal inputs: evaporator probe (AI4), water probe (AI5),
high-pressure switch (DI1), low-pressure switch (DI2) with the frost
thermostat on the same input [HB 6.3; as-delivered allocation T2].

Allocation of the main-board terminals on the reference unit [T21]: AI1
(`FAN+`) [HA01](MODBUS_REGISTERS.md#ha01) = 58 (fan potentiometer 0–10 V); AI2 and AI3 (M2, M3)
[HA02](MODBUS_REGISTERS.md#ha02) = [HA03](MODBUS_REGISTERS.md#ha03) = 0, unused; AI6 and AI7 (M6, M7) [HA06](MODBUS_REGISTERS.md#ha06) = 6 and
[HA07](MODBUS_REGISTERS.md#ha07) = 8, the DEU and INT contacts; DI3 (M8) [HB03](MODBUS_REGISTERS.md#hb03) = 2, remote
on/off; DI4 (M9) [HB04](MODBUS_REGISTERS.md#hb04) = 4, season, with no contact wired: the season is
changed by writing [HB04](MODBUS_REGISTERS.md#hb04) 3/4 over Modbus [T31]. The expansion inputs
([HB05](MODBUS_REGISTERS_UNUSED.md#hb05)–[HB07](MODBUS_REGISTERS_UNUSED.md#hb07) and the expansion allocations) are 0; they belong to an
optional expansion board ([PG05](MODBUS_REGISTERS_UNUSED.md#pg05) "Enable expansion", factory off)
[HB 5.3]. The allocation range is 0–60 for AI1 to AI3, 0–52 for AI4 to AI7 and
0–46 for the digital inputs; the digital functions are 1–44, the probe and
potentiometer functions 45–62 [HB 5.3, input functions].

The analog outputs AO2 and AO3 are unallocated ([HC02](MODBUS_REGISTERS.md#hc02) = [HC03](MODBUS_REGISTERS.md#hc03) = 0)
[HB 5.3; FW]. Modbus cannot set their value: an output can only be given one of
the controller's functions (0 disabled, 1/2 supply fan 0–10 V / PWM, 3/4 return
fan, 5/6 compressor, 7 external air damper 0–10 V) [V#202; HB 5.3]. So they cannot
drive something of your own, such as a 0–10 V valve, from Home Assistant.
[PT03](MODBUS_REGISTERS.md#pt03) and [PT04](MODBUS_REGISTERS.md#pt04) act in test mode only.

---

## 3. Control sources and precedence

The controller accepts commands from three channels at once: CNU2 display,
terminals and Modbus [HB 2.2, 5.1]. How they combine:

### 3.1 On / off

* Sources: display `ESC` key (only if [PH01](MODBUS_REGISTERS.md#ph01) = 1), `OFF/OFF` contact, Modbus
  `Status_OnOff_byBMS` (only if [PH02](MODBUS_REGISTERS.md#ph02) = 1), time programs ([PH03](MODBUS_REGISTERS.md#ph03)), clock
  [HB 4.5, 5.2.1; MB p.5]. `sm_UnitStatus` names the source that holds it off
  [MB p.9].
* **An OFF from any source beats every ON** [MB p.5].
* [PC12](MODBUS_REGISTERS.md#pc12) = 1: a `DEU` or `INT` **digital input** starts the unit even with the
  `OFF/OFF` contact open [HB 4.5].
* With [PH01](MODBUS_REGISTERS.md#ph01) = 1 and no display the unit stays OFF ("OFF by display")
  [HB 5.1; T2].
* Setting [PH01](MODBUS_REGISTERS.md#ph01) = 0 alone does **not** leave "OFF by display": after
  [PH01](MODBUS_REGISTERS.md#ph01) = 0, [HA00](MODBUS_REGISTERS.md#ha00) = 0, [PH02](MODBUS_REGISTERS.md#ph02) = 1 and a power cycle the unit still read
  `off_by_display`; the first Modbus ON switched it on at once [T7]. A later
  Modbus OFF reads `off_by_bms` [T14]. The Modbus on/off state is kept across
  a power cycle [T30].
* [PH01](MODBUS_REGISTERS.md#ph01) = 0 only stops the display from switching the unit off: a fitted
  display still raises its automatic requests. Stopping those takes setpoints
  that raise none, or [HA00](MODBUS_REGISTERS.md#ha00) = 0 (register [1803](MODBUS_REGISTERS.md#reg-1803)), which switches its
  temperature and humidity sensors off [V#136].
* OFF: the unit reacts to no request; Modbus and monitoring stay active
  [HB 2.7].

### 3.2 Season (summer / winter)

* Sources: display (user menu), `E/I` contact, or automatic ([PC05](MODBUS_REGISTERS.md#pc05)) [HB 4.5,
  5.2.4, 5.3 [PC05](MODBUS_REGISTERS.md#pc05)].
* With a display connected, **the display owns the season** unless [PC11](MODBUS_REGISTERS.md#pc11) = 1
  (then the contact does) [HB 4.5, 5.2.4; MB p.6].
* Without a display, Modbus changes the season by rewriting [HB04](MODBUS_REGISTERS.md#hb04): `4` = DI4
  normally open (open contact = summer), `3` = normally closed (open contact =
  winter). Any other value raises **AL25** (I/O configuration error, everything
  off) [MB p.6]. If a contact is wired to `E/I`, writing `3` inverts its
  meaning [INFERRED from MB p.6]. On the reference unit (no contact on DI4)
  writing `3` switched it to winter; the read-back showed the new season at
  the next read cycle, the same lag as the requests (§3.3) [T31]. Writing `4`
  to return to summer is untested [`plans/todo.md`].
* Automatic season: [PC05](MODBUS_REGISTERS.md#pc05) 0 manual / 1 manual + automatic / 2 automatic,
  [PC06](MODBUS_REGISTERS.md#pc06) chooses the water or room probe; with the room probe the unit
  switches to summer above [PC09](MODBUS_REGISTERS.md#pc09) and to winter below [PC10](MODBUS_REGISTERS.md#pc10) [HB 5.3].
  This automatic change is not intended for the HRDS+ [V#202]. With the water probe
  ([PC05](MODBUS_REGISTERS.md#pc05) = 2, [PC06](MODBUS_REGISTERS.md#pc06) = 0), [PC07](MODBUS_REGISTERS.md#pc07) and [PC08](MODBUS_REGISTERS.md#pc08) change their
  meaning and decide the season: summer with the water below [PC07](MODBUS_REGISTERS.md#pc07), winter
  above [PC08](MODBUS_REGISTERS.md#pc08), in between the last season stays. The unit compares them only
  at the end of an anti-stagnation cycle, or on a request after the water has
  flowed for [Pb07](MODBUS_REGISTERS.md#pb07); with a water flow switch alarm (AL17) the last
  season stays [V#202].
* Read back the season in force with `ModeStatus` (1110: summer/winter ×
  manual/auto/DI) and `Mode_OperatingMode` ([1583](MODBUS_REGISTERS.md#reg-1583)) [MB p.6, p.9]. As delivered
  the season followed the `E/I` contact through [HB04](MODBUS_REGISTERS.md#hb04), read as summer
  (`ModeStatus` = "Summer DI"; §15) [T6].

### 3.3 Requests: DEU and INT

The unit has exactly two requests [HB 2.7, 6.1]:

* **DEU** — dehumidify.
* **INT** — "integration": dehumidify + cool in summer, heating support in
  winter [HB 2.6, 2.7, 4.5].

Each request is the **OR** of its sources; any one raises it [HB 6.1]:

| Request | Automatic (display or external room probe) | Digital input | Modbus | Coupling |
|---------|--------------------------------------------|---------------|--------|----------|
| DEU | Room RH > [PU01](MODBUS_REGISTERS.md#pu01) + [PU07](MODBUS_REGISTERS.md#pu07) → on, < [PU01](MODBUS_REGISTERS.md#pu01) → off; held off while room T < [PU13](MODBUS_REGISTERS.md#pu13), back on above [PU13](MODBUS_REGISTERS.md#pu13) + [PU14](MODBUS_REGISTERS.md#pu14) [HB 6.1.1] | `DEU` contact [HB 6.1.1] | `Status_Dehum_byBMS` with [PH28](MODBUS_REGISTERS.md#ph28) = 1 [HB 6.1.1] | Summer INT request + [PU05](MODBUS_REGISTERS.md#pu05) = 1 also raises DEU [HB 6.1.1] |
| INT | Summer: room T > [SEtC](MODBUS_REGISTERS.md#setc) + [PF12](MODBUS_REGISTERS.md#pf12) → on, < [SEtC](MODBUS_REGISTERS.md#setc) − [PF12](MODBUS_REGISTERS.md#pf12) → off. Winter: room T < [SEtH](MODBUS_REGISTERS.md#seth) − [PF12](MODBUS_REGISTERS.md#pf12) → on, > [SEtH](MODBUS_REGISTERS.md#seth) + [PF12](MODBUS_REGISTERS.md#pf12) → off [HB 6.1.2] | `INT` contact [HB 6.1.2] | `Status_Integ_byBMS` with [PH27](MODBUS_REGISTERS.md#ph27) = 1 [HB 6.1.2] | — |

* [PG02](MODBUS_REGISTERS.md#pg02) = 0 disables INT in both seasons [HB 6.1.3].
* No request register clears an automatic request. It stops with the unit off,
  with setpoints that raise none, or with [HA00](MODBUS_REGISTERS.md#ha00) = 0 (§3.1) [HB 6.1; [V#136]].
* Readability: the **effective** DEU request is `DehumRequest` ([1121](MODBUS_REGISTERS.md#reg-1121)) [MB
  p.9]; the effective INT request is not readable — only the Modbus request
  ([1139](MODBUS_REGISTERS.md#reg-1139)) and the digital input bits (`Packed_logicDI1`) [MB p.6, p.8;
  INFERRED that nothing else exposes it].
* A Modbus request is mirrored back late: on the reference unit an OFF written
  to `Status_OnOff_byBMS` read back as ON for several polls, and the register
  and `sm_UnitStatus` changed together at one later poll [T8]. A dehumidify
  request written to `Status_Dehum_byBMS` showed in `DehumRequest` after more
  than 12 s and within 30 s, three times out of three; clearing it took more
  than 6 s and within 12 s once, within 29 s once; a Modbus OFF showed in
  `sm_UnitStatus` within 26 s [T11, T39].
* Winter automatic heating: [SEtH](MODBUS_REGISTERS.md#seth) is clamped to [PH09](MODBUS_REGISTERS.md#ph09)..[PH10](MODBUS_REGISTERS.md#ph10), which ship
  pinned to the same low value (§15) [HB 5.3]. The handbook says this "prevents"
  automatic heating [HB 5.2.3, 6.1.2]. With [PF12](MODBUS_REGISTERS.md#pf12) as it is, the unit still
  heats whenever the room is below [SEtH](MODBUS_REGISTERS.md#seth) − [PF12](MODBUS_REGISTERS.md#pf12) [INFERRED from HB 6.1.2]. To
  keep it from heating, lower [PH09](MODBUS_REGISTERS.md#ph09) first, then [SEtH](MODBUS_REGISTERS.md#seth) [INFERRED].
* Writes to the "by BMS" registers are ignored while the matching enable
  ([PH02](MODBUS_REGISTERS.md#ph02)/[PH27](MODBUS_REGISTERS.md#ph27)/[PH28](MODBUS_REGISTERS.md#ph28)) is 0 [MB p.5].
* A request written while its enable is 0 is probably kept by the unit and
  starts once the enable is turned on [INFERRED; untested, `plans/todo.md`].

### 3.4 Setpoints

* [SEtC](MODBUS_REGISTERS.md#setc), [SEtH](MODBUS_REGISTERS.md#seth) and [PU01](MODBUS_REGISTERS.md#pu01) are only effective when a display is present or
  external probes are connected [MB p.6].
* [SEtC](MODBUS_REGISTERS.md#setc) is clamped to [PH07](MODBUS_REGISTERS.md#ph07)..[PH08](MODBUS_REGISTERS.md#ph08), [SEtH](MODBUS_REGISTERS.md#seth) to [PH09](MODBUS_REGISTERS.md#ph09)..[PH10](MODBUS_REGISTERS.md#ph10), [PU01](MODBUS_REGISTERS.md#pu01) to
  [PH29](MODBUS_REGISTERS.md#ph29)..[PH30](MODBUS_REGISTERS.md#ph30) [HB 5.3]. The reference unit shipped with limits that pin both temperature
  setpoints and narrow the humidity setpoint (§15); `Actual_Setpoint` read the
  pinned summer value [T2].
* Default [SEtH](MODBUS_REGISTERS.md#seth): 14.0 °C [HB 5.3, 6.1.2; FW]; the reference unit was
  delivered with it [T2]. The Modbus manual's 20.0 °C, with a range from 15.0 °C
  [MB p.6], does not fit the HRDS+; the owner settled this on 2026-12-25
  ([#114](https://github.com/mikopp/homeassistant-innova-hrds/issues/114)).

### 3.5 Fan speed

See [§9](#9-fan). In short: the display (manual) request and 0–10 V feed the
fan; the **highest** wins [HB 4.5, 6.2]. Both are scaled linearly into the
active mode's min–max band [HB 4.5, 6.2]. With neither a display nor a
voltage, the fan runs at the band minimum [T16, T18]. No register takes a fan speed from the BMS:
[PM20](MODBUS_REGISTERS.md#pm20) mirrors the manual request, and a value written to it has no effect
[HB 5.3; T23]. The only Modbus route proven is the band: raising the minimum above the
running speed raises it, lowering the minimum does not lower it
[T24–T26].

### 3.6 Persistence across a power cycle

* On the reference unit [PH01](MODBUS_REGISTERS.md#ph01) = 0 and [PH02](MODBUS_REGISTERS.md#ph02) = 1 survived a power cycle: the
  first Modbus ON took effect immediately afterwards, which an OFF-by-display
  priority ([PH01](MODBUS_REGISTERS.md#ph01) back at 1) or an ignored write ([PH02](MODBUS_REGISTERS.md#ph02) back at 0) would
  have prevented [T7; the reading of T7 is INFERRED]. [PH01](MODBUS_REGISTERS.md#ph01) and [HA00](MODBUS_REGISTERS.md#ha00) read 0
  in every dump and read-back over ten days of operation, so the unit does not
  reset them on its own [T40]. The other parameters were not observed directly
  [INFERRED].
* `Status_OnOff_byBMS` survives a power cycle: the unit came back in the
  on/off state it had [T30]. Whether `Status_Integ_byBMS` and
  `Status_Dehum_byBMS` survive is untested (neither was on at the power cycle)
  [`plans/todo.md`].
* The clock does not survive a long power cut (AL26) [HB 5.2.4].
* Parameters are held in non-volatile memory [T7, T30, T40]; a write-cycle
  limit is not documented anywhere [INFERRED that there is one].

---

## 4. State model

### 4.1 States

```mermaid
stateDiagram-v2
    [*] --> OFF
    OFF --> STANDBY: no source holds the unit OFF (3.1)
    STANDBY --> OFF: OFF from any source
    STANDBY --> STARTING: DEU or INT request (3.3)
    STARTING --> RUNNING: start sequence done (4.3)
    RUNNING --> STOPPING: all requests satisfied or withdrawn
    STOPPING --> STANDBY: stop sequence done (4.4)
    RUNNING --> OFF: OFF from any source (ramp down, then stop sequence)
    STANDBY --> STANDBY: anti-stagnation pulse V3V+PM (11.3)
    RUNNING --> BLOCKED: blocking alarm (12)
    STARTING --> BLOCKED: blocking alarm
    BLOCKED --> STANDBY: alarm cleared or reset
```

Sources: HB 2.7 (OFF, ON-standby, DEU, INT), HB 6.2–6.5 (sequences), HB 7.3
(alarms). `RUNNING` has the variants in §4.2.

### 4.2 Outputs per state

`R` variant. A non-`R` unit has no damper and fan; the rest is the same
[HB 2.7, 3.7.2; INFERRED for the controller outputs of a non-`R` unit].

| State | Damper / fan | Compressor | Internal valve | V3V + PM | `VMC` | Supply air | Source |
|-------|--------------|------------|----------------|----------|-------|------------|--------|
| OFF | closed / off | off | open | closed | open | untreated | [HB 2.7] |
| ON-standby | closed / off | off | open | closed, except anti-stagnation pulses | open | untreated; warmed or cooled if water flows through condenser and register without an external valve | [HB 2.7] |
| DEU (summer) | open / on, band [PF28](MODBUS_REGISTERS.md#pf28)..[PF10](MODBUS_REGISTERS.md#pf10) | on | open (heat to register) | open | closed | dry, slightly below room temperature [HB 3.8.5] (supply-air temperature not recorded) | [HB 2.6.1, 2.7, 6.2]; damper, fan, compressor, K4 and V3V + PM seen [T11, T12] |
| INT summer, [PU05](MODBUS_REGISTERS.md#pu05) = 1 | open / on, band [PF27](MODBUS_REGISTERS.md#pf27)..[PF09](MODBUS_REGISTERS.md#pf09) | on | **closed** (heat to water) | open | closed | dry and cold | [HB 2.6.1, 2.7, 6.2, 6.4] |
| Summer DEU/INT, water < [PU08](MODBUS_REGISTERS.md#pu08) | open / on | **off** (second step after [PU10](MODBUS_REGISTERS.md#pu10) if [PU09](MODBUS_REGISTERS.md#pu09) = 1) | open | open | closed | cooled and dried by the cold water | [HB 6.3]; internal valve [INFERRED from HB 6.4: only activated with the compressor on] |
| INT winter | open / on | **off** | open | open | closed | warmed only if the water is warm | [HB 2.6.2, 2.7, 4.5, 6.4] |
| BLOCKED (blocking alarm) | closed immediately | off | — | closed immediately | open (with the damper) | untreated | [HB 6.4, 6.5, 7.3; [V#202]] |

### 4.3 Start sequence

1. Request raised (any source) [HB 6.1].
2. External water valve V3V + pump PM open, damper opens, `VMC` closes
   [HB 6.4, 6.5, 4.5; [V#76] gives this order].
3. Fan starts after the damper pre-start time [PS01](MODBUS_REGISTERS.md#ps01) (§15) [HB 6.2, 6.5]. Seen:
   the fan came on 32 to 120 s after the damper opened, [PS01](MODBUS_REGISTERS.md#ps01) shipped at 90 s
   [T11].
4. Compressor starts [PE04](MODBUS_REGISTERS.md#pe04) (dehumidify) after the fan and only when the safety
   times allow: min off time [PE01](MODBUS_REGISTERS.md#pe01), min time between starts [PE03](MODBUS_REGISTERS.md#pe03) [HB 6.3]. It first runs at the
   start speed [PE28](MODBUS_REGISTERS.md#pe28) for [PE30](MODBUS_REGISTERS.md#pe30), then modulates [HB 6.3].
5. Commissioning note: at least **7 minutes** from activation to the first
   compressor start [HB 8.2]. Seen: the compressor came on 6.5 to 8 minutes after the request and 5 to 7
   minutes after the fan, so [PE04](MODBUS_REGISTERS.md#pe04) alone is not what held it [T11]; the second
   run gave 6.4 to 7.4 and 5 to 6 minutes [T18]. Over three runs the compressor
   came on 422 to 445 s after the damper was seen open, also when the previous
   compressor stop was only 18 minutes back and the previous start 58 minutes,
   with [PE01](MODBUS_REGISTERS.md#pe01) and [PE03](MODBUS_REGISTERS.md#pe03) long past: the hold counts from the request or the
   fan, not from the last compressor event, and `CmpStatus` reads OFF during
   it [T32]. The vendor: the manufacturer sets the wait with the safety
   parameters [PE01](MODBUS_REGISTERS.md#pe01) to [PE04](MODBUS_REGISTERS.md#pe04); hej.luft has asked whether they may be shortened
   [V#202]. Which of them it is, and from when it counts, is open [INFERRED; [#95](https://github.com/mikopp/homeassistant-innova-hrds/issues/95)].

The compressor does not start (step 4) while: a blocking alarm is active, a
time program blocks it, room T < [PU13](MODBUS_REGISTERS.md#pu13), or (summer) water < [PU08](MODBUS_REGISTERS.md#pu08) [HB 6.3].

### 4.4 Stop sequence

1. Request ends (all sources clear) [HB 6.3].
2. Compressor stops once its minimum on time [PE02](MODBUS_REGISTERS.md#pe02) has passed: it ramps down
   at [PE24](MODBUS_REGISTERS.md#pe24) to its minimum speed ([PE06](MODBUS_REGISTERS.md#pe06) / [PE21](MODBUS_REGISTERS.md#pe21)), then at [PE26](MODBUS_REGISTERS.md#pe26) to zero
   [[V#76]; HB 6.3]. On an OFF or a blocking alarm it ramps to the minimum speed
   at [PE25](MODBUS_REGISTERS.md#pe25) instead [HB 6.3].
3. V3V + PM stay open for the run-on [Pb01](MODBUS_REGISTERS.md#pb01) (§15), so water keeps flowing while the compressor ramps down [HB 6.4].
4. Fan runs on for [PF03](MODBUS_REGISTERS.md#pf03) at speed [PF26](MODBUS_REGISTERS.md#pf26), keeps its minimum run time [PF01](MODBUS_REGISTERS.md#pf01),
   and **in any case until V3V has closed** [HB 6.2].
5. Damper closes after the request has ended, the compressor is off and V3V
   has closed [HB 6.5]; the `VMC` contact opens with it [V#202].
6. After the valve closes, the anti-stagnation cycle starts counting [HB 6.4].
7. With [PU09](MODBUS_REGISTERS.md#pu09) second step active, the request counts as finished only after
   [PU10](MODBUS_REGISTERS.md#pu10) has passed since the compressor stopped; water keeps flowing
   meanwhile [HB 6.3].

Seen at 1-minute resolution [T19]: compressor in "Wait OFF" within 29 s of the
request ending; compressor off, V3V + PM closed and damper closed in the next
poll (within 61 s); the fan then in "Wait OFF" at 40 % ([PF26](MODBUS_REGISTERS.md#pf26) as shipped) with
the damper already closed, and off one poll later. A second stop ran the same
way, with the fan's run-on between two polls (50 % with the damper closed, off
at the next poll) and the compressor output down to 1 % when the status read
OFF [T36]. A stop by AL03 leaves the output falling for about 3 minutes after
the status reads OFF [T38]. The first anti-stagnation pulse: §11.3.

---

## 5. Decision procedure (agent-readable)

Pseudo-code of what the controller evaluates. Every line cites its source.
Names are parameter codes or register names from
[`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md).

```text
# ---------- on / off ----------
held_off_by =
    display    if PH01 == 1 and (display says OFF or no display present)   # HB 5.1, MB p.5; T2
    DI         if OFF/OFF contact open (per HB03) and not (PC12 == 1 and DEU/INT DI active)  # HB 4.5
    BMS        if PH02 == 1 and Status_OnOff_byBMS == 0                    # MB p.5
    scheduler  if PH03 == 1 and a time program says OFF                    # HB 5.2.4
    RTC        clock fault / clock rule                                    # MB p.9 (meaning of "OFF by RTC" INFERRED)
unit_on = no source holds it off                                           # MB p.5: OFF beats ON
# stored OFF: after PH01 1->0 and a power cycle the unit stayed "OFF by display" until a Modbus ON  # T7

# ---------- season ----------
if display present and PC11 == 0: season = display setting                 # HB 4.5, 5.2.4
elif PC05 == 2: season = auto (PC06: water or room probe; room: >PC09 summer, <PC10 winter)  # HB 5.3
else: season = E/I contact read through HB04 (4: open = summer, 3: open = winter)  # HB 4.5, MB p.6
# HB04 not in {3, 4} -> AL25                                               # MB p.6

# ---------- requests ----------
room_T, room_RH = from display (HA00) or AI2/AI3 probes (HA02/HA03), else none  # HB 6.7
deu_auto = room_RH available and hysteresis(room_RH, on > PU01+PU07, off < PU01)
           and not held_off(room_T < PU13, release > PU13+PU14)            # HB 6.1.1
           and (season == summer or PU02 != 0)                             # HB 5.3 PU02 (INFERRED that PU02 gates winter DEU this way)
int_auto = room_T available and (
             summer: hysteresis(room_T, on > SEtC+PF12, off < SEtC-PF12)
             winter: hysteresis(room_T, on < SEtH-PF12, off > SEtH+PF12))  # HB 6.1.2
INT = PG02 == 1 and (int_auto or INT_DI or (PH27 == 1 and Status_Integ_byBMS))   # HB 6.1.2, 6.1.3
DEU = deu_auto or DEU_DI or (PH28 == 1 and Status_Dehum_byBMS)
      or (season == summer and INT and PU05 == 1)                          # HB 6.1.1
# DehumRequest (1121) reads DEU; INT itself is not readable                # MB p.9

# ---------- outputs while unit_on and DEU or INT ----------
VMC = closed (same command as the damper output)                           # HB 4.5, [V#202]
V3V = PM = open  if season == summer (DEU or INT) or season == winter INT  # HB 6.4
           or (winter DEU and PU02 == 1)                                   # [V#202]; PU02 == 2 keeps it closed, not for the HRDS+
damper = open (R only)                                                     # HB 6.5
fan = on after PS01, band PF28..PF10 (DEU) or PF27..PF09 (INT)             # HB 6.2

compressor_wanted = (summer and INT and PU05 == 1) or DEU_DI or deu_auto
                    or (PH28 == 1 and Status_Dehum_byBMS)                  # HB 6.3
compressor_blocked = blocking alarm or time program or room_T < PU13       # HB 6.3 (no room_T: not vetoed at the shipped PU13, T15)
                     or (summer and water_T < PU08 and not PU09_step_due)  # HB 6.3
                     or (summer and AL03 and not (DEU only and PU03 == 1)) # HB 7.4
                     or safety times PE01/PE03 or fan not yet on for PE04  # HB 6.3
compressor = compressor_wanted and not compressor_blocked
# winter: HB 6.3 lists no winter case; compressor in winter only for DEU with PU02 != 0 (INFERRED)

internal_valve = closed if compressor and INT and season == summer else open   # HB 6.4
# K4 read 1 in standby on the reference unit; MB labels K4 1 = "Dehumidify" (open)  # T5 (standby), T11 (DEU), MB p.8

# ---------- protections, any time ----------
water_T < PA43 for PA42           -> AL16: fan off; clears > PA43 + PA44   # HB 7.4
summer, valve on, water_T > PC07 for PA16 -> AL03                          # HB 7.4
winter INT, valve on, water_T < PC08 for PA16 -> AL04                      # HB 7.4
```

---

## 6. Summer operation

| Request | Condition | What happens | Supply air | Source |
|---------|-----------|--------------|------------|--------|
| none | — | ON-standby (§4.2) | untreated | [HB 2.7] |
| DEU | water ≥ [PU08](MODBUS_REGISTERS.md#pu08) | Compressor; internal valve open | dry, slightly below room T; colder with a high flow or cold water | [HB 2.6.1, 2.7, 3.8.5] |
| DEU or INT | water < [PU08](MODBUS_REGISTERS.md#pu08) | **Passive cold-water path**: compressor stays off; cold water in the register cools and dries the air. If the request is still open after [PU10](MODBUS_REGISTERS.md#pu10) and [PU09](MODBUS_REGISTERS.md#pu09) = 1, the compressor joins as a second step; that step ends when the request is satisfied, water keeps flowing | cooled and dried, no compressor | [HB 6.3] |
| INT, [PU05](MODBUS_REGISTERS.md#pu05) = 1 | water ≥ [PU08](MODBUS_REGISTERS.md#pu08) | DEU is raised too; compressor on; internal valve **closed** | dry and cold | [HB 2.7, 6.1.1, 6.3, 6.4] |
| INT, [PU05](MODBUS_REGISTERS.md#pu05) = 0, no DEU | water ≥ [PU08](MODBUS_REGISTERS.md#pu08) | INT does not start the compressor; valve/pump and fan run; cooling by the water only | cooled by water only | [INFERRED from HB 6.1.1, 6.3, 6.4]; untested [`plans/todo.md`] |
| INT + DEU | water ≥ [PU08](MODBUS_REGISTERS.md#pu08) | Compressor on and a cooling request → internal valve **closed** | dry and cold | [HB 6.4]; untested |
| any | water > [PC07](MODBUS_REGISTERS.md#pc07) for [PA16](MODBUS_REGISTERS.md#pa16) while the valve is open | **AL03**: INT blocked, DEU blocked unless [PU03](MODBUS_REGISTERS.md#pu03) = 1; valve "sniffing" [Pb02](MODBUS_REGISTERS.md#pb02)/[Pb03](MODBUS_REGISTERS.md#pb03); clears below [PC07](MODBUS_REGISTERS.md#pc07) − [PA17](MODBUS_REGISTERS.md#pa17) | — | [HB 7.4]; MB p.7 says the compressor stops above [PC07](MODBUS_REGISTERS.md#pc07) and restarts 2 K below |

Notes:

* There is no cooling without dehumidification while the compressor runs:
  the evaporator always condenses [HB 2.6].
* The water source decides the mode: brine early in summer is often below
  [PU08](MODBUS_REGISTERS.md#pu08) → passive path; a heat pump in cooling mode delivers about 16–20 °C →
  compressor [INFERRED from HB 3.8.6, 6.3]; a heating-only circuit is too warm
  to take the heat → AL03 [INFERRED from HB 7.4].
* Neither the passive path nor [PU05](MODBUS_REGISTERS.md#pu05) = 0 has been seen on the reference unit
  [`plans/todo.md`].

Supply-air temperatures the vendor measured with a dehumidify request on,
evaporator at 5.8 °C, fan at 70 % and damper open; flow rates not given
[V#116]:

| Case | Air before the coil | Water inlet | Supply air |
|------|---------------------|-------------|------------|
| Dehumidifying, internal valve open, limited flow | 24.2 °C | 18.5 °C | 22.6 °C |
| Dehumidifying, internal valve open, much higher flow | 24.2 °C | 17.5 °C | 17.0 °C |
| Cooling, internal valve closed | 23.3 °C | 17.5 °C | 10.7 °C |

With a high flow the supply air reaches about the water inlet temperature or
slightly less. With the valve closed it is a few K above the evaporator, whatever
the flow [V#116].

Field report, not proof: on an HRDS+ 50 on brine with its own pump, 13.7 °C
brine at about 2 l/min cooled 290 m³/h from 23.0 to 18.9 °C without the
compressor [F#119]; at the lower ventilation stage the air gets too cold unless
the flow is reduced [F#156]. That a higher airflow gives warmer supply air is
[INFERRED].

## 7. Winter operation

| Request | Condition | What happens | Source |
|---------|-----------|--------------|--------|
| none | — | ON-standby; anti-stagnation pulses can blow cold air on brine | [HB 2.7, 3.8.7]; the pulses are seen hourly in ON-standby [T13] |
| INT ([PG02](MODBUS_REGISTERS.md#pg02) = 1) | water ≥ [PC08](MODBUS_REGISTERS.md#pc08) | **Heating support**: compressor off, both valves open, V3V+PM open, fan runs; warms only with warm water | [HB 2.6.2, 2.7, 4.5, 6.4] |
| INT | water < [PC08](MODBUS_REGISTERS.md#pc08) for [PA16](MODBUS_REGISTERS.md#pa16) | **AL04**: heating blocked, valve sniffing; clears above [PC08](MODBUS_REGISTERS.md#pc08) + [PA17](MODBUS_REGISTERS.md#pa17). MB: heating starts only above [PC08](MODBUS_REGISTERS.md#pc08) + 2 K | [HB 7.4; MB p.7] |
| INT automatic | room T < [SEtH](MODBUS_REGISTERS.md#seth) − [PF12](MODBUS_REGISTERS.md#pf12) | The unit heats by itself whenever a room temperature is available (§3.3) | [HB 6.1.2] |
| DEU | [PU02](MODBUS_REGISTERS.md#pu02) = 0 | No winter dehumidification | [HB 5.3 PU02; INFERRED that this also blocks DI/Modbus DEU] |
| DEU | [PU02](MODBUS_REGISTERS.md#pu02) = 1 "with water" | Winter dehumidification with V3V + PM open | [V#202] |
| DEU | [PU02](MODBUS_REGISTERS.md#pu02) = 2 "without water" | V3V + PM stay closed unless there is also an INT request. **Not for the HRDS+**, which never dehumidifies without water; meant for the older HRDS with an on/off compressor | [V#202] |
| any, brine circuit | — | Heating impossible; active winter DEU forbidden (coil freezing); switch the unit OFF in winter | [HB 3.8.7, 3.8.8] |

* [PC08](MODBUS_REGISTERS.md#pc08): the reference unit ships with a lower value than the handbook and
  the Modbus manual give (§15).
* Heating has not been seen on the reference unit [`plans/todo.md`].

## 8. Display and probe configurations

| Configuration | Required settings | Room T/H | Automatic DEU/INT | Setpoints act | Season owner | Source |
|---------------|-------------------|----------|-------------------|---------------|--------------|--------|
| CNU2 display (T+H) | [PH01](MODBUS_REGISTERS.md#ph01) = 1, [HA00](MODBUS_REGISTERS.md#ha00) = 6 | display's own sensors | yes | yes | display ([PC11](MODBUS_REGISTERS.md#pc11) = 0) or `E/I` ([PC11](MODBUS_REGISTERS.md#pc11) = 1) | [HB 5.1, 6.7, 8.1] |
| CNU2 display T only + external humidity | [HA00](MODBUS_REGISTERS.md#ha00) = 5, [HA03](MODBUS_REGISTERS.md#ha03) = 53/54 | display T, AI3 humidity | yes | yes | as above | [HB 6.7] |
| No display, external probes | [PH01](MODBUS_REGISTERS.md#ph01) = 0, [HA00](MODBUS_REGISTERS.md#ha00) = 0, [HA02](MODBUS_REGISTERS.md#ha02) = 45, [HA03](MODBUS_REGISTERS.md#ha03) = 53/54 | AI2 NTC 10 kΩ B3435, AI3 0–10 V or 4–20 mA | yes | yes | `E/I` or [HB04](MODBUS_REGISTERS.md#hb04) over Modbus | [HB 6.7; MB p.6]; untested |
| **Headless** (no display, no probes) | [PH01](MODBUS_REGISTERS.md#ph01) = 0, [HA00](MODBUS_REGISTERS.md#ha00) = 0, [HA02](MODBUS_REGISTERS.md#ha02) = [HA03](MODBUS_REGISTERS.md#ha03) = 0 | none | **no** — only `DEU`/`INT` inputs and Modbus requests | **no** | `E/I` or [HB04](MODBUS_REGISTERS.md#hb04) | [HB 5.1, 8.1; MB p.6]; reference unit [T2, T3, T7] |
| Display configured, none fitted | [PH01](MODBUS_REGISTERS.md#ph01) = 1 | — | — | — | — | Unit stays "OFF by display" [HB 5.1; T2] |

Observations and consequences:

* Unwired analog inputs read a sentinel word (`0x8004`), not 0; the factory
  water and evaporator probes read real values [T3]. Details:
  [`MODBUS_REGISTERS.md` §5.4](MODBUS_REGISTERS.md#54-sensors-and-probes).
* Probe alarms AL28 (room T) / AL34 (room RH) are meant to fire when a
  configured source is missing [HB 7.3]. On the headless reference unit,
  "OFF by display", none were set [T4], and none appeared once the
  unit was ON and dehumidifying [T15].
* [PU13](MODBUS_REGISTERS.md#pu13) with no room temperature: the interlock did not veto a Modbus dehumidify request on the
  reference unit at its shipped [PU13](MODBUS_REGISTERS.md#pu13) [T15]. Whether it vetoes at the
  handbook default, or a DI request, is untested [`plans/todo.md`]. Values: §15.
* The outdoor probe (`AI_Toutdoor`) only drives free cooling/heating, and
  only when [PG03](MODBUS_REGISTERS.md#pg03) = 1 [HB 5.3 PG03]. Free cooling acts through a "Bypass
  Free-Cooling/Free-Heating" relay output, one of the allocatable outputs
  [HB 5.3]; [INFERRED] that a standard HRDS+ has no such bypass wired. The reference unit ships with [PG03](MODBUS_REGISTERS.md#pg03) on and no outdoor probe (§15).
* Exhaust and discharge probes are display-only [INFERRED from HB 6, which
  uses neither]. Without them the unit has no reading of the air it supplies:
  on the reference unit [502](MODBUS_REGISTERS.md#reg-502) and [503](MODBUS_REGISTERS.md#reg-503) read the sentinel while dehumidifying, so
  the reheat (§2.2) is not seen from the unit [T18].
* Old CNU display ([HA00](MODBUS_REGISTERS.md#ha00) = 1/2): the reference unit shipped with the old-CNU value without any display (§15).

## 9. Fan

### 9.1 Bands and sources

* Active band: DEU [PF28](MODBUS_REGISTERS.md#pf28)..[PF10](MODBUS_REGISTERS.md#pf10), INT [PF27](MODBUS_REGISTERS.md#pf27)..[PF09](MODBUS_REGISTERS.md#pf09); defaults and shipped values in §15 [HB 6.2; MB p.7].
  hej.luft has set the minimum [PF27](MODBUS_REGISTERS.md#pf27) / [PF28](MODBUS_REGISTERS.md#pf28) to 30 % at commissioning without problems [VC].
  The band is set at commissioning; the display's fan setting then runs
  0–100 % within it [HB 5.2].
* Sources during DEU and INT: the display's manual request (fan screen, steps
  [PF11](MODBUS_REGISTERS.md#pf11), [1114](MODBUS_REGISTERS.md#reg-1114)) and the 0–10 V potentiometer on `FAN+` ([1116](MODBUS_REGISTERS.md#reg-1116), raw [507](MODBUS_REGISTERS.md#reg-507),
  calibrated by [PM88](MODBUS_REGISTERS.md#pm88), −10…10 %, default 0), each placed in the active band;
  the higher wins [HB 4.5, 5.3, 6.2]. During INT, [PF31](MODBUS_REGISTERS.md#pf31) = 0 or 2 adds the
  room temperature: the speed steps by [PF11](MODBUS_REGISTERS.md#pf11) every [PF13](MODBUS_REGISTERS.md#pf13) s outside the dead
  band [PF12](MODBUS_REGISTERS.md#pf12) ([1112](MODBUS_REGISTERS.md#reg-1112)); it needs a room temperature probe [HB 5.3 PF11–PF13,
  PF31].
  * Further fan requests in the register map, which HB 6.2 does not describe
    as sources during DEU or INT: the time bands [FSC](MODBUS_REGISTERS.md#fsc)/[FSE](MODBUS_REGISTERS.md#fse)/[FSN](MODBUS_REGISTERS.md#fsn) ([1115](MODBUS_REGISTERS.md#reg-1115)),
    whose range the handbook gives as the ventilation band [PF07](MODBUS_REGISTERS.md#pf07)..[PF08](MODBUS_REGISTERS.md#pf08);
    air quality ([1113](MODBUS_REGISTERS_UNUSED.md#reg-1113), [PF15](MODBUS_REGISTERS_UNUSED.md#pf15)–[PF19](MODBUS_REGISTERS_UNUSED.md#pf19)); a digital input with function 19/20 at
    [PF23](MODBUS_REGISTERS.md#pf23) (below) [HB 5.3; MB p.14–15].
  * Manual and potentiometer act during DEU, and during INT with [PF31](MODBUS_REGISTERS.md#pf31) ≠ 0
    [HB 6.2]. On the reference unit, in standby: no display, [1116](MODBUS_REGISTERS.md#reg-1116) = 0, [507](MODBUS_REGISTERS.md#reg-507)
    reads `0x7FFA` like the unwired inputs (MODBUS_REGISTERS §5.4), [PH03](MODBUS_REGISTERS.md#ph03) = 0
    [T2, T3]; [1112](MODBUS_REGISTERS.md#reg-1112) = 0 through the DEU runs [T16, T18]. [INFERRED] from
    HB 6.2: during DEU no source asks for more than the minimum, which is why
    the fan runs at [PF28](MODBUS_REGISTERS.md#pf28) [T16, T18].
  * **0–10 V:** a position scaled linearly into the band, 0 V = minimum,
    10 V = maximum [HB 4.5, 6.2]. Not tested.
  * **Manual (display) request:** scaled linearly into the band as well
    [HB 6.2].
  * The position in the band can only be set by the display or the voltage. The
    reference unit has neither, so it runs at the band minimum [T16, T18]; the
    fan does not stop on request 0. The owner settled this reading on
    2026-12-25.
  * What the reference unit shows without a request: [PM20](MODBUS_REGISTERS.md#pm20) and [1114](MODBUS_REGISTERS.md#reg-1114)
    read the resulting speed, 0 before the start and the minimum after it
    [T16, T22]. A minimum raised during a run raises the fan [T25], a lowered
    one leaves it where it is [T24, T26]; no source says why. The scaling
    itself was not tested, neither with a display nor with a voltage.
* The Modbus map has one read-only register per request: integration
  `FanIntegration_Request` ([1112](MODBUS_REGISTERS.md#reg-1112)), air quality ([1113](MODBUS_REGISTERS_UNUSED.md#reg-1113)), manual / display
  ([1114](MODBUS_REGISTERS.md#reg-1114)), time bands ([1115](MODBUS_REGISTERS.md#reg-1115)), potentiometer ([1116](MODBUS_REGISTERS.md#reg-1116)), each 0–100 % [MB p.14–15].
  The output is the highest of the manual and potentiometer requests, and
  during INT of the temperature request ([PF31](MODBUS_REGISTERS.md#pf31)), within the band [HB 5.3, 6.2];
  the handbook does not say how [1113](MODBUS_REGISTERS_UNUSED.md#reg-1113) and [1115](MODBUS_REGISTERS.md#reg-1115) combine with them [HB 6.2]. The time-band request follows the
  setpoints [FSC](MODBUS_REGISTERS.md#fsc)/[FSE](MODBUS_REGISTERS.md#fse)/[FSN](MODBUS_REGISTERS.md#fsn) ([1595](MODBUS_REGISTERS.md#reg-1595)–[1597](MODBUS_REGISTERS.md#reg-1597)) only with time programs on ([PH03](MODBUS_REGISTERS.md#ph03))
  [MB p.18; INFERRED from HB 5.2.4]; [PF23](MODBUS_REGISTERS.md#pf23) ([1660](MODBUS_REGISTERS.md#reg-1660)) is the speed forced by a
  digital input [MB p.20].
* **No register takes a fan-speed request from the BMS.** The "by BMS"
  registers are on/off, DEU, INT and holiday only [MB p.5, p.14–15]; the vendor
  confirms that the speed cannot be set over Modbus, only the minimums
  ([1852](MODBUS_REGISTERS.md#reg-1852), [1853](MODBUS_REGISTERS.md#reg-1853)) raised [V#132]. The
  Modbus function enables are [PH01](MODBUS_REGISTERS.md#ph01), [PH02](MODBUS_REGISTERS.md#ph02), [PH27](MODBUS_REGISTERS.md#ph27) and [PH28](MODBUS_REGISTERS.md#ph28)
  (and [HA00](MODBUS_REGISTERS.md#ha00) for the probe source); none concerns the fan, and without an
  enable the unit ignores the written register [MB p.5]. [PM20](MODBUS_REGISTERS.md#pm20)
  ([1614](MODBUS_REGISTERS.md#reg-1614)) is listed R/W in the raw parameter table [MB p.18], but the
  handbook defines it as "Einstellung der Zuluftventilator-Geschwindigkeit
  via Display (read only)" [HB 5.3], and the Modbus fan chapter lists only
  the bands and the read-only requests [MB p.7]. The unit sets [PM20](MODBUS_REGISTERS.md#pm20) itself
  [T22]. A value written to it inside the band is acknowledged and read back
  as the unit's own value [T23], even at reads 0.5 s apart [T28]; one below
  the band minimum is refused with exception 04 [T27]. [INFERRED] the unit
  checks a write against the active band's limits and then keeps its own
  request. Whether a display unit takes a Modbus write is not known.
* **Forced fan by a digital input.** [PF23](MODBUS_REGISTERS.md#pf23) ([1660](MODBUS_REGISTERS.md#reg-1660), handbook default
  70 %) is the supply fan speed while a digital input is active that has the
  input function 19 (normally closed) or 20 (normally open) "Fans forced by DI"
  [HB 5.3 [PF23](MODBUS_REGISTERS.md#pf23) and input functions]. The state shows in `Packed_logicDI2`
  ([258](MODBUS_REGISTERS.md#reg-258)) bits 2–3 "Forced fan" [MB p.13]. [HA02](MODBUS_REGISTERS.md#ha02) and [HA03](MODBUS_REGISTERS.md#ha03) accept 0–60
  [HB 5.3], so 19 and 20 are allowed by range; that the function works on the
  analog terminals M2 and M3, and whether a forced fan needs a request or
  opens the damper, are untested [INFERRED].
* What Modbus can change is the band: "Dieser Arbeitsbereich des Lüfters kann
  in den Geräte-Einstellungen oder per Modbus individuell … konfiguriert
  werden" [HB 4.5]. Seen on the reference unit during a DEU run:
  * [PF28](MODBUS_REGISTERS.md#pf28) 50 → 45: output and [PM20](MODBUS_REGISTERS.md#pm20) stayed at 50 % [T24].
  * [PF28](MODBUS_REGISTERS.md#pf28) 45 → 55: output and [PM20](MODBUS_REGISTERS.md#pm20) read 55 % in the same poll (≤ 60 s)
    [T25].
  * [PF28](MODBUS_REGISTERS.md#pf28) 55 → 50: output and [PM20](MODBUS_REGISTERS.md#pm20) stayed at 55 % [T26].

  So a raised minimum pushes a running fan up; a lowered one leaves it where
  it is. [INFERRED] from the clamp: lowering the maximum ([PF10](MODBUS_REGISTERS.md#pf10), [PF09](MODBUS_REGISTERS.md#pf09))
  below the running speed pulls it down, and restoring the band afterwards
  keeps the new speed until the request ends (as T26 does for the minimum).
  Open: whether the change jumps or ramps in [PF11](MODBUS_REGISTERS.md#pf11) steps (the polls were
  60 s apart), whether [PF27](MODBUS_REGISTERS.md#pf27) acts the same during INT, and whether the next
  run starts at a changed [PF28](MODBUS_REGISTERS.md#pf28)
  ([`plans/fan-speed-tests.md`](../../plans/fan-speed-tests.md)).
  [PF28](MODBUS_REGISTERS.md#pf28)/[PF10](MODBUS_REGISTERS.md#pf10)/[PF27](MODBUS_REGISTERS.md#pf27)/[PF09](MODBUS_REGISTERS.md#pf09) are EEPROM parameters (§3.6).
* Display manual control works while no time programs are enabled ([PH03](MODBUS_REGISTERS.md#ph03))
  and a DEU request, or an INT request with [PF31](MODBUS_REGISTERS.md#pf31) ≠ 0, is active [HB 6.2]. [PF31](MODBUS_REGISTERS.md#pf31) = 0: INT fan follows the
  room temperature ([PF12](MODBUS_REGISTERS.md#pf12), [PF13](MODBUS_REGISTERS.md#pf13)) [HB 5.3 PF31].
* [PF07](MODBUS_REGISTERS.md#pf07)..[PF08](MODBUS_REGISTERS.md#pf08) ("VMC" band) bounds the post-run speed [PF26](MODBUS_REGISTERS.md#pf26) [HB 5.3 PF26] and is
  the range of the time-band setpoints [FSC](MODBUS_REGISTERS.md#fsc)/[FSE](MODBUS_REGISTERS.md#fse)/[FSN](MODBUS_REGISTERS.md#fsn) [HB 5.3]. The HRDS+ has
  no ventilation-only mode with its fan [HB 2.7].
* Read-backs: `outAO_SupplyFan` (actual output), `actRPMsupplyFan`,
  `SupplyFan_ManualRequest` (display's request), `SupplyFan_RemoteRequest`
  (potentiometer) [MB p.7, p.8, p.15]. On the reference unit `outAO_SupplyFan`
  followed the fan (50 % while it ran) [T16]. Only `outAO_SupplyFan` is the
  speed the fan gets: the fan screen, and so [PM20](MODBUS_REGISTERS.md#pm20)/[1114](MODBUS_REGISTERS.md#reg-1114), is not changed by
  the potentiometer request [HB 6.2]. Whether [1116](MODBUS_REGISTERS.md#reg-1116) holds the raw 0–10 V
  percentage or the value scaled into the band is open [INFERRED].
* `actRPMsupplyFan` needs a tachometer signal on an input: input function 45
  ("AI: Return/room temp. / DI: Tachometer signal supply fan") or 46 (return
  fan) [HB 5.3, input functions]. No input of the reference unit is allocated
  to either [T21], and [1117](MODBUS_REGISTERS.md#reg-1117) read 0 with the fan running [T16, T18]: the 0 is
  the unit's value, not a wrong read. The speed-sensor alarm ([PA23](MODBUS_REGISTERS_UNUSED.md#pa23)..[PA25](MODBUS_REGISTERS_UNUSED.md#pa25))
  can then not act either [INFERRED].
* The unit writes the manual request itself: [PM20](MODBUS_REGISTERS.md#pm20) and the display request
  went from 0 to [PF28](MODBUS_REGISTERS.md#pf28) (50 %) in the poll in which the fan started and back
  to 0 when the request ended, with no write from the BMS [T16, T22], and
  followed a raised [PF28](MODBUS_REGISTERS.md#pf28) [T25]. A value written to [PM20](MODBUS_REGISTERS.md#pm20) had no effect
  [T23] and never showed in a read [T28].

### 9.2 Timing

* Starts [PS01](MODBUS_REGISTERS.md#ps01) after the damper opens [HB 6.2].
* Minimum run time [PF01](MODBUS_REGISTERS.md#pf01), run-on [PF03](MODBUS_REGISTERS.md#pf03) at [PF26](MODBUS_REGISTERS.md#pf26), and always until V3V is
  closed [HB 6.2].
* AL16 (water antifreeze) stops the fan [HB 7.3].
* States Disabled / OFF / Wait ON / ON / Wait OFF (run-on) / Alarm
  (overheating or speed sensing) [HB 6.2].
* The fan turns in ON and in Wait OFF, the run-on at [PF26](MODBUS_REGISTERS.md#pf26) (40 % seen,
  [T19]). The handbook has Wait ON as the wait before the start [HB 6.2]. On
  the reference unit `SupplyFan_Status` read OFF and `outAO_SupplyFan` 0 at
  every poll between the damper opening and the fan starting, up to 61 s after
  the damper was seen open, and never read Wait ON [T35]. A shorter Wait ON
  between polls is not excluded [`plans/todo.md`].
* Nothing over Modbus switches the fan by itself: it starts and stops with
  the DEU / INT requests (§9.3), and [PM20](MODBUS_REGISTERS.md#pm20) does not hold a speed [T23, T27,
  T28] [INFERRED from the register map: no other fan command exists].

### 9.3 Recirculation is coupled to every request (`R` variant)

* Every DEU and INT request opens the damper and runs the fan; only OFF /
  ON-standby has the damper closed [HB 2.7, 6.5]. Seen for DEU on the
  reference unit [T11]; INT is untested.
* "Ohne Umluft" is the hardware variant, not an operating mode [HB 2.1, 2.8,
  3.7.2].
* Vendor: "whenever the compressor runs, recirculation is active" [V#44];
  dehumidification is strictly coupled to recirculation; start order water
  valve, damper and VMC, then fan after a delay, then compressor [V#76];
  setting the fan to 0 does not help, the damper opens anyway [V#78].
* **The recirculated air cools the inverter.** On an `R` unit the inverter's
  heat sink sits in the recirculation section, and it always gets air because
  recirculation always runs with the compressor [V#44]. The MVHR air cools the
  other electronics "slightly" [V#44]. Whether the compressor may run
  without the recirculated air is open: running without recirculation is
  "eigentlich nicht vorgesehen" (not really intended), and the vendor names no
  supported way to switch it off [V#202], only a user's workaround
  that reallocates the outputs [V#205]
  ([#96](https://github.com/mikopp/homeassistant-innova-hrds/issues/96)).
* **No register shows the inverter's temperature**, and no alarm for it is
  documented [MB, HB 7.4], so nothing over Modbus could guard such a run.
* **Whether an output can be reallocated ([HC03](MODBUS_REGISTERS.md#hc03), [HC04](MODBUS_REGISTERS.md#hc04),
  [HD01](MODBUS_REGISTERS.md#hd01)) while the unit runs is open.** The vendor is not
  sure; it may need an off/on cycle [V#78]; at the display the manufacturer menu
  with these parameters opens only while the unit is OFF [HB 5.3].
* No register selects "dehumidify without recirculation" [MB].
* No single register reports "recirculating": recirculation is the damper
  output ([1134](MODBUS_REGISTERS.md#reg-1134)) on with the fan running. `FanIntegration_Request` ([1112](MODBUS_REGISTERS.md#reg-1112))
  stayed 0 throughout two recirculating dehumidify runs [T16, T18].
* When the fan started, the MVHR's constant-flow supply dropped from 163 to
  115 m³/h for about a minute and then recovered [T18]: the running
  recirculation fan changes the pressure in the MVHR supply duct.
* Relay DO1 can be allocated to the recirculation damper as NO
  ([HD01](MODBUS_REGISTERS.md#hd01) = 10) or NC (9) [HB 5.3].
* With the damper open and the fan slow or stopped, the recirculation inlet is
  connected to the supply chamber; if the inlet is teed into the MVHR extract
  duct, supply air short-circuits into the extract [INFERRED from HB 3.7.1
  airflow layout]. A backdraft valve in that branch prevents it [INFERRED].
* AL11 (low pressure / frost thermostat) remains the compressor's guard
  against too little airflow [HB 6.3, 7.4].

### 9.4 Non-`R` variant

No own fan; airflow comes from the MVHR only [HB 3.7.2]. The inverter's heat
sink sits permanently in that airflow [V#44]. The `VMC` contact can raise the MVHR speed during requests [HB 4.5]. That this proves the
refrigerant circuit works on MVHR flow alone follows from the design
[HB 3.7.2]; what a non-`R` controller reports for fan and damper is
[INFERRED], no unit read.

## 10. Compressor

* Turns on for: summer INT with [PU05](MODBUS_REGISTERS.md#pu05) = 1, `DEU` input, room RH >
  [PU01](MODBUS_REGISTERS.md#pu01) + [PU07](MODBUS_REGISTERS.md#pu07), Modbus DEU with [PH28](MODBUS_REGISTERS.md#ph28) = 1 [HB 6.3].
* Turns off when all hold: INT satisfied (with [PU05](MODBUS_REGISTERS.md#pu05) = 1), `DEU` input
  inactive, room RH < [PU01](MODBUS_REGISTERS.md#pu01), Modbus DEU cleared [HB 6.3].
* Does not start with: a blocking alarm, a blocking time program, room T <
  [PU13](MODBUS_REGISTERS.md#pu13), summer water < [PU08](MODBUS_REGISTERS.md#pu08) [HB 6.3].
* Modulation: incremental neutral-zone control on the evaporator temperature:
  above [PU11](MODBUS_REGISTERS.md#pu11) + [PU12](MODBUS_REGISTERS.md#pu12) step up by [PE08](MODBUS_REGISTERS.md#pe08) every [PE09](MODBUS_REGISTERS.md#pe09), below [PU11](MODBUS_REGISTERS.md#pu11) − [PU12](MODBUS_REGISTERS.md#pu12) step
  down [HB 6.3]. Output limits: DEU [PE06](MODBUS_REGISTERS.md#pe06)..[PE07](MODBUS_REGISTERS.md#pe07), INT [PE21](MODBUS_REGISTERS.md#pe21)..[PE22](MODBUS_REGISTERS.md#pe22) [HB 6.3].
* Inverter: start speed [PE28](MODBUS_REGISTERS.md#pe28) for [PE30](MODBUS_REGISTERS.md#pe30); below
  [PE28](MODBUS_REGISTERS.md#pe28) for longer than [PE32](MODBUS_REGISTERS.md#pe32) → off; ramps [PE24](MODBUS_REGISTERS.md#pe24)/[PE25](MODBUS_REGISTERS.md#pe25)/[PE26](MODBUS_REGISTERS.md#pe26) (enabled by
  [PE33](MODBUS_REGISTERS.md#pe33)) [HB 6.3].
* Speed limits: 100 % output stands for [PE27](MODBUS_REGISTERS.md#pe27) = 115 rps [HB 6.3; [V#91]]. The
  vendor's table [V#91]:

  | Output | Speed | What | Parameter |
  |--------|-------|------|-----------|
  | 100 % | 115 rps | Reference maximum | [PE27](MODBUS_REGISTERS.md#pe27) |
  | 69.5 % | 80 rps | Level 2, upper design limit | [PE29](MODBUS_REGISTERS.md#pe29) |
  | 68 % | 78.2 rps | Maximum of the HRDS+ 50 | [PE07](MODBUS_REGISTERS.md#pe07), [PE22](MODBUS_REGISTERS.md#pe22) |
  | 55 % | 63.3 rps | Maximum of the HRDS+ 30 | [PE07](MODBUS_REGISTERS.md#pe07), [PE22](MODBUS_REGISTERS.md#pe22) |
  | 45.2 % | 52 rps | Level 1, start speed | [PE28](MODBUS_REGISTERS.md#pe28) |
  | 20 % | 23 rps | Minimum of both sizes | [PE06](MODBUS_REGISTERS.md#pe06), [PE21](MODBUS_REGISTERS.md#pe21) |
  | 13 % | 15 rps | Lower design limit | — |

  * Never go above 69.5 % (80 rps), the limit in the compressor's data sheet
    [V#91].
  * The HRDS+ 30 is limited to 55 % because its coils are much smaller, which
    can become marginal at low airflow [V#91].
  * [PE07](MODBUS_REGISTERS.md#pe07) and [PE22](MODBUS_REGISTERS.md#pe22) can be lowered to limit the output (the unit gets
    quieter). The vendor recommends 46 to 69.5 % [V#198]: the compressor goes
    to 45.2 % at every start to secure its oil lubrication quickly [V#116].
  * [PE27](MODBUS_REGISTERS.md#pe27) and [PE28](MODBUS_REGISTERS.md#pe28) are fixed values chosen for this compressor and
    must not be changed [V#198].
  * [PE29](MODBUS_REGISTERS.md#pe29) is a fixed value like [PE28](MODBUS_REGISTERS.md#pe28). Level 2
    is not used on the HRDS units [V#200], so [PE31](MODBUS_REGISTERS_UNUSED.md#pe31) should have no effect
    [INFERRED]. The handbook describes a hold at [PE29](MODBUS_REGISTERS.md#pe29) for [PE31](MODBUS_REGISTERS_UNUSED.md#pe31)
    [HB 6.3]; the owner decided on 2026-12-25 to follow the vendor. Not tested.
  * [PE06](MODBUS_REGISTERS.md#pe06) and [PE21](MODBUS_REGISTERS.md#pe21) are the lower limit of the modulation: the
    compressor does not run slower, even when less is needed. The vendor
    recommends 20 to 40 %. The data sheet allows 15 rps (13 %) under ideal
    conditions, but that is neither recommended nor released: the oil supply
    and oil return are at risk [V#198].
  * At 20 % the compressor can vibrate a little, depending on how the unit is
    mounted; the vendor set 30 % on one installation to make it run smoother
    [V#198].
* Safety times [PE01](MODBUS_REGISTERS.md#pe01) min off, [PE02](MODBUS_REGISTERS.md#pe02) min on, [PE03](MODBUS_REGISTERS.md#pe03) min between starts,
  [PE04](MODBUS_REGISTERS.md#pe04) fan-to-compressor delay [HB 6.3].
* No active defrost; a frost thermostat on the low-pressure input stops the
  compressor via AL11 [HB 6.3].
* The minimum airflow is set by icing of the evaporator, not by the condenser,
  which is cooled by water. Icing only comes at very low airflow, because the
  compressor can reduce its output far ([hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details); [V#341]).
* Commissioning check: after at least 10 minutes of compressor operation in
  DEU the evaporator should settle at 5.0–7.0 °C. If it stays above, the
  water/brine flow is too low, the water/brine too warm, or the airflow too
  high for the unit; remedies are more flow, colder water, or less air (for
  example a lower recirculation-fan maximum [PF09](MODBUS_REGISTERS.md#pf09)/[PF10](MODBUS_REGISTERS.md#pf10)) [HB 8.2]. The
  reference unit settled at 6.3 to 6.7 °C [T18].
* Status values Disabled / Alarm / Manual / OFF / Wait ON / Wait OFF / ON
  [HB 6.3]. Read back `CmpStatus` and `outAO_Cmp` [MB p.8, p.9].
* Wait ON is the minimum off time: with the request still on, the status reads
  Wait ON for about 5 minutes ([PE01](MODBUS_REGISTERS.md#pe01)) after a compressor stop, then ON. Starts
  came less than [PE03](MODBUS_REGISTERS.md#pe03) after a stop, so [PE03](MODBUS_REGISTERS.md#pe03) is not counted from the stop;
  the shortest start-to-start was 361 to 480 s [T33].
* It stops by itself during a long request: 92, 94 and 93 minutes after each
  start, with no alarm, at 24 to 31 % output, and restarts about 6 minutes
  later; the evaporator rises to about 15 °C in between [T34]. [PE32](MODBUS_REGISTERS.md#pe32) counts
  minutes [HB 5.3] and reads 90 there [T34]; it switches the compressor off
  after that long below [PE28](MODBUS_REGISTERS.md#pe28) [HB 6.3]. That this is what stops it
  fits the times but was not measured against the speed [INFERRED].
* Seen on the reference unit [T12]: output 15.7 %, then 32.8 %, then 44.0 %
  (about the [PE28](MODBUS_REGISTERS.md#pe28) step against [PE27](MODBUS_REGISTERS.md#pe27)); the evaporator fell from 18 °C to
  −3.1 °C in two polls; the output then stepped down about 6 % per minute
  (the handbook's [PE08](MODBUS_REGISTERS.md#pe08)/[PE09](MODBUS_REGISTERS.md#pe09) defaults are 1 % every 10 s) and the evaporator
  settled on [PU11](MODBUS_REGISTERS.md#pu11) a few minutes later at about 25 % output. AL11 stayed
  clear. The MVHR supplied about 100 m³/h on its lowest preset throughout.
  In the second run, with the MVHR at 140 to 163 m³/h, the same start dipped
  further, to −9.6 °C, and settled on [PU11](MODBUS_REGISTERS.md#pu11) at 27 % within 6 minutes [T18]: the
  dip is the start transient, not too little airflow.

## 11. Water circuit

### 11.1 Internal valve (relay K4)

* Compressor off → deactivated; compressor for dehumidification only →
  deactivated; compressor on **and** a cooling request → activated [HB 6.4].
* In hydraulic terms: "open" (water through condenser and register) in
  OFF/standby, DEU and winter INT; "closed" (condenser only) in summer INT
  [HB 2.7].
* **Read-back conflict.** The reference unit read `outDO_WaterCond` ([1124](MODBUS_REGISTERS.md#reg-1124)) =
  1 (ON) and `Packed_DO1` bits 12–13 = 1 in standby [T5], where HB 6.4 says
  "deactivated". The Modbus manual annotates those `Packed_DO1` bits
  "0 = Integration, 1 = Dehumidify" [MB p.8]. Reading: `1` means the
  dehumidify/open position, which is also the standby position [INFERRED].
  It read 1 as well while dehumidifying with the compressor on [T11], as
  expected for the open position. Not yet read while cooling ([#92](https://github.com/mikopp/homeassistant-innova-hrds/issues/92)).
  The vendor assumes, without having checked, that [1124](MODBUS_REGISTERS.md#reg-1124) follows those bits,
  so 0 while cooling; he also says that K4, being NC, is in the cooling position
  when it is **not** driven [V#202]. That is the opposite of HB 6.4, which
  activates it for cooling: **the sources differ** on which position is the
  driven one.
  The vendor's user-menu screenshot of an idle unit (no request, compressor
  off) shows "H2O Cond. Valve ON" too [V#68]; the output is allocated as
  "water condensation valve NC" ([HD04](MODBUS_REGISTERS.md#hd04) = 13) [HB 5.3; FW].
* With the unit OFF or in standby the valve is in the open position, so warm
  water circulating through the unit warms the ventilation air that passes
  it, unless an external valve on V3V closes the circuit [[V#186]; HB 2.7].

### 11.2 External valve V3V and pump PM (relay K5)

* Open (one output) on a summer DEU/INT request and a winter INT request
  [HB 6.4, 4.5]. Not opened in standby except the anti-stagnation pulses
  [HB 2.7]. Seen opening with a summer DEU request [T11] and as the periodic
  pulses [T13].
* Run-on [Pb01](MODBUS_REGISTERS.md#pb01) after the request ends [HB 6.4].
* A pump wired to `PM` starts with a request and the [1126](MODBUS_REGISTERS.md#reg-1126) read-back follows
  [T10].
* Closed immediately on a blocking alarm [HB 6.4].
* Not configured (output disabled) means the unit cannot drive a pump
  [MB p.15 "Disable"; INFERRED consequence]. The reference unit ships with [HD05](MODBUS_REGISTERS.md#hd05) allocating the water valve (§15).

### 11.3 Anti-stagnation and sniffing

* General anti-stagnation: always enabled; after the valve closes, wait [Pb08](MODBUS_REGISTERS.md#pb08) (minutes, as the handbook's parameter table gives it) then open
  for [Pb07](MODBUS_REGISTERS.md#pb07) (seconds); also one cycle of [Pb07](MODBUS_REGISTERS.md#pb07) when the unit is switched on
  [HB 6.4]. Seen with the shipped [Pb07](MODBUS_REGISTERS.md#pb07)/[Pb08](MODBUS_REGISTERS.md#pb08): valve and pump open for about a
  minute, stay shut for the [Pb08](MODBUS_REGISTERS.md#pb08) wait counted from the valve closing, and
  repeat, while the unit is ON-standby; the switch-on pulse is a little longer
  [T13]. After a request the first pulse came about 2 hours after the valve
  closed, then hourly again [T20]; after a stop by AL03 and one sniffing pulse
  it came about 1 hour after that pulse [T37]. Why the first differs is open
  [`plans/todo.md`].
* While the unit is OFF there is no pulse: none in 8.5 hours of `off_by_bms`,
  while the same unit pulsed hourly when ON [T14], and none in the seven days
  of `off_by_bms` after that [T37]. That agrees with HB 2.7
  (lists it under ON) and HB 3.8.7 (recommends OFF to avoid cold bursts on
  brine), not with the wording "independent of operation" in HB 4.5.
* Sniffing on AL03 (summer) / AL04 (winter): wait [Pb03](MODBUS_REGISTERS.md#pb03), open [Pb02](MODBUS_REGISTERS.md#pb02), repeat
  until the alarm clears during an open phase [HB 6.4].

### 11.4 Water temperature thresholds (summary)

| Threshold | Effect | Source |
|-----------|--------|--------|
| [PA43](MODBUS_REGISTERS.md#pa43) for [PA42](MODBUS_REGISTERS.md#pa42), clear at [PA43](MODBUS_REGISTERS.md#pa43) + [PA44](MODBUS_REGISTERS.md#pa44) | AL16, fan off | [HB 7.4] |
| [PU08](MODBUS_REGISTERS.md#pu08), summer | Below: no compressor (passive path) | [HB 6.3] |
| [PC08](MODBUS_REGISTERS.md#pc08), winter | Below for [PA16](MODBUS_REGISTERS.md#pa16): AL04, heating blocked | [HB 7.4] |
| [PC07](MODBUS_REGISTERS.md#pc07), summer | Above for [PA16](MODBUS_REGISTERS.md#pa16): AL03, INT (and DEU unless [PU03](MODBUS_REGISTERS.md#pu03)) blocked | [HB 7.4] |

On a brine circuit the risk is on the air side: with brine near 0 °C the
condensate can freeze on the register fins [INFERRED from HB 3.8.7]. The unit
cannot know the brine temperature before a request starts (see the next
paragraph), and its protections react after the fact: AL16 ([PA43](MODBUS_REGISTERS.md#pa43)) stops
the fan, while AL04 and [PU08](MODBUS_REGISTERS.md#pu08) do not cover winter dehumidifying [INFERRED].

The water probe reads the water at the unit. With V3V + PM closed that is the
brine standing in the pipe, which warms up while nothing flows; once V3V + PM
open it falls to the circuit's temperature within about two minutes (T17;
18.7 °C standing in T3). A comparison against [PU08](MODBUS_REGISTERS.md#pu08), [PC07](MODBUS_REGISTERS.md#pc07), [PC08](MODBUS_REGISTERS.md#pc08) or [PA43](MODBUS_REGISTERS.md#pa43)
right at a request start therefore sees the standing value first. Whether the
unit decides on that first reading is open [`plans/todo.md`]. With no flow the
probe also follows the air through the unit (it rose 16.6 → 18.1 °C with the
evaporator probe when warmer MVHR air arrived), and it did not rise when the
compressor started [T18]: it reads the water before the condenser, so it
cannot show the condenser heat [INFERRED from T18].

When the water flow fails with the compressor running, the probe does show the
heat: on the reference unit, with its small pump in a branch parallel to the
heat pump, the brine fell short while the stronger heat pump pump ran. The
water read 17.3 → 45.9 °C within 3 minutes, the compressor stopped and restarted
on its timers, AL12 raised for one poll, and AL03 ended the request [PA16](MODBUS_REGISTERS.md#pa16) after
the water stayed above [PC07](MODBUS_REGISTERS.md#pc07) [T38]. AL03 cleared within 29 s of the Modbus
request ending, with the water at 34.3 °C, above the [PC07](MODBUS_REGISTERS.md#pc07) − [PA17](MODBUS_REGISTERS.md#pa17) of [HB 7.4]
[T38].

## 12. Alarms and what they do to the flow

Codes, bit positions and reset registers:
[`MODBUS_REGISTERS.md` §5.6](MODBUS_REGISTERS.md#56-alarms). Behaviour [HB 7.3,
7.4]:

| Alarm | Trigger | Effect on the flow | Reset |
|-------|---------|--------------------|-------|
| AL02 | Room RH > [PA19](MODBUS_REGISTERS.md#pa19), or `DEU` input longer than [PA58](MODBUS_REGISTERS.md#pa58), for longer than [PA21](MODBUS_REGISTERS.md#pa21) | [PA57](MODBUS_REGISTERS.md#pa57) = 0: display only. [PA57](MODBUS_REGISTERS.md#pa57) = 1: unit stops | Power cycle; display-only also when the DEU demand is satisfied; blocking after [PA60](MODBUS_REGISTERS.md#pa60) |
| AL03 | Summer, valve active with a request, water > [PC07](MODBUS_REGISTERS.md#pc07) for [PA16](MODBUS_REGISTERS.md#pa16) | INT blocked, DEU blocked unless [PU03](MODBUS_REGISTERS.md#pu03) = 1, sniffing | Water < [PC07](MODBUS_REGISTERS.md#pc07) − [PA17](MODBUS_REGISTERS.md#pa17) |
| AL04 | Winter INT, valve active, water < [PC08](MODBUS_REGISTERS.md#pc08) for [PA16](MODBUS_REGISTERS.md#pa16) | Heating blocked, sniffing | Water > [PC08](MODBUS_REGISTERS.md#pc08) + [PA17](MODBUS_REGISTERS.md#pa17) |
| AL11 | Low-pressure switch or frost thermostat for [PA31](MODBUS_REGISTERS.md#pa31) (bypassed [PA30](MODBUS_REGISTERS.md#pa30) after a start); also if active when a start is requested | Compressor stops / does not start | Auto; manual after [PA32](MODBUS_REGISTERS.md#pa32) events per hour |
| AL12 | High-pressure switch | Compressor stops at once | Auto; manual after [PA35](MODBUS_REGISTERS.md#pa35) per hour |
| AL16 | Water < [PA43](MODBUS_REGISTERS.md#pa43) for [PA42](MODBUS_REGISTERS.md#pa42) | Fan stops | Water > [PA43](MODBUS_REGISTERS.md#pa43) + [PA44](MODBUS_REGISTERS.md#pa44) |
| AL18 | Generic alarm | Everything off | Manual |
| AL22 | Fan hours reach the limit | Display only | Manual (alarm menu, or fan hours to 0) |
| AL25 | I/O configuration error (e.g. [HB04](MODBUS_REGISTERS.md#hb04) not 3/4) | Everything off | Auto [MB p.6] |
| AL26 | Clock lost (long power cut) | Time programs disabled | Auto |
| AL28 / AL29 / AL30 / AL34 / AL36 / AL39 | Room T / outdoor / water / room RH / fan potentiometer / evaporator probe fault | "Disables the controls that depend on it" | Auto |

* A blocking alarm closes the damper and the external valve at once [HB 6.4,
  6.5].
* Alarms are visible while the unit is OFF [HB 7.3].
* No alarm bits were set on the reference unit as delivered [T4], nor during
  the first dehumidify run, including AL11 at the −3.1 °C evaporator reading
  [T12, T15], nor at −9.6 °C in the second [T18].

---

## 13. Evidence log: what was seen on real hardware

Reference unit: **HRDS+ 30 `R` `DC`**, headless (no display, no external
probes). "Dump" means
[`tests/devices/hrds_30+_headless_factory_state.json`](../../tests/devices/hrds_30+_headless_factory_state.json)
(read-only diagnostic, taken before the integration wrote anything).

| # | Date | What | Source |
|---|------|------|--------|
| T1 | 2026-10 | FC 43/14 identity (basic, regular, extended): `EVCO` / `EPB9ORSINDEU` / `V01.00.09.02`; all four status registers hold documented enum values | dump |
| T2 | 2026-10 | As-delivered settings: see [§15](#15-parameters-source-default-and-shipped-value). Unit status `off_by_display` (with [PH01](MODBUS_REGISTERS.md#ph01) = 1, no display) | dump |
| T3 | 2026-10 | Unwired analog inputs [499](MODBUS_REGISTERS.md#reg-499), [500](MODBUS_REGISTERS.md#reg-500), [502](MODBUS_REGISTERS.md#reg-502)–[506](MODBUS_REGISTERS_UNUSED.md#reg-506), 508–510, [512](MODBUS_REGISTERS_UNUSED.md#reg-512) read `0x8004`; [507](MODBUS_REGISTERS.md#reg-507) reads `0x7FFA`; water ([501](MODBUS_REGISTERS.md#reg-501)) 18.7 °C and evaporator ([511](MODBUS_REGISTERS.md#reg-511)) 16.8 °C read real values; inputs 513–519 read 0 (unidentified); the potentiometer request [1116](MODBUS_REGISTERS.md#reg-1116) reads 0 | dump |
| T4 | 2026-10 | No alarm bits set ([768](MODBUS_REGISTERS.md#reg-768)/[769](MODBUS_REGISTERS.md#reg-769)/[770](MODBUS_REGISTERS.md#reg-770) = 0, `OR_Alarms` = 0) while OFF by display with no probes | dump |
| T5 | 2026-10 | `R` unit: [PG01](MODBUS_REGISTERS.md#pg01) = 0; damper output [1134](MODBUS_REGISTERS.md#reg-1134) = 0 (off); fan status OFF; compressor status OFF; [1112](MODBUS_REGISTERS.md#reg-1112) = 0; K5 ([1126](MODBUS_REGISTERS.md#reg-1126)) = 0; **K4 ([1124](MODBUS_REGISTERS.md#reg-1124)) = 1** and `Packed_DO1` bits 12–13 = 1 in standby | dump |
| T6 | 2026-10 | Season: [HB04](MODBUS_REGISTERS.md#hb04) = 4, `ModeStatus` = Summer DI, `Mode_OperatingMode` = summer, [PC05](MODBUS_REGISTERS.md#pc05) = 0 | dump |
| T7 | 2026-10-20 | [PH01](MODBUS_REGISTERS.md#ph01) = 0, [HA00](MODBUS_REGISTERS.md#ha00) = 0, [PH02](MODBUS_REGISTERS.md#ph02) = 1 and a power cycle: still `off_by_display`. First Modbus ON → `on` at once (so [PH01](MODBUS_REGISTERS.md#ph01) and [PH02](MODBUS_REGISTERS.md#ph02) kept their values, §3.6) | [`plans/todo.md`](../../plans/todo.md), PR #31 |
| T8 | 2026-10-21 | OFF written to `Status_OnOff_byBMS`: register read ON for several polls; register and `sm_UnitStatus` changed together at one later poll | PR #32 |
| T9 | 2026-10-20 | Through the RS-485→TCP gateway a 120-register read got no reply at all; 10-register reads covered the whole map | PR #28 |
| T10 | 2026-10-22 | A pump on the `PM` output ran when the unit started a request; the water valve/pump read-back ([1126](MODBUS_REGISTERS.md#reg-1126)) followed. Run-on [Pb01](MODBUS_REGISTERS.md#pb01) and the OFF edge not logged | owner |
| T11 | 2026-10-22 | First Modbus dehumidify (DEU) request, written 07:03:53. `DehumRequest`, damper ([1134](MODBUS_REGISTERS.md#reg-1134)) and V3V + PM ([1126](MODBUS_REGISTERS.md#reg-1126)) on within 28 s; fan on 32 to 120 s after the damper; compressor on 6.5 to 8 min after the request and 5 to 7 min after the fan; fan output 50 %, `SupplyFan_Status` on, K4 ([1124](MODBUS_REGISTERS.md#reg-1124)) = 1 | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| T12 | 2026-10-22 | Compressor and evaporator in that run: output 15.7, 32.8, 44.0 %, evaporator 18.2, 5.6, −3.1 °C in three polls; then output stepping down about 6 % per minute and the evaporator back on 6.1 °C at 25 % a few minutes later; MVHR about 100 m³/h | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| T13 | 2026-10-21/22 | Anti-stagnation: V3V + PM open about 1 min, shut 60 min (counted from closing), repeat: 22 periodic pulses from 09:33 to 06:56 while ON-standby; one longer pulse (92 s, 96 s) at each Modbus ON | HA history |
| T14 | 2026-10-21 | Modbus OFF at 00:03 read `off_by_bms`; no V3V + PM pulse in the 8.5 h until the next Modbus ON at 08:31 | HA history |
| T15 | 2026-10-22 | In the dehumidify run, with no room probe: the compressor started ([PU13](MODBUS_REGISTERS.md#pu13) as shipped did not veto), no alarm bit set (AL11, AL28, AL34, AL03, AL04, AL16 clear, alarm flag off) | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| T16 | 2026-10-22 | The fan was running (confirmed by the owner) while `actRPMsupplyFan` ([1117](MODBUS_REGISTERS.md#reg-1117)) read 0 before and during; `outAO_SupplyFan` 50 %; `FanIntegration_Request` ([1112](MODBUS_REGISTERS.md#reg-1112)) stayed 0 with fan and damper on; [PM20](MODBUS_REGISTERS.md#pm20) ([1614](MODBUS_REGISTERS.md#reg-1614)) and the display request ([1114](MODBUS_REGISTERS.md#reg-1114)) went 0 to 50 % in the poll in which the fan started | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| T17 | 2026-10-22 | Water probe: 21.9 °C standing at 06:50; 19.8 then 17.4 °C right after the 06:57 pulse, creeping back up to 18.3 °C by the request; 14.8 °C two polls after V3V + PM opened, 14.3 to 15.3 °C while flowing. The owner confirms the brine stands in the pipe and warms up | [run file](../../tests/devices/runs/hrds_30+_first_dehumidify_run_2026-10-22.json) |
| T18 | 2026-10-23 | Second DEU run, MVHR at 140 to 163 m³/h: fan on 29 to 89 s after the request, compressor 6.4 to 7.4 min after it; evaporator 6.2, −9.6, −6.7, 1.2, 4.7, 6.5 °C, then 6.3 to 6.7 °C at 27 %, no alarm; [1117](MODBUS_REGISTERS.md#reg-1117) = 0, [1112](MODBUS_REGISTERS.md#reg-1112) = 0, K4 ([1124](MODBUS_REGISTERS.md#reg-1124)) = 1, [502](MODBUS_REGISTERS.md#reg-502)/[503](MODBUS_REGISTERS.md#reg-503) unknown; water probe 16.6 → 18.1 °C with no flow as warmer MVHR air arrived, 17.9 → 16.4 °C after the compressor started; MVHR supply flow 163 → 115 m³/h in the minute the fan started, back to 141 and 157 m³/h | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json) |
| T19 | 2026-10-22 | DEU stop, request cleared 07:36:57: `CmpStatus` Wait OFF at 07:37:26; at 07:37:58 compressor off, V3V + PM ([1126](MODBUS_REGISTERS.md#reg-1126)) off, damper ([1134](MODBUS_REGISTERS.md#reg-1134)) off, fan Wait OFF at 40 %; fan off at 07:38:53 | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json) |
| T20 | 2026-10-22 | After that stop (valve closed by 07:37:58) the first anti-stagnation pulse came at 09:39:57, then 10:40:53, 11:41:54 (hourly), unit ON throughout | HA history |
| T21 | 2026-10 | No input allocated to the fan tachometer (functions 45/46): [HA01](MODBUS_REGISTERS.md#ha01) = 58, [HA02](MODBUS_REGISTERS.md#ha02) = [HA03](MODBUS_REGISTERS.md#ha03) = 0, [HA04](MODBUS_REGISTERS.md#ha04) = 52, [HA05](MODBUS_REGISTERS.md#ha05) = 47, [HA06](MODBUS_REGISTERS.md#ha06) = 6, [HA07](MODBUS_REGISTERS.md#ha07) = 8, [HA08](MODBUS_REGISTERS_UNUSED.md#ha08)..[HA18](MODBUS_REGISTERS_UNUSED.md#ha18) = 0, [HB01](MODBUS_REGISTERS.md#hb01) = 27, [HB02](MODBUS_REGISTERS.md#hb02) = 26, [HB03](MODBUS_REGISTERS.md#hb03) = 2, [HB04](MODBUS_REGISTERS.md#hb04) = 4, [HB05](MODBUS_REGISTERS_UNUSED.md#hb05)..[HB07](MODBUS_REGISTERS_UNUSED.md#hb07) = 0. Read again on the running unit on 2026-10-23 (fan on at 50 %): the same allocations, [1117](MODBUS_REGISTERS.md#reg-1117) = 0 | dump; `diagnose_hrds.py` 2026-10-23 |
| T22 | 2026-10-22/23 | [PM20](MODBUS_REGISTERS.md#pm20) ([1614](MODBUS_REGISTERS.md#reg-1614)) and the display request ([1114](MODBUS_REGISTERS.md#reg-1114)) 0 → 50 % when the fan started (both runs) and 50 → 0 % at the stop (07:37:58), with no write from Home Assistant to [1614](MODBUS_REGISTERS.md#reg-1614). Again on 2026-10-23: 0 at the end of a request (11:29:56), 50 at the next fan start (11:43:12) | [run file](../../tests/devices/runs/hrds_30+_dehumidify_run_2026-10-23.json), [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| T23 | 2026-10-23 | Fan speeds inside the band ([PF28](MODBUS_REGISTERS.md#pf28)..[PF10](MODBUS_REGISTERS.md#pf10) = 50–85 %: 60, 55 %) written to [PM20](MODBUS_REGISTERS.md#pm20) ([1614](MODBUS_REGISTERS.md#reg-1614)) during the DEU run from 11:43, before the band changes of T24–T26: the unit acknowledged the writes; none had any effect, the read-back stayed at 50 % (= [PF28](MODBUS_REGISTERS.md#pf28)) | owner; Home Assistant log |
| T24 | 2026-10-23 | DEU run from 11:43:12 (compressor on 11:49:15), fan at 50 %. [PF28](MODBUS_REGISTERS.md#pf28) 50 → 45 at 11:58:37: `outAO_SupplyFan` ([639](MODBUS_REGISTERS.md#reg-639)) and [PM20](MODBUS_REGISTERS.md#pm20) stayed at 50 %. ([PF27](MODBUS_REGISTERS.md#pf27) 50 → 45 → 50 at 11:58:22 / 11:58:53 does not apply to DEU) | [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| T25 | 2026-10-23 | Same run, [PF28](MODBUS_REGISTERS.md#pf28) 45 → 55 at 12:57:03: [639](MODBUS_REGISTERS.md#reg-639) and [PM20](MODBUS_REGISTERS.md#pm20) read 55 % in the same poll | [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| T26 | 2026-10-23 | Same run, later, [PF28](MODBUS_REGISTERS.md#pf28) 55 → 50: [639](MODBUS_REGISTERS.md#reg-639) and [PM20](MODBUS_REGISTERS.md#pm20) stayed at 55 % | owner; [band run file](../../tests/devices/runs/hrds_30+_fan_band_2026-10-23.json) |
| T27 | 2026-10-23 | [PM20](MODBUS_REGISTERS.md#pm20) writes below the band minimum ([PF28](MODBUS_REGISTERS.md#pf28) = 50 %) during DEU runs were refused with Modbus exception 04 (FC 06 → 0x86): 40 % eleven times 11:28:38–11:29:05 (run from 10:44), 45 % at 11:52:15 (run from 11:43) | Home Assistant log |
| T28 | 2026-10-23 | During the run from 11:43, `diagnose_hrds.py --watch` reading [1614](MODBUS_REGISTERS.md#reg-1614), [1114](MODBUS_REGISTERS.md#reg-1114) and [639](MODBUS_REGISTERS.md#reg-639) every 0.5 s while 60, 55, 50 and 45 % were written to [PM20](MODBUS_REGISTERS.md#pm20): no change of [1614](MODBUS_REGISTERS.md#reg-1614), [1114](MODBUS_REGISTERS.md#reg-1114) or [639](MODBUS_REGISTERS.md#reg-639) was seen (50 needed no write, 45 was refused, T27) | owner, watch output |
| T29 | 2026-10-23 | Hour counters count whole hours: [PM01](MODBUS_REGISTERS.md#pm01) ([1604](MODBUS_REGISTERS.md#reg-1604)) 0 → 1 and [PM04](MODBUS_REGISTERS.md#pm04) ([1610](MODBUS_REGISTERS.md#reg-1610)) 0 → 1 at 11:59 after about 1.6 h of fan and 1.1 h of compressor run time since the factory dump (Home Assistant history of [1119](MODBUS_REGISTERS.md#reg-1119) / [1122](MODBUS_REGISTERS.md#reg-1122)). At ×0.1 h they would read about 16 and 11. Again at 20:21: [PM01](MODBUS_REGISTERS.md#pm01) = 7 and [PM04](MODBUS_REGISTERS.md#pm04) = 6 after about 7.1 h of fan and 6.1 h of compressor (nothing ran after 17:27). The odd neighbours [1603](MODBUS_REGISTERS.md#reg-1603), [1605](MODBUS_REGISTERS.md#reg-1605), [1609](MODBUS_REGISTERS_UNUSED.md#reg-1609), [1611](MODBUS_REGISTERS.md#reg-1611) read 0 in both dumps, as high words do below 65536 h, so this does not show whether the unit uses them. [PM00](MODBUS_REGISTERS.md#pm00)/[PM03](MODBUS_REGISTERS_UNUSED.md#pm03) read 20000, the handbook's "2000.0, Hours x10", so the display shows raw ÷ 10 in units of 10 h | dumps (factory, 2026-10-23 11:59 and 20:21); HA history |
| T30 | 2026-10 | Power cycle: the unit came back in the on/off state written to `Status_OnOff_byBMS` ([1105](MODBUS_REGISTERS.md#reg-1105)). No DEU or INT request was on at the time | owner |
| T31 | 2026-10-30 | [HB04](MODBUS_REGISTERS.md#hb04) ([1825](MODBUS_REGISTERS.md#reg-1825)) written 4 → 3: the read-back still showed summer right after the write and showed winter at the next read cycle (20:48:59), a lag as for the other registers (T8, T11). No contact on DI4. 3 → 4 not written | owner; HA history |
| T32 | 2026-10-22/23 | Compressor hold in three runs, polls (t1, t2]: request written → compressor on 417–479, 414–475, 450–511 s; damper read → on 389–451, 384–445, 422–483 s; fan on → on 297–419, 295–416, 302–422 s. The third start came 18.3–19.3 min after the previous compressor stop and 58–59 min after the previous start. `CmpStatus` read OFF until ON at each | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T33 | 2026-10-23 | `CmpStatus` Wait ON six times within one request: seen 13:22:13, 15:02:16, 16:41:13, 17:04:14, 17:12:16, 17:19:13; ON at 13:27:13, 15:07:12, 16:46:15, 17:09:12, 17:16:12, 17:24:12, about 300 s after each stop. Shortest start-to-start 361–480 s (17:09:12 → 17:16:12) | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T34 | 2026-10-23 | Compressor stops with the request on and no alarm: ON 11:49:15, Wait OFF 13:21:17 at 30.5 %; ON 13:27:13, Wait OFF 15:01:14 at 24.1 %; ON 15:07:12, Wait OFF 16:40:11 at 29.2 %. Evaporator 6 → 15 °C while off. [PE32](MODBUS_REGISTERS.md#pe32) ([1887](MODBUS_REGISTERS.md#reg-1887)) reads 90 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); dump |
| T35 | 2026-10-22/23 | Three fan starts: `SupplyFan_Status` OFF and [639](MODBUS_REGISTERS.md#reg-639) = 0 at the polls 32 s (07:04:53), 29 s (10:43:17) and 61 s (11:42:13) after the damper read on; ON and 50 % together at the next poll. Wait ON was never read | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T36 | 2026-10-23 | DEU stop, request cleared 11:29:09: `CmpStatus` Wait OFF at 11:29:21 (26.5 %); at 11:29:56 compressor off (1.0 %), V3V + PM off, damper off, fan on at 50 %; fan off and 0 % at 11:30:57 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T37 | 2026-10-23/30 | After the AL03 stop the valve opened 17:29:12–17:30:47 (180 s after closing, [Pb03](MODBUS_REGISTERS.md#pb03)), then at 18:30:15, 19:31:17, 20:32:15, 21:34:18, 22:35:15. Modbus OFF read at 22:39:41 on 2026-10-23: no pulse up to at least 2026-10-30 22:29 | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); HA history |
| T38 | 2026-10-23 | Brine flow lost during a DEU run while the heat pump compressor ran (17:01:35–17:27:29): the heat pump's pump overpowers the unit's small `PM` pump (owner). Water 17.3 °C at 17:01:15, 31.0 at 17:02:12, 45.9 at 17:04:14, 27.1 at 17:09:12, then above 30 °C from (17:10:13, 17:11:12]. AL12 and `CmpStatus` Alarm at 17:11:12, clear at 17:12:16. AL03 at (17:25:12, 17:26:12]: `DehumRequest` off with the Modbus request on; compressor status off, V3V + PM off, damper off, fan Wait OFF at 40 %, fan off 17:27:12; output 45.2 % falling to 0 by 17:29:12. Modbus request cleared 17:30:18; AL03 clear at 17:30:47 with water 34.3 °C | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json); owner |
| T39 | 2026-10-22/23 | Write to first read-back, with re-reads at 3, 6, 12 and 25 s: `Status_Dehum_byBMS` on → `DehumRequest` 28, 30, 28 s (not yet at the 12 s re-read); off → 29 s and 12 s (not yet at 6 s); `Status_OnOff_byBMS` off → `sm_UnitStatus` 26 s | [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T40 | 2026-10-20/30 | [PH01](MODBUS_REGISTERS.md#ph01) ([1777](MODBUS_REGISTERS.md#reg-1777)) and [HA00](MODBUS_REGISTERS.md#ha00) ([1803](MODBUS_REGISTERS.md#reg-1803)) read 0 in the dumps of 2026-10-20 23:53 and 2026-10-23 11:59 and 20:21 and in the read-back up to 2026-10-30, with no change recorded | dumps; [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T41 | 2026-10-23 | Dumps against the factory dump. During DEU at 11:59: [384](MODBUS_REGISTERS.md#reg-384), [639](MODBUS_REGISTERS.md#reg-639), [641](MODBUS_REGISTERS.md#reg-641), [1114](MODBUS_REGISTERS.md#reg-1114), [1119](MODBUS_REGISTERS.md#reg-1119), [1121](MODBUS_REGISTERS.md#reg-1121), [1122](MODBUS_REGISTERS.md#reg-1122), [1126](MODBUS_REGISTERS.md#reg-1126), [1134](MODBUS_REGISTERS.md#reg-1134), [1140](MODBUS_REGISTERS.md#reg-1140), [1614](MODBUS_REGISTERS.md#reg-1614) at their running values, all back at 20:21; [1112](MODBUS_REGISTERS.md#reg-1112) = 0, [1124](MODBUS_REGISTERS.md#reg-1124) = 1, [1117](MODBUS_REGISTERS.md#reg-1117) = 0, no alarm bit. Setup: [1777](MODBUS_REGISTERS.md#reg-1777), [1778](MODBUS_REGISTERS.md#reg-1778), [1799](MODBUS_REGISTERS.md#reg-1799), [1803](MODBUS_REGISTERS.md#reg-1803). On: [1104](MODBUS_REGISTERS.md#reg-1104), [1105](MODBUS_REGISTERS.md#reg-1105). Counters [1604](MODBUS_REGISTERS.md#reg-1604), [1610](MODBUS_REGISTERS.md#reg-1610). The clock [1101](MODBUS_REGISTERS.md#reg-1101)/[1102](MODBUS_REGISTERS.md#reg-1102) rose by 60.04 h from the dump of 2026-10-20 23:53 to 2026-10-23 11:59 and by 8.42 h to 20:21, so it counts seconds; from 2000-01-01, as the manual's range says, it read 2009-01-01 in the factory dump: it is not set | dumps; [history review](../../tests/devices/runs/hrds_30+_history_review_2026-10-30.json) |
| T42 | 2026-12-27 | Firmware 9.2: `hrds_parameters.py backup` read every parameter of hej.luft's files except the commands and passwords (353 of 372 keys), with no Modbus exception and no value outside the ranges of `MODBUS_REGISTERS.md`. Among them the time slots [1499](MODBUS_REGISTERS.md#reg-1499) to [1582](MODBUS_REGISTERS.md#reg-1582). A dry-run `restore` of that backup found all 347 writable registers equal. Against hej.luft's `HRDS+30_noDisplay_FW9.2.map` 36 differ; of the 33 of them in the factory dump, 31 still hold the value the unit shipped with. Nothing was written | owner; dump |
| T43 | 2026-12-28 | Firmware 9.2: `hrds_load.py --apply` wrote hej.luft's values of 2026-02-25 for the HRDS+ 30, all but [PE04](MODBUS_REGISTERS.md#pe04) and [PS01](MODBUS_REGISTERS.md#ps01): [PF01](MODBUS_REGISTERS.md#pf01) 10 s, [PF03](MODBUS_REGISTERS.md#pf03) 0 s, [PE07](MODBUS_REGISTERS.md#pe07) and [PE22](MODBUS_REGISTERS.md#pe22) 55 %, [Pb01](MODBUS_REGISTERS.md#pb01) 30 s, [Pb02](MODBUS_REGISTERS.md#pb02) 60 s, [Pb08](MODBUS_REGISTERS.md#pb08) 99 min, [PA11](MODBUS_REGISTERS_UNUSED.md#pa11) 3, [PA16](MODBUS_REGISTERS.md#pa16) 600 s, [PH19](MODBUS_REGISTERS.md#ph19) 16, [PU12](MODBUS_REGISTERS.md#pu12) 1.0 °C, [PE32](MODBUS_REGISTERS.md#pe32) 255 min. Runs before this date used the shipped values (§15). A dry run with the same file afterwards found nothing to write: the unit holds all of them | owner |

Not yet observed on hardware (everything else in this file): the stop sequence
of a DEU cycle at better than 1-minute resolution, an INT cycle, the passive cold-water path, winter operation,
a lowered band maximum ([PF10](MODBUS_REGISTERS.md#pf10)) during a run, any display or probe
configuration, the HRDS+ 50 and non-`R` units. The test
plans are in [`plans/todo.md`](../../plans/todo.md) and the [open issues](https://github.com/mikopp/homeassistant-innova-hrds/issues). When a test is done, add a
`T` row here and replace the `[INFERRED]` tag where it applies.

Forum posts (energiesparhaus.at):

| # | Who | What |
|---|-----|------|
| [V#1] | vendor side, 2025-08-24 | HRDS+ 30 and 50 use the same compressor, limited differently by parameters |
| [V#44] | vendor side, 2025-12-04 | "Immer wenn der Kompressor läuft, ist auch der Umluftbetrieb aktiv"; the inverter's heat sink sits in the recirculation section and is cooled by that air, without recirculation it sits permanently in the airflow; the MVHR air cools the other electronics slightly |
| [V#68] | vendor side, 2026-05-03 | Firmware current from March 2026; user-menu screenshot with the outputs and their relays |
| [V#74] | vendor side, 2026-05-07 | Measured power draw of an HRDS+ 30 |
| [V#76] | vendor side, 2026-05-08 | Dehumidification strictly coupled to recirculation; start order water valve, damper and VMC output, fan after a delay, then compressor |
| [V#78] | vendor side, 2026-05-08 | Fan 0 "bringt ja nichts, weil die Klappe dann trotzdem aufgeht"; unsure whether the outputs (fan and damper, [HD01](MODBUS_REGISTERS.md#hd01)) can be changed while running or need an off/on cycle |
| [V#91] | vendor side, 2026-05-25 | "Über 69,5% bzw. 80Hz bitte auf keinen Fall gehen."; table of compressor speeds and limits (§10); HRDS+ 30 limited to 55 % because of its smaller coils |
| [V#106] | vendor side, 2026-05-31 | Evaporator setpoint not above 12 °C; compressor data sheet: −15 to +12 °C |
| [V#116] | vendor side, 2026-06-20 | Measured supply-air temperatures in three cases; [PE07](MODBUS_REGISTERS.md#pe07) / [PE22](MODBUS_REGISTERS.md#pe22) can be lowered to limit the output, "aber erstmal nicht unter 45,2%", the speed of every compressor start (oil lubrication) |
| [V#118] | vendor side, 2026-06-21 | 1.5–2.0 l/min for dehumidifying, about 4.0–5.0 l/min for additional cooling |
| F#119 | field report, 2026-06-21 | HRDS+ 50 on brine: supply air temperature measured without the compressor (§6) |
| [V#126] | vendor side, 2026-06-29 | Allowed water temperature 7–25 °C; differs from the handbook of December 2026, 10–25 °C [HB 10]. The owner chose the handbook's range on 2026-12-25, as the safer one |
| [V#130] | vendor side, 2026-08-01 | No dehumidifying while the heat pump heats or makes hot water: high-pressure alarm |
| [V#132] | vendor side, 2026-08-04 | Fan speed cannot be set over Modbus; the minimums can be raised |
| [V#136] | vendor side, 2026-08-13 | [PH01](MODBUS_REGISTERS.md#ph01) = 0 does not stop the display raising requests; [HA00](MODBUS_REGISTERS.md#ha00) = 0 does |
| [V#149] | vendor side, 2026-08-27 | A plain manifold branch likely starves the unit of water |
| F#156 | field report, 2026-08-31 | HRDS+ 50 on brine: air too cold at the lower ventilation stage unless the flow is reduced |
| [V#160] | vendor side, 2026-09-15 | Water flow and pressure drop per kind of installation |
| [V#162] | vendor side, 2026-09-21 | Unit's pump and heat pump's pump together on brine is usually no problem for the heat pump, if its own pump runs at a fixed speed |
| [V#172] | vendor side, 2026-09-30 | For brine, the parallel branch with its own pump is the "safest" |
| [V#186] | vendor side, 2026-10-18 | The internal valve shuts nothing off; water can always flow through the unit |
| [V#191] | vendor side, 2026-12-07 | Non-return valve in variant 2: gravity brake at least, better spring-loaded |
| [V#193] | vendor side, 2026-12-08 | Throttling is needed mainly with very cool water or brine; a higher flow can make the outlet air too cool |
| [V#198] | vendor side, 2026-12-25 | [PE27](MODBUS_REGISTERS.md#pe27) and [PE28](MODBUS_REGISTERS.md#pe28): "Bitte keine Änderungen zulassen."; [PE06](MODBUS_REGISTERS.md#pe06) / [PE21](MODBUS_REGISTERS.md#pe21): "min.20% max. 40%"; [PE07](MODBUS_REGISTERS.md#pe07) / [PE22](MODBUS_REGISTERS.md#pe22): "min. 46% max. 69,5%"; upper limit of the compressor 80 Hz |
| [V#200] | vendor side, 2026-12-25 | Asked whether [PE29](MODBUS_REGISTERS.md#pe29) is a fixed value like [PE28](MODBUS_REGISTERS.md#pe28): "ja, bzw. hat der Level2 eigentlich keine Verwendung bei den HRDS Geräten." Differs from HB 6.3; the owner follows the vendor (2026-12-25) |
| [V#202] | vendor side, 2026-12-29 | Answers to a list of questions: maximum of [SEtC](MODBUS_REGISTERS.md#setc) is 70 °C, the Modbus manual mixes °C and °F, and the handbook's parameter table is better checked; [SEtC](MODBUS_REGISTERS.md#setc) is limited by [PH07](MODBUS_REGISTERS.md#ph07)/[PH08](MODBUS_REGISTERS.md#ph08), [SEtH](MODBUS_REGISTERS.md#seth) by [PH09](MODBUS_REGISTERS.md#ph09)/[PH10](MODBUS_REGISTERS.md#ph10); ramps [PE24](MODBUS_REGISTERS.md#pe24)/[PE26](MODBUS_REGISTERS.md#pe26) 0.2 and 0.8 per second, unsure about [PE25](MODBUS_REGISTERS.md#pe25) ("könnte sogar 12 […] sein"); K4 and [1124](MODBUS_REGISTERS.md#reg-1124) (the register not checked by him); DO1 and DO3 are the same command; AO2/AO3 take no value over Modbus; the 7 minutes come from [PE01](MODBUS_REGISTERS.md#pe01)–[PE04](MODBUS_REGISTERS.md#pe04); [PU02](MODBUS_REGISTERS.md#pu02) and automatic season with excerpts of the controller manual; [PH11](MODBUS_REGISTERS.md#ph11)–[PH14](MODBUS_REGISTERS.md#ph14) are writable over Modbus, which **corrects** MB p.5; [506](MODBUS_REGISTERS_UNUSED.md#reg-506) is ppm, only for units with an extract fan; running without recirculation is not really intended |
| [V#203] | vendor side, 2026-12-29 | The parameters greyed out in the handbook's list (HB 5.3) are not used on the HRDS+ and should not be freely accessible to every user; the controller also supports other hardware |
| [V#205] | vendor side, 2026-12-29 | Considers giving the sensible, technically allowed minimum and maximum of each parameter in the technical handbook, and only in the Modbus manual "die absoluten min/max Werte die der Controller zulässt"; so the Modbus manual's ranges are the controller's, not the HRDS+'s. A proposal, not yet done. For running without recirculation he links a user's workaround (post 79 of the thread) and says nothing about the inverter's cooling |
| [V#341] | vendor side, 2025-10-18, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | Minimum airflow of the HRDS+: frost protection of the evaporator, not overheating of the condenser |
| [V#356] | vendor side, 2026-06-28, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | Series connection and a heat pump with ΔT pump control |
| [V#358] | vendor side, 2026-06-28, thread [Sommer/Entfeuchtung per KWL](https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219) | What too little and very much water flow do |

---

## 14. Actions and settings: display, terminals, Modbus

How each operation is done through each channel. Register addresses and the
write recipes are in
[`MODBUS_REGISTERS.md` §10](MODBUS_REGISTERS.md#10-common-operations).

| Action | CNU2 display | Terminals | Modbus | Unit behaviour / notes |
|--------|--------------|-----------|--------|------------------------|
| Switch on / off | Hold `ESC` 2 s (needs [PH01](MODBUS_REGISTERS.md#ph01) = 1) [HB 5.2.1] | `OFF/OFF` contact [HB 4.5] | `Status_OnOff_byBMS`, needs [PH02](MODBUS_REGISTERS.md#ph02) = 1 [MB p.5] | OFF from any source wins (§3.1) |
| Change season | User menu [HB 5.2.4]; only there while a display is connected and [PC11](MODBUS_REGISTERS.md#pc11) = 0 | `E/I` contact [HB 4.5] | Rewrite [HB04](MODBUS_REGISTERS.md#hb04) 4/3 [MB p.6] | §3.2; AL25 on other values |
| Dehumidify | Automatic from RH vs target [HB 5.2.3] | `DEU` contact [HB 4.5] | `Status_Dehum_byBMS`, needs [PH28](MODBUS_REGISTERS.md#ph28) = 1 | §3.3, §6, §7 |
| Cool (summer) / heat (winter) | Automatic from T vs target [HB 5.2.3] | `INT` contact [HB 4.5] | `Status_Integ_byBMS`, needs [PH27](MODBUS_REGISTERS.md#ph27) = 1 and [PG02](MODBUS_REGISTERS.md#pg02) = 1 | §3.3, §6, §7 |
| Target humidity | Humidity screen, OK, ↑/↓ [HB 5.2.3] | — | [PU01](MODBUS_REGISTERS.md#pu01) | Clamped [PH29](MODBUS_REGISTERS.md#ph29)..[PH30](MODBUS_REGISTERS.md#ph30); only effective with display or probe [MB p.6] |
| Target temperature | Temperature screen [HB 5.2.3] | — | [SEtC](MODBUS_REGISTERS.md#setc) / [SEtH](MODBUS_REGISTERS.md#seth) | Clamped [PH07](MODBUS_REGISTERS.md#ph07)..[PH08](MODBUS_REGISTERS.md#ph08) / [PH09](MODBUS_REGISTERS.md#ph09)..[PH10](MODBUS_REGISTERS.md#ph10) (§3.4) |
| Fan speed | Fan screen, hold ↑/↓ 2 s while the fan runs [HB 5.2.3] | `FAN` 0–10 V [HB 4.5] | No request register; only the band [PF27](MODBUS_REGISTERS.md#pf27)/[PF28](MODBUS_REGISTERS.md#pf28)–[PF09](MODBUS_REGISTERS.md#pf09)/[PF10](MODBUS_REGISTERS.md#pf10) [HB 4.5; MB p.7]: a raised minimum raises a running fan, a lowered one does not lower it [T24–T26]. [PM20](MODBUS_REGISTERS.md#pm20) mirrors the manual request; writing it has no effect, outside the band it is refused [T23, T27, T28] | Highest request wins; 0–10 V scaled into the band, the manual request clamped into it (§9.1) |
| Reset an alarm | Alarm menu, hold OK 3 s [HB 5.2.4] | — | Reset registers (AL11/AL12/AL18) [MB p.10] | Only when the cause is gone [HB 5.2.4] |
| Reset filter alarm AL22 | Alarm menu or counters menu (fan hours → 0) [HB 7.4] | — | Write 0 to [PM01](MODBUS_REGISTERS.md#pm01) [MB p.9] | The registers count whole hours; the display shows them ÷ 10 as "Hours x10" [T29; HB 5.3] |
| Time programs | Time program menu; disabled as delivered [HB 5.2.4] | — | [PH03](MODBUS_REGISTERS.md#ph03) | Can hold the unit OFF and block the compressor (§3.1, §10) |
| Clock | `CLOCK` line [HB 5.2.4] | — | — | Lost after a long power cut → AL26 [HB 5.2.4] |
| Modbus address / baud / parity / stop bits | Installer menu → MODBUS (installer password) [MB p.11] | — | [PH11](MODBUS_REGISTERS.md#ph11)–[PH14](MODBUS_REGISTERS.md#ph14); writable [V#202], against the manual's "only at the display or service software" [MB p.5]. Not tested | The connection is lost until the gateway uses the new settings [V#202]; power-cycle after a change [MB p.11] |
| Other parameters | Service, maintenance, installer, manufacturer menus (password levels; manufacturer only while OFF) [HB 5.2.4] | — | Most are holding registers ([`MODBUS_REGISTERS.md` §6 to §8](MODBUS_REGISTERS.md#3-menus-and-parameter-groups)) | Changes can void the warranty [HB 5.2.4] |

### 14.1 Settings that decide the flow

What each setting does is in the sections above; this table is the lookup.

| Setting | Decides | Section |
|---------|---------|---------|
| [PH01](MODBUS_REGISTERS.md#ph01), [PH02](MODBUS_REGISTERS.md#ph02), [PH27](MODBUS_REGISTERS.md#ph27), [PH28](MODBUS_REGISTERS.md#ph28), [PC12](MODBUS_REGISTERS.md#pc12), [HB03](MODBUS_REGISTERS.md#hb03), [PH03](MODBUS_REGISTERS.md#ph03) | Who may switch on/off and raise requests | §3.1, §3.3 |
| [HA00](MODBUS_REGISTERS.md#ha00), [HA02](MODBUS_REGISTERS.md#ha02), [HA03](MODBUS_REGISTERS.md#ha03) | Room T/H source → automatic requests | §8 |
| [PC05](MODBUS_REGISTERS.md#pc05), [PC06](MODBUS_REGISTERS.md#pc06), [PC09](MODBUS_REGISTERS.md#pc09), [PC10](MODBUS_REGISTERS.md#pc10), [PC11](MODBUS_REGISTERS.md#pc11), [HB04](MODBUS_REGISTERS.md#hb04) | Season | §3.2 |
| [PG02](MODBUS_REGISTERS.md#pg02) | Integration (cool/heat) at all | §3.3 |
| [PG03](MODBUS_REGISTERS.md#pg03) | Free cooling/heating on the outdoor probe | §8 |
| [PU01](MODBUS_REGISTERS.md#pu01), [PU07](MODBUS_REGISTERS.md#pu07), [PU13](MODBUS_REGISTERS.md#pu13), [PU14](MODBUS_REGISTERS.md#pu14), [SEtC](MODBUS_REGISTERS.md#setc), [SEtH](MODBUS_REGISTERS.md#seth), [PF12](MODBUS_REGISTERS.md#pf12), [PH07](MODBUS_REGISTERS.md#ph07)–[PH10](MODBUS_REGISTERS.md#ph10), [PH29](MODBUS_REGISTERS.md#ph29), [PH30](MODBUS_REGISTERS.md#ph30) | Automatic request thresholds and clamps | §3.3, §3.4 |
| [PU02](MODBUS_REGISTERS.md#pu02), [PU03](MODBUS_REGISTERS.md#pu03), [PU05](MODBUS_REGISTERS.md#pu05), [PU08](MODBUS_REGISTERS.md#pu08), [PU09](MODBUS_REGISTERS.md#pu09), [PU10](MODBUS_REGISTERS.md#pu10) | Winter DEU, DEU under AL03, INT→DEU coupling, passive path | §6, §7 |
| [PC07](MODBUS_REGISTERS.md#pc07), [PC08](MODBUS_REGISTERS.md#pc08), [PA16](MODBUS_REGISTERS.md#pa16), [PA17](MODBUS_REGISTERS.md#pa17), [PA42](MODBUS_REGISTERS.md#pa42)–[PA44](MODBUS_REGISTERS.md#pa44) | Water temperature limits and alarms | §11.4, §12 |
| [PF27](MODBUS_REGISTERS.md#pf27), [PF28](MODBUS_REGISTERS.md#pf28), [PF09](MODBUS_REGISTERS.md#pf09), [PF10](MODBUS_REGISTERS.md#pf10), [PF31](MODBUS_REGISTERS.md#pf31), [PF01](MODBUS_REGISTERS.md#pf01), [PF03](MODBUS_REGISTERS.md#pf03), [PF26](MODBUS_REGISTERS.md#pf26), [PS01](MODBUS_REGISTERS.md#ps01) | Fan bands and timing | §9 |
| [PU11](MODBUS_REGISTERS.md#pu11), [PU12](MODBUS_REGISTERS.md#pu12), [PE01](MODBUS_REGISTERS.md#pe01)–[PE33](MODBUS_REGISTERS.md#pe33) | Compressor | §10 |
| [Pb01](MODBUS_REGISTERS.md#pb01), [Pb02](MODBUS_REGISTERS.md#pb02), [Pb03](MODBUS_REGISTERS.md#pb03), [Pb07](MODBUS_REGISTERS.md#pb07), [Pb08](MODBUS_REGISTERS.md#pb08) | Valve run-on, sniffing, anti-stagnation | §11 |
| [HC03](MODBUS_REGISTERS.md#hc03), [HC04](MODBUS_REGISTERS.md#hc04), [HD01](MODBUS_REGISTERS.md#hd01), [HD05](MODBUS_REGISTERS.md#hd05) | Which output drives fan, damper, water valve | §9.3, §11.2 |

## 15. Parameters: source, default and shipped value

The behaviour sections cite parameters by code only. This is the lookup. *Defined
in* names the handbook parameter table (`HB 5.3`) and the section that says what
the parameter does. *Shipped* is what the reference unit held in the factory dump
[T2]. Scaling is already applied (the dump holds raw registers).

The reference unit did not ship with the handbook's values everywhere, and the
differing values are not the ones hej.luft intends either (below) [FW, VC]. Do not assume the handbook
default on a real unit; read it. Where behaviour could be checked (§13) it
followed the handbook with the shipped value ([PS01](MODBUS_REGISTERS.md#ps01), [Pb07](MODBUS_REGISTERS.md#pb07)/[Pb08](MODBUS_REGISTERS.md#pb08), [PF28](MODBUS_REGISTERS.md#pf28),
[PU11](MODBUS_REGISTERS.md#pu11)); the compressor start delay is not yet explained (§4.3).

hej.luft's intended values for each parameter, per firmware and size, are in
[`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md); the vendor confirms that units can come with other
values [VC]. In every row below that has a handbook default, they equal it,
except [Pb01](MODBUS_REGISTERS.md#pb01) (30 s on firmware 9.2, 250 s on 9.3 / 9.4), and [PH01](MODBUS_REGISTERS.md#ph01) and [HA00](MODBUS_REGISTERS.md#ha00) on units without a display [FW].
The reference unit shipped with the set of the weaker size for [PE07](MODBUS_REGISTERS.md#pe07), [PE22](MODBUS_REGISTERS.md#pe22) and the size
code [PH19](MODBUS_REGISTERS.md#ph19) (50 %, 50 %, 15), not that of the HRDS+ 30 (55 %, 55 %, 16) [T2, VC].
It is not an older unit: Innova still keeps four sizes internally, 30/40 and 50/60, each
pair the same hardware with another power setting. An HRDS+ 30 should get the set of
size 40 (and a 50 that of 60), but with firmware 9.2 was delivered with that of 30.
Whether 9.4 corrects it is not confirmed [VC].

| Setting | Defined in | Handbook default | Shipped | Effect of the difference |
|---------|------------|------------------|---------|--------------------------|
| [HA00](MODBUS_REGISTERS.md#ha00) | HB 5.3, MB p.5 | 6 (CNU2 T+H) | 2 (old CNU T+H) | Expects a display that is not there |
| [PH01](MODBUS_REGISTERS.md#ph01) / [PH02](MODBUS_REGISTERS.md#ph02) | HB 5.3, MB p.5 | 1 / 0 | 1 / 0 | OFF by display; the BMS on/off write is ignored |
| [PH27](MODBUS_REGISTERS.md#ph27) / [PH28](MODBUS_REGISTERS.md#ph28) | MB p.5 | 1 / 1 | 1 / 1 | — |
| [PG03](MODBUS_REGISTERS.md#pg03) | HB 5.3 | 0 | 1 | Free cooling enabled without an outdoor probe |
| [PC05](MODBUS_REGISTERS.md#pc05) | HB 5.3, 3.2 | 0 (manual) | 0 | — |
| [HB04](MODBUS_REGISTERS.md#hb04) | MB p.6, HB 4.5 | not checked | 4 (contact normally open, open = summer) | Season reads summer with the `E/I` terminal open |
| [PC09](MODBUS_REGISTERS.md#pc09) / [PC10](MODBUS_REGISTERS.md#pc10) | HB 5.3 | 20.0 / 10.0 °C | 20.0 / 10.0 °C | — |
| [PC11](MODBUS_REGISTERS.md#pc11), [PC12](MODBUS_REGISTERS.md#pc12), [PH03](MODBUS_REGISTERS.md#ph03), [PA57](MODBUS_REGISTERS.md#pa57), [PU02](MODBUS_REGISTERS.md#pu02), [PU03](MODBUS_REGISTERS.md#pu03) | HB 5.3 | 0 | 0 | — |
| [PH07](MODBUS_REGISTERS.md#ph07) / [PH08](MODBUS_REGISTERS.md#ph08) | HB 5.3 | 14.0 / 28.0 °C | 28.0 / 28.0 °C | [SEtC](MODBUS_REGISTERS.md#setc) pinned to 28.0 °C (`Actual_Setpoint` read 28.0) |
| [PH09](MODBUS_REGISTERS.md#ph09) / [PH10](MODBUS_REGISTERS.md#ph10) | HB 5.3 | 14.0 / 14.0 °C | 14.0 / 14.0 °C | [SEtH](MODBUS_REGISTERS.md#seth) pinned to 14.0 °C |
| [PH29](MODBUS_REGISTERS.md#ph29) / [PH30](MODBUS_REGISTERS.md#ph30) | HB 5.3 | 0 / 100 % | 55 / 65 % | [PU01](MODBUS_REGISTERS.md#pu01) limited to 55–65 % |
| [PU05](MODBUS_REGISTERS.md#pu05) | HB 5.3, 6.1.1 | 1 (yes) | 1 | — |
| [PU07](MODBUS_REGISTERS.md#pu07) | HB 5.3, 6.1.1 | 5 % | 3 % | Narrower DEU hysteresis |
| [PU08](MODBUS_REGISTERS.md#pu08) / [PU09](MODBUS_REGISTERS.md#pu09) / [PU10](MODBUS_REGISTERS.md#pu10) | HB 5.3, 6.3 | 10.0 °C / 1 / 120 min | same | — |
| [PU11](MODBUS_REGISTERS.md#pu11) | HB 5.3, 6.3 | 6.0 °C | 6.0 °C | — |
| [PU12](MODBUS_REGISTERS.md#pu12) | HB 5.3, 6.3 | 1.0 °C | 1.5 °C | Wider evaporator dead band |
| [PU13](MODBUS_REGISTERS.md#pu13) | HB 5.3, 6.1.1 (7.2) | 22.0 °C | 10.0 °C | DEU allowed down to 10 °C room T |
| [PC07](MODBUS_REGISTERS.md#pc07) | HB 5.3, 7.4 | 30.0 °C | 30.0 °C | — |
| [PC08](MODBUS_REGISTERS.md#pc08) | HB 5.3, 7.4; MB p.7 | 20.0 °C | 10.0 °C | Winter heating with cooler water |
| [PA16](MODBUS_REGISTERS.md#pa16) | HB 5.3, 7.4 | 600 s | 900 s | AL03/AL04 take longer to raise |
| [PA17](MODBUS_REGISTERS.md#pa17) | HB 5.3, 7.4 | 2.0 °C | 2.0 °C | — |
| [PA30](MODBUS_REGISTERS.md#pa30) / [PA31](MODBUS_REGISTERS.md#pa31) | HB 5.3, 7.4 | 120 / 30 s | same | — |
| [PA42](MODBUS_REGISTERS.md#pa42) / [PA43](MODBUS_REGISTERS.md#pa43) / [PA44](MODBUS_REGISTERS.md#pa44) | HB 5.3, 7.4 | 5 s / 3.0 °C / 2.0 °C | same | — |
| [PS01](MODBUS_REGISTERS.md#ps01) | HB 5.3, 6.2 | 20 s | 90 s | Fan starts 90 s after the damper opens |
| [PE01](MODBUS_REGISTERS.md#pe01) / [PE02](MODBUS_REGISTERS.md#pe02) / [PE03](MODBUS_REGISTERS.md#pe03) | HB 5.3, 6.3 | 300 / 20 / 420 s | same | — |
| [PE04](MODBUS_REGISTERS.md#pe04) | HB 5.3, 6.3 | 120 s | 180 s | Longer fan to compressor delay (not what held the first start, T11) |
| [PE07](MODBUS_REGISTERS.md#pe07) / [PE22](MODBUS_REGISTERS.md#pe22) | HB 5.3, 6.3 | 55 % (HRDS+ 30), 68 % (HRDS+ 50) | 50 % / 50 % | Compressor capped at 50 % instead of 55 % |
| [PE28](MODBUS_REGISTERS.md#pe28) / [PE30](MODBUS_REGISTERS.md#pe30) | HB 5.3, 6.3 | 52 rps / 60 s | same | — |
| [PF01](MODBUS_REGISTERS.md#pf01) / [PF03](MODBUS_REGISTERS.md#pf03) | HB 5.3, 6.2 | 10 / 0 s | 60 / 30 s | Longer fan minimum run and a run-on |
| [PF26](MODBUS_REGISTERS.md#pf26) | HB 5.3, 6.2 | 40 % | 40 % | — |
| [PF27](MODBUS_REGISTERS.md#pf27) / [PF28](MODBUS_REGISTERS.md#pf28), [PF09](MODBUS_REGISTERS.md#pf09) / [PF10](MODBUS_REGISTERS.md#pf10) | HB 5.3, 6.2 | 50 / 50 %, 85 / 85 % | same | — |
| [Pb01](MODBUS_REGISTERS.md#pb01) | HB 5.3, 6.4 | 255 s | 30 s | Shorter valve run-on |
| [Pb02](MODBUS_REGISTERS.md#pb02) / [Pb03](MODBUS_REGISTERS.md#pb03) | HB 5.3, 6.4 | 60 s / 3 min | 360 s / 3 min | Longer valve opening in each sniffing step |
| [Pb07](MODBUS_REGISTERS.md#pb07) / [Pb08](MODBUS_REGISTERS.md#pb08) | HB 5.3, 6.4 | 60 s / 99 min | 60 s / 60 min | Pulse every 61 min instead of every 100 min ([Pb08](MODBUS_REGISTERS.md#pb08) is minutes in the handbook's parameter table) |
| [PH19](MODBUS_REGISTERS.md#ph19) | HB 5.3 | 16 (HRDS+ 30), 18 (HRDS+ 50) | 15 | Size code of the weaker size; no effect on operation (no air-quality probe) |
| [HD05](MODBUS_REGISTERS.md#hd05) | HB 5.3 | not checked | water valve | Water valve allocated to its output |

[V#341]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_17#901680
[V#356]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_18#931560
[V#358]: https://www.energiesparhaus.at/forum-sommer-entfeuchtung-per-kwl-sammlung-diy-ideen-fertige-produkte/79219_18#931566
[V#1]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_1#894751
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
