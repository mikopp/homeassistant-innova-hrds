# Using the integration

How the unit works, what each mode does, and how to run it from Home Assistant.
Back to the [README](../README.md). Every entity: [entity reference](entity-reference.md).

- [How to use it](#how-to-use-it)
- [How the unit works](#how-the-unit-works)
- [Season and winter heating](#season-and-winter-heating)
- [The unit heats on its own](#the-unit-heats-on-its-own)
- [Setting target humidity and target temperature](#setting-target-humidity-and-target-temperature)
- [Evaporator temperature per request](#evaporator-temperature-per-request)
- [In automations](#in-automations)
- [What the device page shows](#what-the-device-page-shows)

## How to use it

1. **Set the season** with [*Season*](entity-reference.md#season) (without a display; see
   [Season and winter heating](#season-and-winter-heating)).
2. **Pick the mode on the climate entity:** **Dry** to dry the air without
   actively cooling it, **Cool** to dry and cool (summer), **Auto** to let the unit
   decide from its own room sensors (only with a display or room probe),
   **Standby** to have it on and waiting (without a display or room probe),
   **Off** to stop: it clears both requests and turns the unit off. *Turn on*
   goes to Standby (Auto where the unit regulates by itself), *turn off* to
   Off. The switches [*Dehumidify request*](entity-reference.md#dehumidify-request) and [*Integration request (cool in summer, heat in winter)*](entity-reference.md#integration-request-cool-in-summer-heat-in-winter) do the same per request. Every start needs the
   matching Modbus enable and [Allow operational requests](setup.md#what-home-assistant-may-control).
3. **Decide who regulates.** Without a display or room probe the unit runs
   while a request is on and ignores its setpoints, so let Home Assistant
   switch **Dry** / **Cool** on and off (for example a generic hygrostat or
   thermostat on your own sensors). With a display or probe the unit regulates
   to its own targets ([Setting target humidity and target temperature](#setting-target-humidity-and-target-temperature)).
4. **Leave the passive path to the unit.** You can see it run: the request is
   on, [*Water valve / pump output*](entity-reference.md#water-valve-pump-output) is *On*, [*Water temperature*](entity-reference.md#water-temperature) is below
   [PU08_SetpointOnlyWaterDehum](references/MODBUS_REGISTERS.md#pu08) and [*Compressor status*](entity-reference.md#compressor-status) is not *On*. The water check then lists
   `water_below_compressor_limit`, which here is information, not a fault.
5. **The fan** starts at the active mode's minimum speed; raise the minimum
   to run it faster ([Fan speed](fan-and-airflow.md#fan-speed)).

## How the unit works

A short summary for using the integration. The full description, with handbook
references and what was seen on real hardware, is
[`references/UNIT_BEHAVIOUR.md`](references/UNIT_BEHAVIOUR.md).

### What is inside

The unit sits in the supply duct of the central ventilation (MVHR). The air
passes an **evaporator** (cold, so moisture condenses) and then a **water
register**. The compressor's heat goes into the building's water circuit; an
internal valve decides whether that warm water also reheats the dried air. An
external valve and pump connect the unit to your water circuit: the heating and
cooling circuit of a heat pump, the brine of a ground-source heat pump, or a
separate ground loop. `R` units add a recirculation fan and damper that run with
**every** request ([Fan and recirculation](fan-and-airflow.md#fan-and-recirculation)). Details:
[UNIT_BEHAVIOUR §2](references/UNIT_BEHAVIOUR.md#2-how-it-works).

### Two requests

The unit knows exactly two requests, and the integration's switches and climate
modes map onto them:

* **DEU**, dehumidify: [*Dehumidify request*](entity-reference.md#dehumidify-request), climate **Dry**.
* **INT**, integration: [*Integration request (cool in summer, heat in winter)*](entity-reference.md#integration-request-cool-in-summer-heat-in-winter),
  climate **Cool** in summer and **Heat** in winter.

What they do depends on the season and on how cold the water is.

### Operating modes in summer

| Mode | Requested by | What the unit does | Air leaves |
|------|--------------|--------------------|-----------|
| **Dehumidify** | DEU (**Dry**) | The compressor runs; its heat reheats the air | Dried, slightly below room temperature; [clearly colder](water-and-brine.md#supply-air-too-cold-while-dehumidifying) with cold brine or a high water flow |
| **Cool and dehumidify** | INT (**Cool**) | The compressor runs; all its heat goes into the water | Dried and cold |
| **Passive (cold water)** | Any request while the water is below [PU08_SetpointOnlyWaterDehum](references/MODBUS_REGISTERS.md#pu08) (factory 10 °C) | The compressor stays off; the cold water cools and dries the air | Dried and cooled, without compressor |

The unit picks the path from the water temperature; nothing has to be set.
Cold brine early in summer runs the passive path, a heat pump in cooling mode
delivers water warm enough for the compressor, and water that is too warm
blocks the request (alarm AL03). [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling)
(factory on) is what makes an INT request start the compressor; with it off the
unit presumably cools with the water only, which is not tested on a real unit.
**Cool** also sends DEU, so it starts the compressor either way. If Home
Assistant may not send DEU ([*Enable dehumidify (DEU) via Modbus (PH28)*](entity-reference.md#enable-dehumidify-deu-via-modbus-ph28) off)
and [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling) is off too, **Cool** is refused.
To cool with the water only, turn on the integration request switch instead.
The rest, with sources:
[UNIT_BEHAVIOUR §3](references/UNIT_BEHAVIOUR.md#3-operating-modes).

### Operating modes in winter

| Request | What the unit does |
|---------|--------------------|
| INT (**Heat**) | **Heating support**: compressor off, warm water from the heating circuit through the water register. Home Assistant requests it only with the option *Allow winter heating*, never on brine; the unit also raises it by itself ([The unit heats on its own](#the-unit-heats-on-its-own)) |
| DEU (**Dry**) | Only if [*Winter dehumidification*](entity-reference.md#winter-dehumidification) allows it; factory: disabled. On brine only with a passing [brine temperature guard](water-and-brine.md#brine-temperature-guard) |

The unit has **no heat source of its own**: the air only gets warmer if the
building's heating circuit delivers warm water. The climate shows *Heating*
only when the unit can be doing it
([Climate](entity-reference.md#climate)); otherwise *Idle*, or *Drying*
while the unit dehumidifies. Heating is not tested on a real unit. On a brine
circuit the handbook forbids heating and active winter dehumidifying (the
register can freeze) and recommends switching the unit off in winter, see
[Water circuit and brine](water-and-brine.md#water-circuit-and-brine). The rest:
[UNIT_BEHAVIOUR §3.6](references/UNIT_BEHAVIOUR.md#36-heat-in-winter-int).

## Where a dehumidify request comes from

The unit dehumidifies on a request from any of its sources. The attribute
`sources` of [*Dehumidify request active*](entity-reference.md#dehumidify-request-active) lists them:

| Value | Meaning |
|---|---|
| `modbus` | A request over Modbus: from Home Assistant or another client. |
| `digital_input` | The `DEU` contact is closed. |
| `integration_request` | In summer, with [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling) on: an integration request over Modbus or from the `INT` contact. |
| `automatic` | None of the above, so the unit raised it from its own room reading: a CNU2 display or a room probe. This is a conclusion, not a reading. |

It is empty while there is no request, and unknown while it cannot be told: an
input was not read, a Modbus write is not confirmed yet, or nothing explains the
request. The unit takes up to about 30 s to end a request, so just after one is
switched off the attribute can read `automatic` or unknown for a moment.

`automatic` can be present without being listed: next to another source the
unit does not tell whether its own room logic asks too.

## Season and winter heating

Without a display the season is set with [*Season*](entity-reference.md#season) ([HB04_DI4_Configuration](references/MODBUS_REGISTERS.md#hb04): 4 summer, 3 winter).
Because winter turns the integration request from cooling into heating, the
integration guards it:

* An integration request (switch, or climate Cool/Heat) is **refused unless the
  unit reports summer**, unless you enabled **Allow winter heating**. With the
  season on *auto* ([*Operating mode (season)*](entity-reference.md#operating-mode-season)), [*Mode status*](entity-reference.md#mode-status) decides which
  season is in force; an unknown season counts as not summer.
* Switching the season to winter is refused while an integration request is on,
  and on brine without a passing brine guard while the unit is on and could
  dehumidify in winter by itself ([*Winter dehumidification*](entity-reference.md#winter-dehumidification) not *Disabled*).
* *Allow winter heating* governs only what Home Assistant requests. The unit
  can still heat by itself, see below.

## The unit heats on its own

With a room temperature source (a display, or a probe on AI2) and the
integration function ([*Unit has integration function (PG02)*](entity-reference.md#unit-has-integration-function-pg02)), the
unit raises its own winter integration request when the room falls below
[*Winter setpoint*](entity-reference.md#winter-setpoint) − [PF12_DeadZone_Integration](references/MODBUS_REGISTERS.md#pf12)
and drops it above the setpoint + [PF12](references/MODBUS_REGISTERS.md#pf12). It does not ask Home Assistant, and *Allow winter heating*
cannot stop it: the unit knows nothing of that option. The factory cap on the
setpoint ([*Winter setpoint maximum*](entity-reference.md#winter-setpoint-maximum), 14 °C) leaves the unit heating whenever the room is below
13.5 °C ([UNIT_BEHAVIOUR §4.3](references/UNIT_BEHAVIOUR.md#43-requests-deu-and-int)).
Headless without a probe it never heats by itself.

The integration tells you instead of pretending otherwise:

* [*Unit heats on its own*](entity-reference.md#unit-heats-on-its-own) is **on** while the unit, switched on in winter, can
  heat by itself. Its attributes give the thresholds, the room temperature and
  whether it heats right now. It is not created without a room temperature
  source or the integration function.
* The climate entity shows **Auto** with the action **Heating** while it does,
  and **Off** switches the unit off, since only that stops its own logic.
* The setup check lists `unit_heats_on_its_own` while *Allow winter heating* is
  off, and `unit_heats_on_its_own_on_brine` on a brine circuit.

To react, either accept it (turn *Allow winter heating* on) or stop it:

* **Lower the threshold**: set [*Winter setpoint minimum*](entity-reference.md#winter-setpoint-minimum) to 5 °C,
  then the winter setpoint to 5 °C.
  The unit then only heats below 4.5 °C.
* **Switch the unit off in winter** (what the handbook recommends on brine).
* Setting [PG02_EnableIntegration](references/MODBUS_REGISTERS.md#pg02) = 0 on the
  unit, or unallocating the room probe, also stops it, but takes summer cooling or the unit's own humidity control with it.

## Setting target humidity and target temperature

Without a display or a configured room probe the unit **ignores** its setpoints
([UNIT_BEHAVIOUR §4.4](references/UNIT_BEHAVIOUR.md#44-room-sensors-and-setpoints)). The
integration then does not create them and the climate entity offers no targets:
use Home Assistant (a generic hygrostat or thermostat on your own sensors) to
switch **Dry** / **Cool** on and off. The decision is made at start-up from
[*T/H probe temperature input (AI2, HA02)*](entity-reference.md#t-h-probe-temperature-input-ai2-ha02) and
[*T/H probe humidity input (AI3, HA03)*](entity-reference.md#t-h-probe-humidity-input-ai3-ha03); reload the integration after wiring a probe.

With a display or probe, both targets are on the **climate entity** (and as
numbers: [*Humidity setpoint*](entity-reference.md#humidity-setpoint), [*Summer setpoint*](entity-reference.md#summer-setpoint), [*Winter setpoint*](entity-reference.md#winter-setpoint)):

* **Target humidity** (%RH) is the level the unit dehumidifies towards.
  It acts only while the unit is on and dehumidifying, that is in **Dry** or
  **Cool**; in **Off** it is stored and does nothing. The unit limits it to
  [*Humidity setpoint minimum*](entity-reference.md#humidity-setpoint-minimum) to
  [*Humidity setpoint maximum*](entity-reference.md#humidity-setpoint-maximum).
* **Target temperature** is the summer setpoint, the room temperature the unit
  aims for in **Cool**. The winter setpoint is its own number, for the heating
  season.

The card offers only temperatures within the unit's own limits. If the range is too
narrow, or a single value, change the limits in the *Configuration* section of the
HRDS+ device: [*Summer setpoint minimum*](entity-reference.md#summer-setpoint-minimum) and
[*Summer setpoint maximum*](entity-reference.md#summer-setpoint-maximum), and
[*Winter setpoint minimum*](entity-reference.md#winter-setpoint-minimum) and
[*Winter setpoint maximum*](entity-reference.md#winter-setpoint-maximum).

## Evaporator temperature per request

The **evaporator** is the cold coil that dries the air. The unit holds it at one
setpoint, [PU11_Evaporation_Setpoint](references/MODBUS_REGISTERS.md#pu11), for dehumidifying and
cooling alike. A low value dries most. For cooling a higher value is better: the
air from the unit is less cold
([UNIT_BEHAVIOUR §2.1](references/UNIT_BEHAVIOUR.md#21-air-path)). Home
Assistant can set it to suit each request.

To turn it on, open the **HRDS+ setup** device:

1. Check [*Evaporator temperature for dehumidifying*](entity-reference.md#evaporator-temperature-for-dehumidifying)
   (default 6 °C) and [*Evaporator temperature for cooling*](entity-reference.md#evaporator-temperature-for-cooling)
   (default 11 °C).
2. Turn on [*Set evaporator temperature with requests (PU11)*](entity-reference.md#set-evaporator-temperature-with-requests-pu11).
   It is off after installing.

When Home Assistant then switches on a dehumidify or integration request, it
first reads this setpoint and writes it only if it needs another value:

| What you request | The evaporator setpoint gets |
|---|---|
| **Dry** (dehumidify), also in winter, also beside **Heat** | the dehumidifying value |
| **Cool** (integration request in summer), with or without dehumidify | the cooling value |
| **Heat** (integration request in winter, no dehumidify) | not changed: heating never changes it, the compressor is off |
| Integration request in summer, no dehumidify, with [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling) off | not changed |

A request is never refused because of the evaporator setpoint. If it cannot be read or written,
the request still goes out and a warning is logged.

### What you have to know

* **The setpoint is not set back when a request ends.** After cooling it stays at the
  cooling value until Home Assistant next raises a dehumidify request. A
  dehumidify request from the display, a contact or the unit's own room probe
  then runs at that value and dries little. So the switch suits units whose
  requests come from Home Assistant.
* **To go from cooling back to drying, choose *Dry*.** Only switching the
  integration request off, with dehumidify still on, leaves the cooling value.
* Only a new request from Home Assistant sets the evaporator setpoint. A change of season or of
  [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling)
  during a request does not, nor does turning on a Modbus enable.
* After you turn the switch off, the setpoint keeps its last value. To set it back, use
  the number *PU11 Evaporator temperature setpoint* on the
  [installer device](entity-reference.md#hrds-installer).
* With the switch on, the next request overwrites a setpoint you set by hand.
* Each change is one write to the unit's EEPROM (its parameter memory, which
  wears with writes). An automation that alternates **Dry** and **Cool** every
  day causes two writes a day. Repeating the same kind of request writes nothing.

### Cooling and the supply ducts

An uninsulated duct sweats on its **outside** when its surface is colder than
the **dew point** (the temperature at which water condenses) of the air around
it. So the room air around the duct decides. That the supply air itself is dry
does not prevent this.

**This table is an estimate, not a measurement on your unit.** It is scaled from
a single measurement by the vendor, with the fan at 70 %
([UNIT_BEHAVIOUR §3.3](references/UNIT_BEHAVIOUR.md#33-dehumidify-deu)), to air
entering the unit at 24 °C:

| Cooling value | Supply air about | Enough for a room at 24 °C up to about |
|---|---|---|
| 6 °C | 11 °C | 44 % humidity |
| 8 °C | 12.5 °C | 49 % humidity |
| 10 °C | 14 °C | 53 % humidity |
| 11 °C | 14.5 °C | 56 % humidity |
| 12 °C | 15.5 °C | 59 % humidity |

* The humidity column takes the duct surface to be as cold as the air inside. A
  real duct is somewhat warmer, which gives a margin. Less airflow makes the air
  colder.
* The default is 11 and not 12 °C because the unit holds the evaporator setpoint only within
  [PU12_Evaporation_DeadZone](references/MODBUS_REGISTERS.md#pu12) (1 °C): at 11 °C the evaporator stays within the vendor's
  limit of 12 °C.
* The cooling number offers 8 to 12 °C. The 6 °C row shows what happens if the setpoint
  stays at the dehumidifying value.
* **Uninsulated ducts can still sweat at 12 °C.** At 26 °C and 60 % humidity the
  dew point is 17.6 °C. Such a house needs insulated ducts, or dry the air with
  **Dry** first.
* At each start the evaporator is much colder than its setpoint for some minutes
  ([UNIT_BEHAVIOUR §6.3](references/UNIT_BEHAVIOUR.md#63-compressor)).

## In automations

Entities go **`unavailable`** when a poll fails, rather than continuing to show
the last good reading. If you drive this integration from templates or
automations, gate them on `has_value()`: a dehumidifier that acts on a
three-day-old humidity reading is worse than one that does nothing.

Writes that the unit rejects raise an error. In an automation a failed service
call **aborts the remaining steps**, so if you issue several writes in sequence,
either put the critical one first or mark the rest `continue_on_error: true`.

## What the device page shows

A headless HRDS+ 30 with recirculation, switched off. Readings without a wired
probe are *Unknown*, which is expected.

<details>
<summary>Sensors</summary>

<img src="images/sensors.png" width="400" alt="Sensors section of the HRDS+ device: temperatures, alarms, compressor, fan and damper states">

</details>

<details>
<summary>Configuration</summary>

<img src="images/configuration.png" width="400" alt="Configuration section of the HRDS+ device: fan speed bands, run times, humidity and temperature limits, winter dehumidification">

</details>
