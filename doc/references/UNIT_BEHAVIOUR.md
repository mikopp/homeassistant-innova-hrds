# HRDS+ — how the unit behaves

How a hej.luft HRDS+ 30 or 50 behaves: its operating modes, what starts and stops
them, what runs in each, its limits and its quirks, and which registers command or
show it. This page is the **single source of truth** for that.

**How to read it**

* **Only the unit.** What the Home Assistant integration does on top is in
  [`../adr/`](../adr/README.md) (decisions) and the [README](../../README.md) (for users).
* **Applies to every HRDS+** unless a statement names a variant, size, firmware or
  equipment.
* **What we saw but do not understand yet is set apart** in a box *Observed, not yet
  explained*. Do not build on it. Once it is explained, it moves into the text
  (ADR-0043). `U1` is the [tested unit](UNIT_EVIDENCE.md#1-tested-units), so far the only one.
* **Every statement carries its source:** `[HB 6.3]` technical handbook, `[MB p.7]`
  Modbus manual, [V#76] forum post of the vendor, `[VC]` confirmed by the vendor,
  `[FW]` the vendor's parameter files, [T12] seen on a real unit, `[INFERRED]` our
  reading, without a source or test. All tags, the tests and the tested units:
  [`UNIT_EVIDENCE.md`](UNIT_EVIDENCE.md).
* **Settings are named without values,** because a unit can carry other values
  than intended. Meaning and range: [`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md);
  intended values: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md).
* **The controller is a general one.** It has registers that answer when read but have no
  function in the HRDS+. Do not change them; they are listed in
  [`MODBUS_REGISTERS_UNUSED.md`](MODBUS_REGISTERS_UNUSED.md) [V#203].

| Question | Section |
|----------|---------|
| What can it do, which variants and firmware exist? | [§1](#1-the-unit-at-a-glance) |
| How do air and water flow through it, what connects where? | [§2](#2-how-it-works) |
| What happens when it dehumidifies, cools or heats? | [§3](#3-operating-modes) |
| Who can switch it, change the season, raise a request, and how? | [§4](#4-who-controls-it) |
| What happens in which order at start and stop? | [§5](#5-start-and-stop) |
| Fan, compressor, valves and water temperature in detail | [§6](#6-the-parts-in-detail) |
| What do alarms stop? | [§7](#7-protections-and-alarms) |
| What can it not do, what is surprising? | [§8](#8-limitations-and-quirks) |
| Settings per function, decision logic as pseudo-code | [§9](#9-lookup) |

---

## 1. The unit at a glance

### 1.1 What it does

The HRDS+ sits in the supply air duct of a ventilation system (MVHR). A compressor
circuit dries the air, and the building's water or brine takes the heat away. It knows
two requests [HB 2.7, 6.1]:

* **DEU**: dehumidify.
* **INT** ("integration"): dehumidify and cool in summer, support heating in winter.

| | DEU | INT in summer | INT in winter |
|---|-----|---------------|---------------|
| Result | dry air, slightly below room temperature | dry and cold air | air warmed by the heating water |
| Compressor | on | on | off |
| More | [§3.3](#33-dehumidify-deu) | [§3.4](#34-cool-in-summer-int) | [§3.6](#36-heat-in-winter-int) |

It has no heat source of its own and no mode that only ventilates [HB 2.6.2, 2.7].

### 1.2 Variants

Product code `HRDS+ 30 H R K DC` [HB 2.4]:

| Field | Values | Meaning |
|-------|--------|---------|
| `HRDS+` | — | Inverter (variable-speed) compressor |
| `30` / `50` | size | Total airflow up to 300 / 500 m³/h. Both use the same compressor, limited differently by parameters [V#1]. Capacity: [technical data](README.md#technical-data-airflow-capacity-power) |
| `H` | — | Horizontal (ceiling) installation |
| `R` | optional | With recirculation: own fan, motorised damper, air filter [HB 2.1] |
| `K` | — | Controller version K |
| `DC` | — | Dehumidification and cooling |

There are four units: 30 and 50, each with and without recirculation, all `K DC`
[HB 2.8].

| Aspect | `R` (with recirculation) | non-`R` (supply air only) |
|--------|--------------------------|---------------------------|
| Air connections | Supply duct from the MVHR **plus** a room-air inlet [HB 3.7.1] | Supply duct only [HB 3.7.2] |
| Own fan, damper, filter | Yes [HB 2.1] | No [HB 2.1, 3.7.2] |
| Airflow through the coils | MVHR supply + room air, up to 300 / 500 m³/h in total [HB 3.7.1] | Only what the MVHR pushes [HB 3.7.2] |
| During a request | Damper opens and fan runs, always ([§6.2](#62-recirculation)) [HB 2.7, 6.5; [V#44], [V#76]] | Works on the MVHR's airflow alone [HB 3.7.2] |
| Typical use of the `VMC` contact | **Lower** the MVHR speed during requests, for more recirculation [HB 4.5] | **Raise** the MVHR speed during requests [HB 4.5] |
| Weight (30 / 50) | 46 / 57 kg [HB 10] | 43 / 54 kg [HB 10] |

Telling them apart over Modbus:

* **Size:** on the type plate [HB 2.3]. No register measures or reports it. [PH19_MinPPM_AirQuality](MODBUS_REGISTERS.md#ph19)
  holds hej.luft's size code: 15 or 16 = HRDS+ 30, 17 or 18 = HRDS+ 50 [HB 5.3, VC]. It is a stored
  setting, so a wrong parameter file makes it wrong.
* **`R`:** the damper output [outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134) reads 0 or 1 on an `R` unit [[T5], [T11]]. That a
  non-`R` unit reads 2 (disabled) is [INFERRED]. [PG01_MachineType](MODBUS_REGISTERS.md#pg01) is not
  the `R` flag: it says whether a machine has an exhaust fan besides the supply fan, and is 0
  on every HRDS+, also on an `R` unit [HB 5.3, FW; [T5]].
* **Cooling and heating:** [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) = 0 switches INT off in both seasons [HB 6.1.3]. It is a
  setting, not a detection of hardware.
* **Controller:** device identification (FC 43) returns `EVCO`, a product code and the
  firmware [T1]. Whether the code differs between variants is not known, also to the
  vendor [VC].

### 1.3 Firmware versions

[VC]:

| Version | Units | Notes |
|---------|-------|-------|
| 4.7 and lower | 2025 models | No support for the CNU2 display; the recirculation damper sometimes closes too early |
| 9.2 | 2026 models | CNU2 support, new parameter sets; the same damper fault |
| 9.3 | units upgraded to it; as far as we know, none shipped with it from the factory | No known faults |
| 9.4 | built from November 2026 | Same functions as 9.3, for a new controller board with plug-in connectors; does not run on the older board |

* 9.3 is the last version for boards built before November 2026 [VC]. A unit that reports
  `V01.00.09.02` has 9.2 [INFERRED]. The version "from March 2026" with the damper fix
  [V#68] is read as 9.3 installed as an update [INFERRED].
* **The difference that matters is the damper at the end of a request** ([§5.2](#52-stop)).
* **Addresses stay the same:** no parameter changes its Modbus address between the
  revisions of hej.luft's parameter definitions; the 9.3 files have revision `AA09` [FW]. Whether 9.4 changes other registers
  is open ([`plans/todo.md`](../../plans/todo.md)).
* **An update resets every parameter** to the controller's generic defaults, which do not
  suit the HRDS+. The parameter file for the size must be loaded afterwards, or the values
  written over Modbus [FW, VC]. The files leave [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) at 0, so on/off over Modbus is off
  afterwards [FW]. Steps: [`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md).

---

## 2. How it works

![Air and water paths for dehumidifying, cooling in summer and heating in winter: the internal valve sends the water through condenser and register, or through the condenser only; the compressor is off when heating](../images/unit/air-water-paths.svg)

*Air and water in the three modes. Dashed: off or without flow. Sources: HB 2.1, 2.6, 2.7, 3.7.1, 6.4.*

In the picture: [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) (INT also raises DEU in summer);
[PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) (lowest water temperature for the compressor).

### 2.1 Air path

1. MVHR supply air, on `R` mixed with room air, passes the **evaporator**, which cools it
   below the dew point, so moisture condenses [HB 2.6].
2. Directly behind it sits the **water register** ("Nachheizregister"), a water coil that
   warms the dried air again, or leaves it cold [HB 2.6, 2.6.3].
3. The compressor changes its speed to hold the evaporator at its setpoint [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11),
   whatever the airflow [HB 2.6, 6.3; [T12]].

Choosing the evaporator setpoint [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11):

* One setpoint serves both requests. The vendor suggests 6.0 °C (the default) for DEU,
  for the most dehumidification, and 11 °C for INT: less dehumidification but warmer
  supply air, so less risk of condensation on uninsulated ducts [VC].
* For cooling the vendor also names 10 to 12 °C [V#7]. The lower the setpoint during INT, the
  colder the supply air, and the more likely it condenses on uninsulated ducts.
* Keep it between 5 and 12 °C, also when a home automation writes it per request
  [VC; [V#106]]. The compressor's data sheet gives −15 to +12 °C as evaporating
  temperature [V#106].

Refrigerant: R410A, hermetically sealed [HB 2.6.3].

### 2.2 Water path

Water enters the **plate condenser**, which takes the heat from the refrigerant and sits
outside the airflow. Then an **internal on/off 3-way valve** decides [HB 2.6.1, 2.7]:

* **Open**: water flows through the condenser **and** the water register. The condenser's
  heat warms the dried air again (DEU), or heating water warms the air (INT in winter).
* **Closed**: water flows through the condenser only. All heat leaves with the water and
  the air stays cold (INT in summer).

The valve is not proportional: the supply air is either well below room temperature or
near it [HB 2.6.1]. It never shuts the water off. Water can flow through the unit in every
state; closing the circuit takes an external valve [V#186].

The **external valve V3V** (230 V) and the **pump output PM** always switch together
(relay K5) [HB 4.5].

**Water flow** decides how well it works:

* Handbook: 1.5–3.0 l/min (30) or 2.5–4.0 l/min (50) at 16 °C inlet, set with the internal
  valve open. At the right flow DEU supply air is slightly below room temperature
  [HB 3.8.5, 8.2].
* More flow lowers the supply air further. That can be wanted [HB 3.8.5]; with very cool
  water or brine the air can get colder than wanted, so throttle there [V#193].
* Vendor's guide values, read as those of the HRDS+ 30 ([#115](https://github.com/mikopp/homeassistant-innova-hrds/issues/115)); for the 50 the handbook's
  range applies, and no source gives a hard upper limit:

  | Use | Flow |
  |-----|------|
  | Dehumidify, supply air only or cold water such as brine | 1.5–2.0 l/min [[V#118], [V#160]] |
  | Dehumidify with recirculation and 20–21 °C water | 2.5–3.0 l/min [V#160] |
  | Also cool the air | more than that [V#160], about 4.0–5.0 l/min [V#118] |

* The pressure drop rises steeply: about 4–7 kPa at 1.5–2.0 l/min, 11–17 kPa at
  2.5–3.0 l/min (HRDS+ 30) [V#160]. That is more than an underfloor-heating or
  concrete-core circuit has, so a plain branch off the manifold very likely gets too little
  flow [V#149]; for the low range it can be enough [V#160].
* **Too little water makes itself worse:** the condenser cannot get rid of the heat, the
  evaporator misses its setpoint, the compressor works harder and adds more heat, until the
  unit stops on high pressure ([hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details)).
  Supply air warmer than the air entering the unit while dehumidifying means the flow is
  already too low [V#358]. How to check it: [§6.3](#63-compressor).

### 2.3 Hydraulic connections

The drawings are in the [hydraulic plans](HRDS+_Hydraulikplaene_DE.pdf) [HB 3.8.6–3.8.8].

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
  as long as its own brine pump runs at a fixed speed [V#162]; on unit
  U1 it cost the HRDS+ its flow ([§6.7](#67-water-temperature)) [T38].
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

### 2.4 Terminals

| Terminal | Direction | Behaviour | Source |
|----------|-----------|-----------|--------|
| `OFF`–`OFF` | input | Closed = unit may be ON, open = forced OFF. Priority over the display. Factory: bridged. NO/NC set by [HB03_DI3_Configuration](MODBUS_REGISTERS.md#hb03). | [HB 4.4, 4.5, 6.6] |
| `E/I` | input | Open = summer, closed = winter (NO). Display has priority unless [PC11_PriorityChangeMode_Display](MODBUS_REGISTERS.md#pc11) = 1. NO/NC set by [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04). | [HB 4.4, 4.5, 6.6] |
| `DEU` | input | Closed forces a dehumidify request; stays active even with a display. NO/NC by [HA06_AI6_Allocation](MODBUS_REGISTERS.md#ha06). | [HB 4.5, 6.6] |
| `INT` | input | Closed forces an integration request (cool in summer, heat in winter). NO/NC by [HA07_AI7_Allocation](MODBUS_REGISTERS.md#ha07). | [HB 4.5, 6.6] |
| `FAN+`/`FAN−` | input 0–10 V | Fan speed request, linear across the active mode's band (0 V = band minimum, 10 V = band maximum); the higher of 0–10 V and display wins; > 10 V disables the signal. | [HB 4.5] |
| `V3V` | output 230 V | External 2-point valve; opens on a request; anti-stagnation pulses. | [HB 4.5, 6.4] |
| `PM` | output 230 V | Pump; **always switched together with V3V**. | [HB 4.5] |
| `VMC` | potential-free | Closed on every DEU or INT request, opens together with the recirculation damper. For the MVHR speed or the heat pump's cooling mode. It is output DO3 (relay K3), allocated as a second recirculation-damper output ([HD03_DO3_Allocation](MODBUS_REGISTERS.md#hd03) = 10): the controller gives DO1 (damper) and DO3 the same command, also on a blocking alarm and on firmware 9.2 [V#202]. When it opens therefore depends on the firmware ([§5.2](#52-stop)): on 9.2 at the end of the request, as HB 4.5 says, on 9.3 only after the run-on [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01), up to about 4 minutes later [INFERRED]. No register shows K3 itself, [outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134) shows the damper; the contact has not been measured. | [HB 2.7, 4.5, 5.3; FW; [V#68], [V#76], [V#202]] |
| `ALL` | potential-free | Closed while at least one alarm is active. | [HB 4.5] |
| `RS+`/`RS−` | Modbus RTU | Address, baud, parity, stop bits: [§4.6](#46-how-to-do-it-display-terminals-modbus); power-cycle after a change. | [MB p.11] |
| `12 0 C+ D−` | CAN | CNU2 display (A+/B− for the older CNU). | [HB 4.5, 4.6] |

* **Fixed internal inputs:** evaporator probe, water probe, high-pressure switch, and
  low-pressure switch with the frost thermostat on the same input [HB 6.3].
* **Analog outputs AO2 and AO3** are not used [HB 5.3; FW]. Modbus cannot set their value:
  an output can only be given one of the controller's own functions [[V#202]; HB 5.3]. So
  they cannot drive something of your own, such as a 0–10 V valve. [PT03_Return_FanSpeed_Test](MODBUS_REGISTERS.md#pt03) and [PT04_ExtDamperPerc_Test](MODBUS_REGISTERS.md#pt04) act
  in test mode only.
* **Forced fan:** an input given function 19 (normally closed) or 20 (normally open) runs
  the fan at [PF23_SupplyFan_ForcedByDI](MODBUS_REGISTERS.md#pf23) while active, shown in [Packed_logicDI2](MODBUS_REGISTERS.md#reg-258) bits 2–3
  [HB 5.3; MB p.13, p.20]. Whether that works on the free terminals M2 and M3 ([HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02), [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03)), and
  whether it needs a request or opens the damper, is untested [INFERRED].

---

## 3. Operating modes

### 3.1 What runs in which mode

`R` variant. A non-`R` unit has no damper and fan; the rest is the same
[HB 2.7, 3.7.2; INFERRED for its controller outputs].

| Mode | Damper / fan | Compressor | Internal valve | V3V + PM | `VMC` | Supply air | Source |
|------|--------------|------------|----------------|----------|-------|------------|--------|
| OFF | closed / off | off | open | closed | open | untreated | [HB 2.7] |
| Standby (ON) | closed / off | off | open | closed, except short pulses ([§6.6](#66-anti-stagnation-and-sniffing)) | open | untreated | [HB 2.7; [T13]] |
| DEU, summer | open / on | on | open | open | closed | dry, slightly below room temperature | [HB 2.6.1, 2.7, 6.2; [T11], [T12]] |
| INT, summer | open / on | on | **closed** | open | closed | dry and cold | [HB 2.6.1, 2.7, 6.2, 6.4] |
| DEU or INT, summer, cold water | open / on | **off** | open | open | closed | cooled and dried by the water | [HB 6.3]; valve [INFERRED from HB 6.4] |
| INT, winter | open / on | **off** | open | open | closed | warmed, if the water is warm | [HB 2.6.2, 2.7, 4.5, 6.4] |
| Blocking alarm | closed at once | off | — | closed at once | open | untreated | [HB 6.4, 6.5, 7.3; [V#202]] |

Seen on a real unit so far: OFF, standby and DEU in summer. The other modes come from the
documents ([not seen yet](UNIT_EVIDENCE.md#4-not-seen-yet)).

```mermaid
stateDiagram-v2
    [*] --> OFF
    OFF --> Standby: nothing holds it OFF
    Standby --> OFF: OFF from any source
    Standby --> Starting: DEU or INT request
    Starting --> Running: start sequence done
    Running --> Stopping: all requests ended
    Stopping --> Standby: stop sequence done
    Running --> OFF: OFF from any source (ramps down first)
    Standby --> Standby: anti-stagnation pulse
    Starting --> Blocked: blocking alarm
    Running --> Blocked: blocking alarm
    Blocked --> Standby: alarm cleared or reset
```

*States from HB 2.7, 6.2 to 6.5 and 7.3. On/off: [§4.1](#41-on--off), requests: [§4.3](#43-requests-deu-and-int), sequences:
[§5](#5-start-and-stop), alarms: [§7](#7-protections-and-alarms).*

### 3.2 OFF and standby

| | |
|---|---|
| **OFF** | Reacts to no request. Modbus and monitoring stay active [HB 2.7], alarms stay visible [HB 7.3]. No anti-stagnation pulses [HB 2.7, 3.8.7; [T14], [T37]] |
| **Standby** | ON without a request: waits for one, and opens V3V + PM for a short pulse at intervals ([§6.6](#66-anti-stagnation-and-sniffing)) |
| **Air** | The MVHR's air passes untreated. If water flows through the unit and no external valve stops it, the water warms or cools that air, because the internal valve is open [HB 2.7; [V#186]] |
| **Registers** | [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) (also names what holds it OFF), [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) |

### 3.3 Dehumidify (DEU)

| | |
|---|---|
| **Starts with** | Room humidity above its target, `DEU` contact, Modbus, or an INT request in summer with [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) = 1 ([§4.3](#43-requests-deu-and-int)) |
| **Runs** | Compressor, fan and damper (`R`), V3V + PM; internal valve open |
| **Air** | Dry and slightly below room temperature; colder with a high flow or cold water [HB 2.6.1, 2.7, 3.8.5] |
| **Limits** | Water above [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) blocks it (AL03) unless [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03) = 1 ([§6.7](#67-water-temperature)); water below [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08): [§3.5](#35-summer-with-cold-water-no-compressor); room temperature below [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13) holds it off [HB 6.1.1, 6.3, 7.4] |
| **Registers** | Command [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) (needs [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) = 1), effective request [DehumRequest](MODBUS_REGISTERS.md#reg-1121), fan limits [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28)..[PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10), compressor limits [PE06_CmpMod_MinPerc](MODBUS_REGISTERS.md#pe06)..[PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) |

Supply air the vendor measured with a dehumidify request on, evaporator at 5.8 °C, fan at
70 %, damper open; flow rates not given [V#116]:

| Case | Air before the coil | Water inlet | Supply air |
|------|---------------------|-------------|------------|
| Dehumidifying, internal valve open, limited flow | 24.2 °C | 18.5 °C | 22.6 °C |
| Dehumidifying, internal valve open, much higher flow | 24.2 °C | 17.5 °C | 17.0 °C |
| Cooling, internal valve closed | 23.3 °C | 17.5 °C | 10.7 °C |

With a high flow the supply air reaches about the water inlet temperature or slightly less.
With the valve closed it is a few K above the evaporator, whatever the flow [V#116].

### 3.4 Cool in summer (INT)

| | |
|---|---|
| **Starts with** | Room temperature above its target, `INT` contact, or Modbus ([§4.3](#43-requests-deu-and-int)); season summer |
| **Runs** | With [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) = 1 (default) INT also raises DEU: compressor, fan and damper (`R`), V3V + PM; internal valve **closed** [HB 2.7, 6.1.1, 6.3, 6.4] |
| **Air** | Dry and cold [HB 2.7] |
| **Limits** | Water above [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) blocks it (AL03), water below [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08): [§3.5](#35-summer-with-cold-water-no-compressor); [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) = 0 switches INT off [HB 6.1.3, 6.3, 7.4] |
| **Registers** | Command [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139) (needs [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) = 1), fan limits [PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27)..[PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09), compressor limits [PE21_MinPerc_CmpIntegration](MODBUS_REGISTERS.md#pe21)..[PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) |

* **It never cools without dehumidifying** while the compressor runs: the evaporator always
  condenses [HB 2.6].
* With [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) = 0 and no DEU request, INT does not start the compressor: fan, valve and pump
  run and only the water cools [INFERRED from HB 6.1.1, 6.3, 6.4; untested,
  [`plans/todo.md`](../../plans/todo.md)]. With a DEU request beside it the compressor runs
  and the internal valve is closed [HB 6.4].
* Uninsulated supply ducts can sweat; then [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) = 0 prevents an automatic cooling
  request [HB 6.1.3].

### 3.5 Summer with cold water: no compressor

| | |
|---|---|
| **When** | Summer, DEU or INT request, water below [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) [HB 6.3] |
| **Runs** | Fan and damper (`R`), V3V + PM; **the compressor stays off**, the cold water alone cools and dries the air [HB 6.3] |
| **Second step** | With [PU09_EnableCmpSecondStep](MODBUS_REGISTERS.md#pu09) = 1 the compressor joins if the request is still open after [PU10_DehumOutBandTime](MODBUS_REGISTERS.md#pu10). It stops when the request is satisfied, while the water keeps flowing; the request only counts as finished once [PU10](MODBUS_REGISTERS.md#pu10) has passed again [HB 6.3] |
| **Registers** | [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08), [PU09_EnableCmpSecondStep](MODBUS_REGISTERS.md#pu09), [PU10_DehumOutBandTime](MODBUS_REGISTERS.md#pu10); water temperature [AI_Twater](MODBUS_REGISTERS.md#reg-501) |

The water source decides how often this happens: brine is often below [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) early in
summer, while a heat pump in cooling mode delivers about 16–20 °C, so the compressor runs
[INFERRED from HB 3.8.6, 6.3].

Field report, not verified: an HRDS+ 50 on brine with its own pump cooled 290 m³/h from 23.0
to 18.9 °C without the compressor, with 13.7 °C brine at about 2 l/min [F#119]; at the lower
ventilation stage the air gets too cold unless the flow is reduced [F#156]. That more
airflow gives warmer supply air is [INFERRED].

### 3.6 Heat in winter (INT)

| | |
|---|---|
| **Starts with** | Room temperature below its target, `INT` contact, or Modbus ([§4.3](#43-requests-deu-and-int)); season winter |
| **Runs** | Fan and damper (`R`), V3V + PM; internal valve open, **compressor off** [HB 2.6.2, 2.7, 4.5, 6.4] |
| **Air** | Warmed only if the building delivers warm water [HB 2.6.2, 2.7] |
| **Limits** | Water below [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) for [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16): AL04, heating blocked until it is above [PC08](MODBUS_REGISTERS.md#pc08) + [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) [HB 7.4]. The Modbus manual says it starts only above [PC08](MODBUS_REGISTERS.md#pc08) + 2 K [MB p.7] |
| **Registers** | [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139) (needs [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) = 1), [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08), [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) |

* **Impossible on brine** ([§2.3](#23-hydraulic-connections)) [HB 3.8.7, 3.8.8].
* **Automatic heating:** [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) is limited to [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09)..[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10), both 14.0 °C by default. The
  handbook says this "prevents" automatic heating [HB 5.2.3, 6.1.2]. A unit with a room
  temperature still heats below [SEtH](MODBUS_REGISTERS.md#seth) − [PF12_DeadZone_Integration](MODBUS_REGISTERS.md#pf12) [INFERRED from HB 6.1.2]. To keep it
  from heating, lower [PH09](MODBUS_REGISTERS.md#ph09) first, then [SEtH](MODBUS_REGISTERS.md#seth) [INFERRED].

### 3.7 Dehumidify in winter

Set by [PU02_EnableWinterDehum](MODBUS_REGISTERS.md#pu02):

| [PU02_EnableWinterDehum](MODBUS_REGISTERS.md#pu02) | Effect |
|--------|--------|
| 0 (default) | No dehumidifying in winter [HB 5.3]; that this also stops the contact and Modbus is [INFERRED] |
| 1 "with water" | Dehumidifies with V3V + PM open [V#202] |
| 2 "without water" | V3V + PM stay closed unless there is an INT request too. **Not for the HRDS+**, which never dehumidifies without water; meant for the older HRDS with an on/off compressor [V#202] |

**Forbidden on brine:** the coil can freeze. Switch the unit OFF in winter there
[HB 3.8.7, 3.8.8].

---

## 4. Who controls it

![Automatic, contact and Modbus sources raise INT or DEU, any one is enough, and both pass an on/off gate that any OFF closes; a command over Modbus is ignored while the setting that permits it is 0](../images/unit/request-sources.svg)

*Any source raises a request; any OFF closes the gate. Modbus is ignored where its permission
is 0. Sources: HB 4.5, 5.1, 6.1; MB p.5.*

In the picture: [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105), [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139), [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) (commands over
Modbus: on/off, INT, DEU); [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02), [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27),
[PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) (permit these commands, in the same order); [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01)
(whether an OFF at the display counts); [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03) (whether an OFF from a time
program counts); [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) (INT function on or off); [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05)
(INT also raises DEU in summer); [PC12_Enable_OnOFF_by_INT_DEU](MODBUS_REGISTERS.md#pc12) (`DEU` and `INT` contacts start
the unit despite an open `OFF/OFF`).

The controller takes commands from the CNU2 display, the terminals and Modbus at the same
time [HB 2.2, 5.1].

### 4.1 On / off

The unit can be switched off from several places, here called **sources**. The unit is off
while any active source says OFF: **an OFF from any source beats every ON** [MB p.5].

Over Modbus two different registers are involved. Do not mix them up:

* The **request** [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) is the command itself: `0` = off, `1` = on.
* The **enable** [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) is only a permission: may Modbus switch the
  unit on and off? It is not an on/off switch. The request counts only while the enable is `1`.

[sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) names the source that holds the unit off, `5` means ON [MB p.9].
The sources [HB 4.5, 5.2.1; MB p.5]:

| Source | Says OFF when | Counts only if | [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) |
|--------|---------------|----------------|------|
| Display | switched off with the `ESC` key | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1 | `0` |
| `OFF/OFF` contact | the contact is open | always; exception: [PC12_Enable_OnOFF_by_INT_DEU](MODBUS_REGISTERS.md#pc12), below | `1` |
| Modbus | the request [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) is `0` | the enable [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) = 1 | `2` |
| Time program | a program says OFF | [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03) = 1 | `3` |
| Clock | the clock rules it off [INFERRED] | — | `4` |

* **Disabling Modbus on/off can switch the unit on, although nobody sent an ON.** Take this
  unit: the display is not in use ([PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0), the `OFF/OFF`
  contact is closed (the factory bridge), no time program runs, the enable
  [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) is 1 and the request
  [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) is 0. Only the Modbus request holds it off.
  * Set the **enable** [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) to 0: the unit ignores the request.
    Nothing says OFF now, so the unit switches ON; it was on within 30 s [T48]. With no
    DEU or INT request it is in standby.
  * To stop it again over Modbus, set the enable to 1 and the request to 0 [T48].
* [PC12_Enable_OnOFF_by_INT_DEU](MODBUS_REGISTERS.md#pc12) = 1: a `DEU` or `INT` **contact** starts the unit even
  with the `OFF/OFF` contact open [HB 4.5].
* Time programs: the handbook calls them switched off on the HRDS+ [HB 5.2.4].
* **Without a display:** with [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1 the unit stays OFF
  ("OFF by display") [HB 5.1; [T2]]. Setting it to 0 alone does not end that; the first ON
  request over Modbus ([Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) = 1) does, at once [T7]. From then
  on a Modbus OFF reads `off_by_bms` in [sm_UnitStatus](MODBUS_REGISTERS.md#reg-1104) [T14].
* [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0 only stops the display from switching the unit off. A
  fitted display still raises its automatic requests. Stopping those takes setpoints that
  raise none, or [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0, which switches its sensors off [V#136].

### 4.2 Season

* **With a display, the display owns the season,** unless [PC11_PriorityChangeMode_Display](MODBUS_REGISTERS.md#pc11) = 1; then the `E/I`
  contact does [HB 4.5, 5.2.4; MB p.6].
* **Without a display** the `E/I` contact decides, read through [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04): `4` = open contact is
  summer, `3` = open contact is winter. Modbus changes the season by writing [HB04](MODBUS_REGISTERS.md#hb04) [MB p.6];
  seen both ways with no contact wired [T31, T45]. [ModeStatus](MODBUS_REGISTERS.md#reg-1110) then names the digital input as
  the source [T45]. With a contact wired, `3` inverts its meaning
  [INFERRED from MB p.6].
* Any other value in [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) raises **AL25** and switches everything off [MB p.6].
* Season in force: [ModeStatus](MODBUS_REGISTERS.md#reg-1110) (with its source) and [Mode_OperatingMode](MODBUS_REGISTERS.md#reg-1583)
  [MB p.6, p.9].
* **Automatic season** ([PC05_ChangeMode_Type](MODBUS_REGISTERS.md#pc05): 0 manual, 1 manual + automatic, 2 automatic) is not intended
  for the HRDS+ [V#202]. [PC06_ChangeoverProbe](MODBUS_REGISTERS.md#pc06) picks the probe:
  * Room: summer above [PC09_SummerCommutationAir](MODBUS_REGISTERS.md#pc09), winter below [PC10_WinterCommutationAir](MODBUS_REGISTERS.md#pc10) [HB 5.3].
  * Water ([PC05_ChangeMode_Type](MODBUS_REGISTERS.md#pc05) = 2): [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) and [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) **change their meaning**: summer with the water
    below [PC07](MODBUS_REGISTERS.md#pc07), winter above [PC08](MODBUS_REGISTERS.md#pc08), in between the last season stays. The unit compares
    only at the end of an anti-stagnation cycle, or on a request after the water has flowed
    for [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07). With a water flow switch alarm (AL17) the last season stays [V#202].

### 4.3 Requests: DEU and INT

Any one source raises a request [HB 6.1]:

| Request | Automatic (display or room probe) | Contact | Modbus | Coupling |
|---------|-----------------------------------|---------|--------|----------|
| DEU | On above room humidity [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01) + [PU07_Dehumidity_Diff](MODBUS_REGISTERS.md#pu07), off below [PU01](MODBUS_REGISTERS.md#pu01); held off while the room is below [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13), back on above [PU13](MODBUS_REGISTERS.md#pu13) + [PU14_TRoomDIFF_enableDEU](MODBUS_REGISTERS.md#pu14) [HB 6.1.1] | `DEU` [HB 6.1.1] | Request [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) = 1, enable [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) = 1 [HB 6.1.1] | INT in summer with [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) = 1 also raises DEU [HB 6.1.1] |
| INT | Summer: on above [SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc) + [PF12_DeadZone_Integration](MODBUS_REGISTERS.md#pf12), off below [SEtC](MODBUS_REGISTERS.md#setc) − [PF12](MODBUS_REGISTERS.md#pf12). Winter: on below [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) − [PF12](MODBUS_REGISTERS.md#pf12), off above [SEtH](MODBUS_REGISTERS.md#seth) + [PF12](MODBUS_REGISTERS.md#pf12) [HB 6.1.2] | `INT` [HB 6.1.2] | Request [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139) = 1, enable [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) = 1 [HB 6.1.2] | — |

* **Modbus can add a request but not clear one of another source.** An automatic request
  ends with the unit off, with setpoints that raise none, or with [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0
  [HB 6.1; [V#136]].
* **What can be read:** the effective DEU request is [DehumRequest](MODBUS_REGISTERS.md#reg-1121) [MB p.9]. The
  effective INT request cannot be read, only the Modbus request [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139) and the contacts
  ([Packed_logicDI1](MODBUS_REGISTERS.md#reg-257)) [MB p.6, p.8; INFERRED that nothing else shows it].
* **Commands show late:** a written request or OFF reads back up to about 30 s later
  [[T8], [T11], [T39]].
* A Modbus request is ignored while its enable is 0 [MB p.5]: the request
  [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) has the enable [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02),
  [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139) has [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) and
  [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140) has [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28). For on/off that
  includes the OFF ([§4.1](#41-on--off)). A request written meanwhile is kept, seen on
  [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105) [T48]; it probably starts once the enable is turned on
  [INFERRED; untested, [`plans/todo.md`](../../plans/todo.md)].

### 4.4 Room sensors and setpoints

[SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc), [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) and [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01) only act when a display or an external probe gives a room
temperature or humidity [MB p.6]. They are limited to [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07)..[PH08_MaxValue_SetpointCold](MODBUS_REGISTERS.md#ph08), [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09)..[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10) and
[PH29_Min_Humidity_Setpoint](MODBUS_REGISTERS.md#ph29)..[PH30_Max_Humidity_Setpoint](MODBUS_REGISTERS.md#ph30) [HB 5.3]; a unit can be delivered with limits that leave one value only
[T2].

| Equipment | Settings | Room values | Automatic requests | Season owner | Source |
|-----------|----------|-------------|--------------------|--------------|--------|
| CNU2 display | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1, [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 6 | display's own sensors | yes | display ([PC11_PriorityChangeMode_Display](MODBUS_REGISTERS.md#pc11) = 0) or `E/I` ([PC11](MODBUS_REGISTERS.md#pc11) = 1) | [HB 5.1, 6.7, 8.1] |
| CNU2 display, external humidity probe | [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 5, [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) = 53 / 54 | display temperature, humidity on AI3 | yes | as above | [HB 6.7] |
| No display, external probes | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0, [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0, [HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02) = 45, [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) = 53 / 54 | AI2: NTC 10 kΩ B3435; AI3: 4–20 mA or 0–10 V | yes | `E/I` or [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) | [HB 6.7; MB p.6]; untested |
| **Headless**: no display, no probes | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 0, [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 0, [HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02) = [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) = 0 | none | **no**: only contacts and Modbus; setpoints have no effect | `E/I` or [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) | [HB 5.1, 8.1; MB p.6; [T7], [T15]] |
| Display set but none fitted | [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1 | — | — | — | Stays "OFF by display" [HB 5.1; [T2]] |

* [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00) = 1 or 2 is for the older CNU display.
* Probe alarms (AL28, AL34) are meant to fire when a configured source is missing [HB 7.3].
  A headless unit raises none [T15].
* A missing probe reads a fixed error value, not 0
  ([`MODBUS_REGISTERS.md` §5.4](MODBUS_REGISTERS.md#54-sensors-and-probes)) [T3].
* The default of [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) is 14.0 °C [HB 5.3, 6.1.2; FW; [T2]]. The Modbus manual's 20.0 °C
  [MB p.6] does not fit the HRDS+
  ([#114](https://github.com/mikopp/homeassistant-innova-hrds/issues/114)).
* **The unit does not use the outdoor temperature**: the handbook marks it "N/A" on the
  HRDS+ [HB 5.2.4]. Cooling with cold water and no compressor
  ([§3.5](#35-summer-with-cold-water-no-compressor)) goes by the water temperature.
* **The unit does not know its supply air temperature** [[T18]]: none of its input functions
  is a supply air probe [HB 5.3]. Register [AI_Tdischarge](MODBUS_REGISTERS_UNUSED.md#reg-503) is for a probe on the
  compressor's outlet, which the HRDS+ does not have; it has no exhaust air probe
  ([AI_Texhaust](MODBUS_REGISTERS_UNUSED.md#reg-502)) either.

> [!NOTE]
> **Observed, not yet explained (U1).** With no room temperature the interlock [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13) did
> not stop a Modbus dehumidify request, at [PU13](MODBUS_REGISTERS.md#pu13) = 10 °C [T15]. Whether it does at the
> handbook's 22 °C, or for the `DEU` contact, is untested
> ([`plans/todo.md`](../../plans/todo.md)).

### 4.5 After a power cut

* The on/off state set over Modbus is kept: the unit comes back as it was [T30]. Parameters
  are kept in non-volatile memory [[T7], [T30], [T40]]. A limit of write cycles is not documented
  [INFERRED that there is one].
* Whether a Modbus DEU or INT request survives is untested
  ([`plans/todo.md`](../../plans/todo.md)).
* The clock is lost after a long power cut (AL26) [HB 5.2.4].

### 4.6 How to do it: display, terminals, Modbus

Addresses and write recipes:
[`MODBUS_REGISTERS.md` §10](MODBUS_REGISTERS.md#10-common-operations).

| Action | CNU2 display | Terminals | Modbus | Notes |
|--------|--------------|-----------|--------|-------|
| Switch on / off | Hold `ESC` 2 s (needs [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01) = 1) [HB 5.2.1] | `OFF/OFF` contact [HB 4.5] | Request [Status_OnOff_byBMS](MODBUS_REGISTERS.md#reg-1105), enable [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02) = 1 [MB p.5] | Any OFF wins ([§4.1](#41-on--off)) |
| Change season | User menu [HB 5.2.4] | `E/I` contact [HB 4.5] | Write [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) 4 / 3 [MB p.6] | Who owns it: [§4.2](#42-season) |
| Dehumidify | Automatic from the humidity target [HB 5.2.3] | `DEU` contact [HB 4.5] | Request [Status_Dehum_byBMS](MODBUS_REGISTERS.md#reg-1140), enable [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) = 1 | [§3.3](#33-dehumidify-deu), [§3.7](#37-dehumidify-in-winter) |
| Cool / heat | Automatic from the temperature target [HB 5.2.3] | `INT` contact [HB 4.5] | Request [Status_Integ_byBMS](MODBUS_REGISTERS.md#reg-1139), enable [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27) = 1, and [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) = 1 | [§3.4](#34-cool-in-summer-int), [§3.6](#36-heat-in-winter-int) |
| Target humidity | Humidity screen [HB 5.2.3] | — | [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01) | Limited to [PH29_Min_Humidity_Setpoint](MODBUS_REGISTERS.md#ph29)..[PH30_Max_Humidity_Setpoint](MODBUS_REGISTERS.md#ph30) ([§4.4](#44-room-sensors-and-setpoints)) |
| Target temperature | Temperature screen [HB 5.2.3] | — | [SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc) / [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth) | Limited to [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07)..[PH08_MaxValue_SetpointCold](MODBUS_REGISTERS.md#ph08) / [PH09_MinValue_SetpointHot](MODBUS_REGISTERS.md#ph09)..[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10) ([§4.4](#44-room-sensors-and-setpoints)) |
| Fan speed | Fan screen, hold ↑/↓ 2 s while the fan runs [HB 5.2.3] | `FAN` 0–10 V [HB 4.5] | Not possible; only the limits can be changed | [§6.1](#61-fan) |
| Reset an alarm | Alarm menu, hold OK 3 s [HB 5.2.4] | — | Reset registers (AL11, AL12, AL18) [MB p.10] | Only once the cause is gone [HB 5.2.4] |
| Reset the filter alarm AL22 | Alarm menu, or fan hours to 0 [HB 7.4] | — | Write 0 to [PM01_SupplyFan_Hours](MODBUS_REGISTERS.md#pm01) [MB p.9] | The registers count whole hours; the display shows them ÷ 10 as "Hours x10" [[T29]; HB 5.3] |
| Time programs | Time program menu; off as delivered [HB 5.2.4] | — | [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03) | Can hold the unit OFF and block the compressor |
| Clock | `CLOCK` line [HB 5.2.4] | — | — | |
| Modbus address, baud, parity, stop bits | Installer menu → MODBUS [MB p.11] | — | [PH11_Modbus_Address](MODBUS_REGISTERS.md#ph11)–[PH14_Modbus_StopBit](MODBUS_REGISTERS.md#ph14), writable [V#202], against "only at the display or service software" [MB p.5]; not tested | The connection is lost until the gateway follows [V#202]; power-cycle after a change [MB p.11] |
| Other parameters | Service to manufacturer menus (passwords; manufacturer only while OFF) [HB 5.2.4] | — | Most are holding registers ([§6 to §8](MODBUS_REGISTERS.md#6-maintenance-menu-level-2)) | Changes can void the warranty [HB 5.2.4] |

**A refused write can still change the value:** [PM88_Calibration_RemoteFansProbe](MODBUS_REGISTERS.md#pm88) written above its maximum answered
with exception 04, but then held the maximum instead of the old value [T46]. Whether other
parameters do the same is not known.

---

## 5. Start and stop

![Timeline of request, water valve and pump, damper and VMC contact, fan and compressor at start and stop, with the two damper behaviours by firmware](../images/unit/start-stop.svg)

*Start and stop, not to scale. Sources: HB 4.5, 6.2 to 6.5, 8.2; damper by firmware: hej.luft's update guide.*

In the picture: [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) (the fan waits for the damper);
[PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01), [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03), [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) (the compressor waits: since its last
stop, its last start, the fan start); [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28), [PE30_Time_Level1](MODBUS_REGISTERS.md#pe30) (start speed,
and how long it is held); [PE02_TminOnCmp](MODBUS_REGISTERS.md#pe02) (minimum time on for the compressor);
[Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) (valve closing delay); [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03),
[PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26) (fan run-on: time and speed).

### 5.1 Start

1. A source raises a request [HB 6.1].
2. V3V + PM open, the damper opens, `VMC` closes [HB 6.4, 6.5, 4.5; this order: [V#76]].
3. The fan starts [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) after the damper, which needs that time to open fully
   [HB 6.2, 6.5; [T11]].
4. The compressor starts at the earliest [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) after the fan, and only when the safety times
   allow: [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01) since it last stopped, [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03) since it last started [HB 6.3]. It runs at the
   start speed [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) for [PE30_Time_Level1](MODBUS_REGISTERS.md#pe30), then follows the evaporator temperature [HB 6.3].

**Expect at least 7 minutes from the request to the compressor** [HB 8.2]; seen about 7 to 8.5
minutes in three starts [T32]. hej.luft has asked whether that time may be shortened
[V#202].

The compressor does not start while a blocking alarm is active, a time program blocks it, the
room is colder than [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13), or in summer the water is colder than [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) [HB 6.3].

> [!NOTE]
> **Observed, not yet explained (U1).** [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01), [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) and the safety times do not add up to
> these minutes: the wait counted from the request or the fan, also when [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01) and [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03)
> were long over, and [CmpStatus](MODBUS_REGISTERS.md#reg-1122) read OFF all the while [[T11], [T18], [T32]]. The vendor: it comes
> from [PE01](MODBUS_REGISTERS.md#pe01) to [PE04](MODBUS_REGISTERS.md#pe04) [V#202]. Which one, and from when, is open
> ([#95](https://github.com/mikopp/homeassistant-innova-hrds/issues/95)).
>
> The fan status read OFF, never Wait ON, between the damper opening and the fan starting
> [T35], where the handbook has Wait ON [HB 6.2] ([`plans/todo.md`](../../plans/todo.md)).

### 5.2 Stop

1. The last request ends [HB 6.3].
2. The compressor stops once it has run for [PE02_TminOnCmp](MODBUS_REGISTERS.md#pe02): it slows down with [PE24_RampSpeed_RPS](MODBUS_REGISTERS.md#pe24) to its minimum
   speed, then with [PE26_RampSpeedMinStep_RPS](MODBUS_REGISTERS.md#pe26) to zero [[V#76]; HB 6.3]. On an OFF or a blocking alarm it slows
   down with [PE25_RampSpeedAlarmOFF_RPS](MODBUS_REGISTERS.md#pe25) instead [HB 6.3].
3. V3V + PM stay open for [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01), so water keeps flowing meanwhile [HB 6.4].
4. The fan keeps its minimum run time [PF01_MinTimeOnFan](MODBUS_REGISTERS.md#pf01). After the compressor has stopped it runs on for [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03)
   at [PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26) ([PF03](MODBUS_REGISTERS.md#pf03) = 0: no run-on), and **in any case until V3V has closed** [HB 6.2].
5. The damper closes, and the `VMC` contact opens with it [V#202]. **When, depends on the
   firmware:**

   | Firmware | Damper and `VMC` contact |
   |----------|--------------------------|
   | 9.2 and lower | Close at once when the request ends. Valve and fan go on for [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01), so the fan can blow against the closed damper: a slight hiss [FW, VC] |
   | 9.3 and newer | Close only when the compressor is off and V3V is closed [HB 6.5; FW, VC] |

   HB 4.5 has the contact open at the end of the request, which fits 9.2 only.

6. The wait for the next anti-stagnation pulse begins ([§6.6](#66-anti-stagnation-and-sniffing)) [HB 6.4].

**[Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) therefore has a different intended value per firmware:**

* 9.3 and newer: 250 s keep the water flowing until the compressor has slowed down [VC].
* 9.2: 30 s keep the hiss rare and short, at the cost of the compressor running a moment
  without water flow, which Innova considers harmless [VC].
* Workaround on 9.2: [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) = 0. Valve output, fan and damper stop with the request, while the
  compressor runs on until it is down to 20 Hz, so water or brine must keep flowing until then
  [VC]. Only where the flow is controlled outside the unit: if the unit's `PM` or `V3V` drives
  it, the flow stops while the compressor still runs [INFERRED from VC]. A pump controlled from
  outside can follow the compressor: on while [CmpStatus](MODBUS_REGISTERS.md#reg-1122) reads ON, Wait ON or Wait OFF [VC].

> [!NOTE]
> **Observed, not yet explained (U1).** After a stop by AL03 the compressor output fell from
> 45 % to 0 within 3 to 4 minutes [T38]. The two ramps explain that (calculated: 174 s), but not why
> the compressor status already read OFF meanwhile. Two normal stops were faster than the ramps:
> about 35 s from 26.5 %, where they give about 65 s [[T19], [T36]]
> ([#94](https://github.com/mikopp/homeassistant-innova-hrds/issues/94)).

---

## 6. The parts in detail

### 6.1 Fan

`R` variant; a non-`R` unit has no fan.

![A fan request of 0 to 100 % or 0 to 10 V is scaled linearly between the minimum and maximum speed, and the higher request wins](../images/unit/fan-band.svg)

*From request to fan speed, with the handbook's default limits. Sources: HB 4.5, 5.3, 6.2; MB p.7.*

In the picture: [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28), [PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10) (minimum and maximum speed
for DEU); [PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27), [PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09) (the same for INT);
[PF31_IntegrationType](MODBUS_REGISTERS.md#pf31) (whether the display and the FAN input count during INT).

* **The fan runs with a request and never without one.** No command starts it alone
  [HB 2.7, 6.2; MB p.5, p.14–15].
* **Its speed lies between a minimum and a maximum**: [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28)..[PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10) for DEU, [PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27)..[PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09) for
  INT [HB 6.2; MB p.7]. They are set at commissioning [HB 5.2]; hej.luft has used a minimum of
  30 % without problems [VC].
* **Two sources choose the speed in between:** the display's fan screen and the 0–10 V input.
  Each is scaled linearly into the range (0 % or 0 V = minimum, 100 % or 10 V = maximum), and
  the higher one wins [HB 4.5, 6.2]. [PM88_Calibration_RemoteFansProbe](MODBUS_REGISTERS.md#pm88) corrects the input by up to ±10 % [HB 5.3]. They act during DEU, and during INT with [PF31_IntegrationType](MODBUS_REGISTERS.md#pf31) ≠ 0; the
  display only while time programs are off ([PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03)) [HB 6.2]. Neither has been tested.
* **With neither, the fan runs at the minimum** [[T16], [T18]].
* During INT with [PF31_IntegrationType](MODBUS_REGISTERS.md#pf31) = 0 or 2 the room temperature adds its own request: the speed steps by
  [PF11_IncDecStepFans](MODBUS_REGISTERS.md#pf11) every [PF13_TimeDZ_Integration](MODBUS_REGISTERS.md#pf13) outside the dead band [PF12_DeadZone_Integration](MODBUS_REGISTERS.md#pf12). It needs a room temperature [HB 5.3].
* **Modbus cannot set the speed,** only the limits [[V#132]; HB 4.5]. A raised minimum raises a
  running fan [T25].
* [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) looks like a command because it is listed as writable [MB p.18], but it mirrors the
  display's request: "read only" [HB 5.3]. A written value has no effect or is refused
  [[T23], [T27], [T28]].
* Read [outAO_SupplyFan](MODBUS_REGISTERS.md#reg-639) for the actual speed [MB p.7; [T16]]. [actRPMsupplyFan](MODBUS_REGISTERS.md#reg-1117)
  needs a speed sensor on an input, which the HRDS+ does not have set up, so it reads 0 while
  the fan runs [HB 5.3; [T16], [T21]]. One register per source shows its request: room
  temperature [FanIntegration_Request](MODBUS_REGISTERS.md#reg-1112), display [SupplyFan_ManualRequest](MODBUS_REGISTERS.md#reg-1114), time programs [Supply_TimeBandsRequest](MODBUS_REGISTERS.md#reg-1115), 0–10 V
  [SupplyFan_RemoteRequest](MODBUS_REGISTERS.md#reg-1116) [MB p.14–15]; the 0–10 V request does not change the fan
  screen [HB 6.2].
* After the request the fan runs on at [PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26) ([§5.2](#52-stop)). [PF07_MinSpeedSupplyFan_VMC](MODBUS_REGISTERS.md#pf07)..[PF08_MaxSpeedSupplyFan_VMC](MODBUS_REGISTERS.md#pf08) limit that speed, and the
  setpoints of the time programs [FSC_SupplyFan_Comfort](MODBUS_REGISTERS.md#fsc), [FSE_SupplyFan_Economy](MODBUS_REGISTERS.md#fse) and [FSN_SupplyFan_Night](MODBUS_REGISTERS.md#fsn) [HB 5.3]. How a time
  program's speed combines with the other requests is not documented [HB 6.2].
* AL16 (water frost protection) stops the fan [HB 7.3].
* Status: Disabled, OFF, Wait ON (waiting to start), ON, Wait OFF (running on), Alarm
  [HB 6.2].

> [!NOTE]
> **Observed, not yet explained (U1).** A lowered minimum [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28) did not slow the running fan, two
> times out of two [[T24], [T26]]. No source says why. Open: whether the next run starts at the new
> minimum, whether INT behaves the same, and whether a lowered maximum slows the fan
> ([`plans/fan-speed-tests.md`](../../plans/fan-speed-tests.md)). Whether [SupplyFan_RemoteRequest](MODBUS_REGISTERS.md#reg-1116) holds the input's percentage or the
> scaled speed is open too.

### 6.2 Recirculation

`R` variant.

* **Every DEU and INT request opens the damper and runs the fan** [HB 2.7, 6.5; [V#44], [V#76]];
  seen for DEU [T11]. "Without recirculation" is the other hardware variant, not an operating
  mode [HB 2.1, 2.8, 3.7.2], and no register selects it [MB]. Setting the fan to 0 does not
  help: the damper opens anyway [V#78].
* **The recirculated air cools the inverter,** whose heat sink sits in that section. The MVHR's
  air cools the other electronics "slightly" [V#44]. No register shows the inverter's
  temperature and no alarm for it is documented [MB, HB 7.4], so nothing over Modbus could guard
  a run without that air.
* **Running without recirculation is not really intended** ("eigentlich nicht vorgesehen")
  [V#202]. The vendor names only a user's workaround that gives the outputs other functions
  [V#205]. Whether the compressor may run that way is open
  ([#96](https://github.com/mikopp/homeassistant-innova-hrds/issues/96)), and so is whether the
  outputs ([HC03_AO3_Allocation](MODBUS_REGISTERS.md#hc03), [HC04_AO4_Allocation](MODBUS_REGISTERS.md#hc04), [HD01_DO1_Allocation](MODBUS_REGISTERS.md#hd01)) can be changed while the unit runs: the vendor is not sure
  [V#78], and at the display their menu opens only while it is OFF [HB 5.3].
* **Is it recirculating?** No single register says so: damper output [outDO_RecircDamper](MODBUS_REGISTERS.md#reg-1134) on and the fan
  running.
* Too little airflow shows as AL11 (low pressure or frost thermostat) [HB 6.3, 7.4].
* If the room-air inlet is teed into the MVHR's extract duct, supply air can short-circuit into
  the extract while the damper is open and the fan slow or stopped; a backdraft valve in that
  branch prevents it [INFERRED from HB 3.7.1].

On a **non-`R` unit** the heat sink sits in the MVHR's airflow all the time [V#44]. What its
controller reports for fan and damper is not known; no such unit has been read.

> [!NOTE]
> **Observed, not yet explained (U1).** When the fan started, the supply air of the MVHR, which
> runs at constant flow, dropped from 163 to 115 m³/h for about a minute and then recovered
> [T18]. Seen in one installation.

### 6.3 Compressor

![Compressor output scale: the HRDS+ 30 works at 20 to 55 %, the HRDS+ 50 at 20 to 68 %, every start goes to 45.2 %, and the compressor must never go above 69.5 %](../images/unit/compressor-range.svg)

*Range of the compressor for both sizes. Sources: the vendor's table below; HB 6.3.*

In the picture: [PE06_CmpMod_MinPerc](MODBUS_REGISTERS.md#pe06), [PE21_MinPerc_CmpIntegration](MODBUS_REGISTERS.md#pe21) (minimum for DEU and for
INT); [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07), [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) (maximum for DEU and for INT);
[PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) (start speed); [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29) (upper design limit);
[PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27) (reference value).

**When it runs**

* On with: INT in summer with [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) = 1, `DEU` contact, room humidity above [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01) + [PU07_Dehumidity_Diff](MODBUS_REGISTERS.md#pu07), or
  Modbus DEU with [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28) = 1. Off when none of them is left [HB 6.3]. What stops it from
  starting: [§5.1](#51-start).
* Safety times: [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01) minimum off, [PE02_TminOnCmp](MODBUS_REGISTERS.md#pe02) minimum on, [PE03_TonOnCmp](MODBUS_REGISTERS.md#pe03) between two starts, [PE04_TminFanCmp](MODBUS_REGISTERS.md#pe04) after the
  fan [HB 6.3]. After a stop with the request still on, the status reads Wait ON for [PE01](MODBUS_REGISTERS.md#pe01),
  then ON [HB 6.3; [T33]].
* **It stops by itself during a long request, and that is normal.** Below the start speed [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) for
  longer than [PE32_MaxTime_UnderLevel1](MODBUS_REGISTERS.md#pe32) (minutes), it switches off so that its oil returns, waits its safety time
  and starts again [HB 6.3]. With [PE32](MODBUS_REGISTERS.md#pe32) = 90 it stopped 92 to 94 minutes after each start
  and came back about 6 minutes later; the evaporator rose to about 15 °C meanwhile [T34].

**How fast it runs**

* It holds the evaporator at [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11): above [PU11](MODBUS_REGISTERS.md#pu11) + [PU12_Evaporation_DeadZone](MODBUS_REGISTERS.md#pu12) the output rises by [PE08_PercIncDec_CmpMod](MODBUS_REGISTERS.md#pe08) every [PE09_TimeIncDec_CmpMod](MODBUS_REGISTERS.md#pe09), below
  [PU11](MODBUS_REGISTERS.md#pu11) − [PU12](MODBUS_REGISTERS.md#pu12) it falls [HB 6.3].
* Limits: [PE06_CmpMod_MinPerc](MODBUS_REGISTERS.md#pe06)..[PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07) for DEU, [PE21_MinPerc_CmpIntegration](MODBUS_REGISTERS.md#pe21)..[PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) for INT [HB 6.3]. 100 % stands for [PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27) = 115 rps
  [HB 6.3; [V#91]]:

  | Output | Speed | What | Parameter |
  |--------|-------|------|-----------|
  | 100 % | 115 rps | Reference value | [PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27) |
  | 69.5 % | 80 rps | Limit of the compressor's data sheet: **never go above** | [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29) |
  | 68 % | 78.2 rps | Maximum of the HRDS+ 50 | [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07), [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) |
  | 55 % | 63.3 rps | Maximum of the HRDS+ 30, whose smaller coils become marginal at low airflow | [PE07_CmpMod_MaxPerc](MODBUS_REGISTERS.md#pe07), [PE22_MaxPerc_CmpIntegration](MODBUS_REGISTERS.md#pe22) |
  | 45.2 % | 52 rps | Start speed | [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) |
  | 20 % | 23 rps | Minimum of both sizes | [PE06_CmpMod_MinPerc](MODBUS_REGISTERS.md#pe06), [PE21_MinPerc_CmpIntegration](MODBUS_REGISTERS.md#pe21) |
  | 13 % | 15 rps | Lower design limit, not released | — |

  Source: [V#91]; not released: [V#198].
* **The maximum** can be lowered to make the unit quieter; the vendor recommends 46 to 69.5 %
  [V#198], because every start goes to 45.2 % to lubricate the compressor quickly [V#116].
* **The minimum** should be 20 to 40 % [V#198]. The data sheet allows 13 % under ideal
  conditions, but then the oil supply is at risk [V#198]. At 20 % the compressor can vibrate a
  little, depending on the mounting; the vendor set 30 % on one installation [V#198].
* **Do not change [PE27_MaxRPS_Cmp](MODBUS_REGISTERS.md#pe27), [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) and [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29):** fixed values for this compressor [[V#198], [V#200]].
* When the speed passes [PE28_Frequency_Level1](MODBUS_REGISTERS.md#pe28) it is held there for [PE30_Time_Level1](MODBUS_REGISTERS.md#pe30) before it rises further [HB 6.3]. The
  handbook describes a second such hold at [PE29_Frequency_Level2](MODBUS_REGISTERS.md#pe29) for [PE31_Time_Level2](MODBUS_REGISTERS_UNUSED.md#pe31); the vendor says this level is not
  used on the HRDS [V#200], so [PE31](MODBUS_REGISTERS_UNUSED.md#pe31) should have no effect [INFERRED; not tested].
* Slopes [PE24_RampSpeed_RPS](MODBUS_REGISTERS.md#pe24), [PE25_RampSpeedAlarmOFF_RPS](MODBUS_REGISTERS.md#pe25), [PE26_RampSpeedMinStep_RPS](MODBUS_REGISTERS.md#pe26) are switched on by [PE33_EnableRPSControl](MODBUS_REGISTERS.md#pe33) [HB 6.3].

**What the evaporator does**

* **At a start it can fall far below zero for a few minutes:** −3.1 and −9.6 °C seen, back at the
  setpoint after about 6 minutes, without an alarm [[T12], [T18]]. It starts at a fixed speed, before
  the control takes over [HB 6.3; INFERRED as the cause].
* **Commissioning check:** after at least 10 minutes of compressor operation in DEU it should
  settle at 5.0–7.0 °C. Above that, the water flow is too low, the water too warm or the airflow
  too high; remedies are more flow, colder water or less air, for example a lower fan maximum
  ([PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09), [PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10)) [HB 8.2]. Seen: 6.3 to 6.7 °C [T18].
* There is no active defrost, because the control prevents icing. If ice forms anyway, a frost
  thermostat on the low-pressure input stops the compressor (AL11) [HB 6.3].
* Icing sets the minimum airflow, not the condenser, which water cools. It only comes at very
  low airflow, because the compressor can reduce its output far
  ([hejluft.at/dwf-hrds-details](https://www.hejluft.at/dwf-hrds-details); [V#341]).

Status: Disabled, Alarm, Manual, OFF, Wait ON, Wait OFF, ON [HB 6.3]. Read [CmpStatus](MODBUS_REGISTERS.md#reg-1122) and
[outAO_Cmp](MODBUS_REGISTERS.md#reg-641) [MB p.8, p.9]. Measured power draw of an HRDS+ 30: [V#74].

### 6.4 Internal valve

* **Open** (condenser and register): OFF, standby, DEU and INT in winter. **Closed** (condenser
  only): INT in summer with the compressor on [HB 2.7, 6.4].
* **Open conflict: which position is the driven one?** HB 6.4 activates the relay (K4) for
  cooling. The vendor says K4 is normally closed and in the cooling position when it is **not**
  driven [V#202]. The output is set as "water condensation valve NC" ([HD04_DO4_Allocation](MODBUS_REGISTERS.md#hd04) = 13) [HB 5.3; FW].

> [!NOTE]
> **Observed, not yet explained (U1).** [outDO_WaterCond](MODBUS_REGISTERS.md#reg-1124) and [Packed_DO1](MODBUS_REGISTERS.md#reg-384) bits 12–13 read 1
> in standby and while dehumidifying [[T5], [T11]]. The vendor's screenshot of an idle unit shows
> "H2O Cond. Valve ON" too [V#68]. The Modbus manual labels those bits "0 = Integration,
> 1 = Dehumidify" [MB p.8], so 1 should mean open and 0 cooling [INFERRED; the vendor expects it
> too, unchecked, [V#202]]. Not yet read while cooling
> ([#92](https://github.com/mikopp/homeassistant-innova-hrds/issues/92)).

### 6.5 External valve and pump

* V3V + PM open for DEU and INT in summer and for INT in winter [HB 6.4, 4.5; [T10], [T11]], in
  standby only for the anti-stagnation pulses [HB 2.7; [T13]].
* They stay open for [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01) after the request ([§5.2](#52-stop)) and close at once on a blocking alarm
  [HB 6.4].
* Read-back: [outDO_WaterFlow](MODBUS_REGISTERS.md#reg-1126), one value for both. If the output is not set up ([HD05_DO5_Allocation](MODBUS_REGISTERS.md#hd05)), the unit cannot
  drive a pump [MB p.15; INFERRED].

### 6.6 Anti-stagnation and sniffing

* **Anti-stagnation** keeps valve and pump from sticking: while ON without a request, V3V + PM
  open for [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07) (seconds), then stay closed for [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08) (minutes), counted from the closing, and
  so on; also once when the unit is switched on. It cannot be switched off [HB 6.4; [T13]].
* **There are no pulses while OFF** [HB 2.7; [T14], [T37]]; "independent of operation" in HB 4.5 does
  not hold. On brine in winter a pulse can blow cold air, so switch the unit OFF there
  [HB 3.8.7].
* **Sniffing** during AL03 (summer) or AL04 (winter): wait [Pb03_WaitTime_SniffingValve](MODBUS_REGISTERS.md#pb03), open for [Pb02_ActiveTime_SniffingValve](MODBUS_REGISTERS.md#pb02) to measure the
  water, repeat until the alarm clears during an open phase [HB 6.4; [T37]].

> [!NOTE]
> **Observed, not yet explained (U1).** After a dehumidify request the first pulse came after about
> 2 hours instead of 1, then hourly [T20]; after a stop by AL03 it came after about 1 hour
> [T37] ([`plans/todo.md`](../../plans/todo.md)).

### 6.7 Water temperature

![Water temperature scale with the frost limit, the lowest temperature for the compressor and for heating, the highest for summer, and the specified water ranges](../images/unit/water-temperature.svg)

*Water temperature limits with the handbook's defaults. Sources: HB 5.3, 6.3, 7.4, 10.*

In the picture: [PA43_Setpoint_AntiFreezeAlarm](MODBUS_REGISTERS.md#pa43), [PA42_Delay_AntifreezeAlarm](MODBUS_REGISTERS.md#pa42),
[PA44_Diff_AntifFreeze](MODBUS_REGISTERS.md#pa44) (frost limit, its delay and its margin); [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08)
(lowest temperature for the compressor); [PU09_EnableCmpSecondStep](MODBUS_REGISTERS.md#pu09), [PU10_DehumOutBandTime](MODBUS_REGISTERS.md#pu10)
(whether the compressor joins with colder water, and after which time);
[PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) (highest temperature for summer); [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03)
(whether DEU stays allowed during AL03); [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) (lowest temperature for
heating); [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16), [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) (delay and margin of AL03
and AL04).

| Threshold | Season | Effect | Source |
|-----------|--------|--------|--------|
| Below [PA43_Setpoint_AntiFreezeAlarm](MODBUS_REGISTERS.md#pa43) for [PA42_Delay_AntifreezeAlarm](MODBUS_REGISTERS.md#pa42), until above [PA43](MODBUS_REGISTERS.md#pa43) + [PA44_Diff_AntifFreeze](MODBUS_REGISTERS.md#pa44) | any | AL16: fan off | [HB 7.4] |
| Below [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) | summer | No compressor, the cold water dries the air ([§3.5](#35-summer-with-cold-water-no-compressor)) | [HB 6.3] |
| Below [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) for [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16), until above [PC08](MODBUS_REGISTERS.md#pc08) + [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) | winter | AL04: heating blocked | [HB 7.4] |
| Above [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) for [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16), until below [PC07](MODBUS_REGISTERS.md#pc07) − [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) | summer | AL03: INT blocked, and DEU unless [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03) = 1 | [HB 7.4]; the compressor stops above [PC07](MODBUS_REGISTERS.md#pc07) and restarts 2 K below [MB p.7] |

* Specified water: 10–25 °C for cooling, 25–35 °C for heating [HB 10]. The vendor once named 7–25 °C [V#126]; the
  handbook's range applies, as the safer one.
* **The probe reads the water at the unit, before the condenser.** While V3V + PM are closed
  that is standing water at about the temperature of its surroundings; it reaches the circuit's
  temperature within about two minutes of flow [[T17], [T18]]. So the unit cannot know the brine's
  temperature before a request starts. Whether it decides on that first, standing value is
  open ([`plans/todo.md`](../../plans/todo.md)).
* **If the flow fails while the compressor runs, the probe does show it:** the water went from
  17 to 46 °C within 3 minutes, AL12 came up, and AL03 ended the request [T38]. This happened when
  the heat pump's stronger pump took the flow from the unit's branch on brine ([§2.3](#23-hydraulic-connections)).
* A heating-only circuit is too warm to take the heat in summer: AL03 [INFERRED from HB 7.4].
* **Brine near 0 °C can freeze the condensate on the register** [INFERRED from HB 3.8.7]. The
  protections react only afterwards: AL16 stops the fan, and AL04 and [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08) do not cover
  dehumidifying in winter [INFERRED].

> [!NOTE]
> **Observed, not yet explained (U1).** AL03 cleared within 29 s of the request ending, with the
> water at 34.3 °C, above the [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) − [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) it should need [T38].

---

## 7. Protections and alarms

A **blocking** alarm stops the compressor and closes the damper and the external valve at once
[HB 6.4, 6.5]. Codes, bits and reset registers:
[`MODBUS_REGISTERS.md` §5.6](MODBUS_REGISTERS.md#56-alarms).

| Alarm | Trigger | Effect on the flow | Reset |
|-------|---------|--------------------|-------|
| AL02 | Room RH > [PA19_Setpoint_HighHumWarning](MODBUS_REGISTERS.md#pa19), or `DEU` input longer than [PA58_MaxTime_DehumByDI](MODBUS_REGISTERS.md#pa58) (0 = not monitored), for longer than [PA21_OutbandTime_HighHumAlarm](MODBUS_REGISTERS.md#pa21) | [PA57_Type_HighHumidityAlarm](MODBUS_REGISTERS.md#pa57) = 0: display only. [PA57](MODBUS_REGISTERS.md#pa57) = 1: unit stops | Power cycle; display-only also when the DEU demand is satisfied; blocking after [PA60_AutoReset_Delay_HighHumidity](MODBUS_REGISTERS.md#pa60) |
| AL03 | Summer, valve active with a request, water > [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07) for [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16) | INT blocked, DEU blocked unless [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03) = 1, sniffing | Water < [PC07](MODBUS_REGISTERS.md#pc07) − [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) |
| AL04 | Winter INT, valve active, water < [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08) for [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16) | Heating blocked, sniffing | Water > [PC08](MODBUS_REGISTERS.md#pc08) + [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17) |
| AL11 | Low-pressure switch or frost thermostat for [PA31_Delay_LowPressureAlarm](MODBUS_REGISTERS.md#pa31) (bypassed [PA30_BypassTime_LowPressure](MODBUS_REGISTERS.md#pa30) after a start); also if active when a start is requested | Compressor stops / does not start | Auto; manual after [PA32_NumberEvents_LPalarm](MODBUS_REGISTERS.md#pa32) events per hour |
| AL12 | High-pressure switch | Compressor stops at once | Auto; manual after [PA35_NumberEvents_HPalarm](MODBUS_REGISTERS.md#pa35) per hour |
| AL16 | Water < [PA43_Setpoint_AntiFreezeAlarm](MODBUS_REGISTERS.md#pa43) for [PA42_Delay_AntifreezeAlarm](MODBUS_REGISTERS.md#pa42) | Fan stops | Water > [PA43](MODBUS_REGISTERS.md#pa43) + [PA44_Diff_AntifFreeze](MODBUS_REGISTERS.md#pa44) |
| AL18 | Generic alarm | Everything off | Manual |
| AL19 | Generic warning | Display only | Auto |
| AL22 | Fan hours reach the limit | Display only | Manual (alarm menu, or fan hours to 0) |
| AL25 | I/O configuration error (e.g. [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) not 3/4) | Everything off | Auto [MB p.6] |
| AL26 | Clock lost (long power cut) | Time programs disabled | Auto |
| AL28 / AL29 / AL30 / AL34 / AL36 / AL39 | Room T / outdoor / water / room RH / fan potentiometer / evaporator probe fault | "Disables the controls that depend on it" | Auto |

Source: [HB 7.3, 7.4].

A normal dehumidify run raises none of them, also not during the cold start of the evaporator
[[T12], [T15], [T18]].

---

## 8. Limitations and quirks

**What it cannot do**

| Limitation | More |
|------------|------|
| Heat by itself: it needs warm water from the building | [§3.6](#36-heat-in-winter-int) |
| Cool without dehumidifying, while the compressor runs | [§3.4](#34-cool-in-summer-int) |
| Only ventilate or only recirculate | [§6.1](#61-fan) |
| Run without recirculation on an `R` unit | [§6.2](#62-recirculation) |
| Dehumidify while the heat pump on the same circuit heats or makes hot water | [§2.3](#23-hydraulic-connections) |
| Heat, or dehumidify in winter, on brine | [§2.3](#23-hydraulic-connections), [§3.7](#37-dehumidify-in-winter) |
| Take a fan speed over Modbus | [§6.1](#61-fan) |
| Drive a 0–10 V device of your own from AO2 or AO3 | [§2.4](#24-terminals) |
| Detect its own size, or report its supply air temperature, its inverter temperature or the effective INT request | [§1.2](#12-variants), [§4.3](#43-requests-deu-and-int), [§4.4](#44-room-sensors-and-setpoints), [§6.2](#62-recirculation) |
| Have its Modbus request override an automatic one of the display | [§4.3](#43-requests-deu-and-int) |

**What may surprise you**

| Quirk | Applies to | More |
|-------|------------|------|
| The compressor comes 7 minutes or more after the request | all | [§5.1](#51-start) |
| It stops by itself during a long run and restarts after some minutes | all | [§6.3](#63-compressor) |
| The evaporator falls far below 0 °C at a start | seen on an HRDS+ 30 | [§6.3](#63-compressor) |
| The damper closes early and the fan hisses against it | firmware 9.2 and lower | [§5.2](#52-stop) |
| The `VMC` contact stays closed up to about 4 minutes longer | firmware 9.3 and newer | [§2.4](#24-terminals) |
| The unit stays OFF until the first Modbus ON | without a display | [§4.1](#41-on--off) |
| The water temperature shows standing water until the pump has run | all | [§6.7](#67-water-temperature) |
| Valve and pump switch on at intervals without a request | all, while ON | [§6.6](#66-anti-stagnation-and-sniffing) |
| Commands read back up to about 30 s late | seen on firmware 9.2 | [§4.3](#43-requests-deu-and-int) |
| A parameter write above the maximum is refused, yet the unit stores the maximum | seen once, on [PM88_Calibration_RemoteFansProbe](MODBUS_REGISTERS.md#pm88) with firmware 9.2 [T46] | [§4.6](#46-how-to-do-it-display-terminals-modbus) |
| Writes to [PM20_SupplyFan_Manual](MODBUS_REGISTERS.md#pm20) are accepted but have no effect | all | [§6.1](#61-fan) |
| A unit can carry other values than the handbook's | all | [§9.1](#91-settings-that-decide-the-behaviour) |

---

## 9. Lookup

### 9.1 Settings that decide the behaviour

A unit can come with values that differ from the handbook and from those hej.luft intends
[FW, VC], so read them. Intended values per firmware and size:
[`VENDOR_PARAMETERS.md`](VENDOR_PARAMETERS.md); what the tested unit was delivered with:
[`UNIT_EVIDENCE.md` §6](UNIT_EVIDENCE.md#6-factory-values-of-unit-u1).

| Setting | Decides | Section |
|---------|---------|---------|
| [PH01_Enable_OnOffByKey](MODBUS_REGISTERS.md#ph01), [PH02_Enable_OnOffByBMS](MODBUS_REGISTERS.md#ph02), [PH27_Enable_IntegByBMS](MODBUS_REGISTERS.md#ph27), [PH28_Enable_DehumByBMS](MODBUS_REGISTERS.md#ph28), [PC12_Enable_OnOFF_by_INT_DEU](MODBUS_REGISTERS.md#pc12), [HB03_DI3_Configuration](MODBUS_REGISTERS.md#hb03), [PH03_Enable_Scheduler](MODBUS_REGISTERS.md#ph03) | Who may switch on/off and raise requests | [§4.1](#41-on--off), [§4.3](#43-requests-deu-and-int) |
| [HA00_TH_Probe_Source](MODBUS_REGISTERS.md#ha00), [HA02_AI2_Allocation](MODBUS_REGISTERS.md#ha02), [HA03_AI3_Allocation](MODBUS_REGISTERS.md#ha03) | Source of the room values, so automatic requests | [§4.4](#44-room-sensors-and-setpoints) |
| [PC05_ChangeMode_Type](MODBUS_REGISTERS.md#pc05), [PC06_ChangeoverProbe](MODBUS_REGISTERS.md#pc06), [PC09_SummerCommutationAir](MODBUS_REGISTERS.md#pc09), [PC10_WinterCommutationAir](MODBUS_REGISTERS.md#pc10), [PC11_PriorityChangeMode_Display](MODBUS_REGISTERS.md#pc11), [HB04_DI4_Configuration](MODBUS_REGISTERS.md#hb04) | Season | [§4.2](#42-season) |
| [PG02_EnableIntegration](MODBUS_REGISTERS.md#pg02) | INT (cooling and heating) at all | [§1.2](#12-variants), [§3.4](#34-cool-in-summer-int) |
| [PU01_Humidity_Setpoint](MODBUS_REGISTERS.md#pu01), [PU07_Dehumidity_Diff](MODBUS_REGISTERS.md#pu07), [PU13_MinTRoom_disableDEU](MODBUS_REGISTERS.md#pu13), [PU14_TRoomDIFF_enableDEU](MODBUS_REGISTERS.md#pu14), [SEtC_SummerSetpoint](MODBUS_REGISTERS.md#setc), [SEtH_WinterSetpoint](MODBUS_REGISTERS.md#seth), [PF12_DeadZone_Integration](MODBUS_REGISTERS.md#pf12) | When automatic requests start and stop | [§4.3](#43-requests-deu-and-int) |
| [PH07_MinValue_SetpointCold](MODBUS_REGISTERS.md#ph07)–[PH10_MaxValue_SetpointHot](MODBUS_REGISTERS.md#ph10), [PH29_Min_Humidity_Setpoint](MODBUS_REGISTERS.md#ph29), [PH30_Max_Humidity_Setpoint](MODBUS_REGISTERS.md#ph30) | Limits of the setpoints | [§4.4](#44-room-sensors-and-setpoints) |
| [PU02_EnableWinterDehum](MODBUS_REGISTERS.md#pu02), [PU03_EnableDehumHighTemp](MODBUS_REGISTERS.md#pu03), [PU05_ForceDehumInCooling](MODBUS_REGISTERS.md#pu05) | DEU in winter, DEU during AL03, INT raises DEU | [§3.7](#37-dehumidify-in-winter), [§6.7](#67-water-temperature), [§3.4](#34-cool-in-summer-int) |
| [PU08_SetpointOnlyWaterDehum](MODBUS_REGISTERS.md#pu08), [PU09_EnableCmpSecondStep](MODBUS_REGISTERS.md#pu09), [PU10_DehumOutBandTime](MODBUS_REGISTERS.md#pu10) | Cold water without compressor | [§3.5](#35-summer-with-cold-water-no-compressor) |
| [PC07_SummerCommutationWater](MODBUS_REGISTERS.md#pc07), [PC08_WinterCommutationWater](MODBUS_REGISTERS.md#pc08), [PA16_Delay_TemperatureAlarm](MODBUS_REGISTERS.md#pa16), [PA17_Diff_TemperatureAlarm](MODBUS_REGISTERS.md#pa17), [PA42_Delay_AntifreezeAlarm](MODBUS_REGISTERS.md#pa42)–[PA44_Diff_AntifFreeze](MODBUS_REGISTERS.md#pa44) | Water temperature limits | [§6.7](#67-water-temperature) |
| [PF27_MinSpeedFan_Integ](MODBUS_REGISTERS.md#pf27), [PF28_MinSpeedFan_Dehum](MODBUS_REGISTERS.md#pf28), [PF09_MaxSpeedFan_Integ](MODBUS_REGISTERS.md#pf09), [PF10_MaxSpeedFan_Dehum](MODBUS_REGISTERS.md#pf10), [PF31_IntegrationType](MODBUS_REGISTERS.md#pf31), [PF01_MinTimeOnFan](MODBUS_REGISTERS.md#pf01), [PF03_MinTimePostFan](MODBUS_REGISTERS.md#pf03), [PF26_SupplyFan_PostSpeed](MODBUS_REGISTERS.md#pf26), [PS01_PreStartTime_RecircDamper](MODBUS_REGISTERS.md#ps01) | Fan speed and timing | [§6.1](#61-fan), [§5](#5-start-and-stop) |
| [PU11_Evaporation_Setpoint](MODBUS_REGISTERS.md#pu11), [PU12_Evaporation_DeadZone](MODBUS_REGISTERS.md#pu12), [PE01_TminOffCmp](MODBUS_REGISTERS.md#pe01)–[PE33_EnableRPSControl](MODBUS_REGISTERS.md#pe33) | Compressor | [§6.3](#63-compressor) |
| [Pb01_DelayOff_WaterValve](MODBUS_REGISTERS.md#pb01), [Pb02_ActiveTime_SniffingValve](MODBUS_REGISTERS.md#pb02), [Pb03_WaitTime_SniffingValve](MODBUS_REGISTERS.md#pb03), [Pb07_ActiveTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb07), [Pb08_WaitTime_SniffingWaterValve](MODBUS_REGISTERS.md#pb08) | Valve run-on, sniffing, anti-stagnation | [§5.2](#52-stop), [§6.6](#66-anti-stagnation-and-sniffing) |
| [HC03_AO3_Allocation](MODBUS_REGISTERS.md#hc03), [HC04_AO4_Allocation](MODBUS_REGISTERS.md#hc04), [HD01_DO1_Allocation](MODBUS_REGISTERS.md#hd01), [HD05_DO5_Allocation](MODBUS_REGISTERS.md#hd05) | Which output drives fan, damper, water valve | [§6.2](#62-recirculation), [§6.5](#65-external-valve-and-pump) |

### 9.2 Decision procedure

What the controller evaluates, as pseudo-code for programs and agents. Names are parameter
codes or register names from [`MODBUS_REGISTERS.md`](MODBUS_REGISTERS.md).

```text
# ---------- on / off ----------
held_off_by =
    display    if PH01 == 1 and (display says OFF or no display present)   # HB 5.1, MB p.5; T2
    DI         if OFF/OFF contact open (per HB03) and not (PC12 == 1 and DEU/INT DI active)  # HB 4.5
    BMS        if PH02 == 1 and Status_OnOff_byBMS == 0                    # MB p.5; T48
    scheduler  if PH03 == 1 and a time program says OFF                    # MB p.9; HB 5.2.4: off on the HRDS+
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
damper = open (R only); at the end: 9.2 closes with the request, 9.3+ once compressor and V3V are off  # HB 6.5, FW, VC
fan = on after PS01, band PF28..PF10 (DEU) or PF27..PF09 (INT)             # HB 6.2

compressor_wanted = (summer and INT and PU05 == 1) or DEU_DI or deu_auto
                    or (PH28 == 1 and Status_Dehum_byBMS)                  # HB 6.3
compressor_blocked = blocking alarm or time program or room_T < PU13       # HB 6.3 (no room_T: not vetoed at the shipped PU13, T15)
                     or (summer and water_T < PU08 and not PU09_step_due)  # HB 6.3
                     or (summer and AL03 and not (DEU only and PU03 == 1)) # HB 7.4
                     or safety times PE01/PE03 or fan not yet on for PE04  # HB 6.3
compressor = compressor_wanted and not compressor_blocked
# on for > PE32 below PE28 -> off for its safety times, then on again (oil return)  # HB 6.3, T34
# winter: HB 6.3 lists no winter case; compressor in winter only for DEU with PU02 != 0 (INFERRED)

internal_valve = closed if compressor and INT and season == summer else open   # HB 6.4
# K4 read 1 in standby on U1; MB labels K4 1 = "Dehumidify" (open)  # T5 (standby), T11 (DEU), MB p.8

# ---------- protections, any time ----------
water_T < PA43 for PA42           -> AL16: fan off; clears > PA43 + PA44   # HB 7.4
summer, valve on, water_T > PC07 for PA16 -> AL03                          # HB 7.4
winter INT, valve on, water_T < PC08 for PA16 -> AL04                      # HB 7.4
```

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
[T1]: UNIT_EVIDENCE.md#t1
[T2]: UNIT_EVIDENCE.md#t2
[T3]: UNIT_EVIDENCE.md#t3
[T5]: UNIT_EVIDENCE.md#t5
[T7]: UNIT_EVIDENCE.md#t7
[T8]: UNIT_EVIDENCE.md#t8
[T10]: UNIT_EVIDENCE.md#t10
[T11]: UNIT_EVIDENCE.md#t11
[T12]: UNIT_EVIDENCE.md#t12
[T13]: UNIT_EVIDENCE.md#t13
[T14]: UNIT_EVIDENCE.md#t14
[T15]: UNIT_EVIDENCE.md#t15
[T16]: UNIT_EVIDENCE.md#t16
[T17]: UNIT_EVIDENCE.md#t17
[T18]: UNIT_EVIDENCE.md#t18
[T20]: UNIT_EVIDENCE.md#t20
[T21]: UNIT_EVIDENCE.md#t21
[T23]: UNIT_EVIDENCE.md#t23
[T24]: UNIT_EVIDENCE.md#t24
[T25]: UNIT_EVIDENCE.md#t25
[T26]: UNIT_EVIDENCE.md#t26
[T27]: UNIT_EVIDENCE.md#t27
[T28]: UNIT_EVIDENCE.md#t28
[T29]: UNIT_EVIDENCE.md#t29
[T30]: UNIT_EVIDENCE.md#t30
[T31]: UNIT_EVIDENCE.md#t31
[T32]: UNIT_EVIDENCE.md#t32
[T33]: UNIT_EVIDENCE.md#t33
[T34]: UNIT_EVIDENCE.md#t34
[T35]: UNIT_EVIDENCE.md#t35
[T37]: UNIT_EVIDENCE.md#t37
[T38]: UNIT_EVIDENCE.md#t38
[T39]: UNIT_EVIDENCE.md#t39
[T40]: UNIT_EVIDENCE.md#t40
[T45]: UNIT_EVIDENCE.md#t45
[T46]: UNIT_EVIDENCE.md#t46
[T48]: UNIT_EVIDENCE.md#t48
