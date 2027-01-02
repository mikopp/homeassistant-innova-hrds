# Entity reference

The entities the integration provides, by device and then by platform, as on
the integration pages of [home-assistant.io](https://www.home-assistant.io/integrations/).
It is in English only. Back to the [README](../README.md).

Entity names start with the name you gave the unit when adding the
integration (*HRDS+* by default), so *Dehumidify request* shows as
*HRDS+ Dehumidify request*. The setup and installer devices add *setup* and
*installer* to that name.

Each entity has a short description, with its Modbus register at the end in
parentheses (see the [register reference](references/MODBUS_REGISTERS.md)), and
the units it is available for if not all. Remarks give what else matters, for
example that it is a *Configuration entity*, which Home Assistant shows in its
own section of the device page, or what must be switched on for it to work.
Read-only values for troubleshooting are listed under *Diagnostic*.

## Devices

A unit shows up as three linked devices. They exist because the entities have
three different audiences and three different risks:

| Device | Holds | Why it is separate | You use it |
|---|---|---|---|
| **HRDS+** | Operating the unit, the tuning that belongs to it, and diagnostics | The page a household looks at. It is for operating and watching the unit; no one-off installation task is on it | Daily; configuration entities occasionally; the *Diagnostic* section when troubleshooting |
| **HRDS+ setup** (linked to HRDS+) | What decides whether the unit can run at all: the setup check, the operation gate, the Modbus enables, probe and wiring facts | A checklist, not a control surface. Keeping it off the main page leaves the operating surface clean, and these are the settings that put a unit into "off by display" when wrong | Once after installing, again when the wiring changes |
| **HRDS+ installer** (linked to HRDS+, **opt-in**) | The installer menu of the handbook (§5.3): about 120 parameters | Rarely needed and partly dangerous (link settings, I/O allocation); reading them all would make the regular poll too heavy | Rarely, by an installer; off by default |

## HRDS+

The operating surface: climate, requests, readings and alarms, plus the
configuration and diagnostic entities that belong to operating the unit.

### Binary sensors

- **Dehumidify request active**: On while the unit has a dehumidify request, from any source ([1121](references/MODBUS_REGISTERS.md#reg-1121)). Its attribute `sources` says where it comes from, see [Where a dehumidify request comes from](using.md#where-a-dehumidify-request-comes-from). <a id="dehumidify-request-active"></a>
- **Recirculation active**: On while the recirculation damper is open **and** the fan status is *On*: room air is drawn across the coil. Off while the fan is still starting or runs on after the damper closed (derived from [1134](references/MODBUS_REGISTERS.md#reg-1134) and [1119](references/MODBUS_REGISTERS.md#reg-1119)). <a id="recirculation-active"></a>
  - **Available for**: `R` units.
- **Supply fan running**: On while the fan turns: *Supply fan status* is *On* or *Stopping* (the run-on at [PF26](references/MODBUS_REGISTERS.md#pf26)). Off while *Starting* (the [PS01](references/MODBUS_REGISTERS.md#ps01) delay before the fan starts), off and in alarm; unknown when the status is unknown. Home Assistant cannot switch the fan (derived from [1119](references/MODBUS_REGISTERS.md#reg-1119)). <a id="supply-fan-running"></a>
  - **Available for**: `R` units.
- **Alarm active**: On while at least one alarm is active ([1103](references/MODBUS_REGISTERS.md#reg-1103)). <a id="alarm-active"></a>
- **Alarm: compressor low-pressure / frost**: AL11, on while the compressor is stopped by the low-pressure switch or the frost thermostat ([768](references/MODBUS_REGISTERS.md#reg-768), bit 10). <a id="alarm-compressor-low-pressure-frost"></a>
- **Alarm: compressor high-pressure**: AL12, on while the compressor is stopped by the high-pressure switch ([768](references/MODBUS_REGISTERS.md#reg-768), bit 11). <a id="alarm-compressor-high-pressure"></a>
- **Alarm: high water temperature (AL03)**: Summer: the water is above [PC07](references/MODBUS_REGISTERS.md#pc07); cooling (and dehumidifying unless [PU03](references/MODBUS_REGISTERS.md#pu03)) is blocked ([768](references/MODBUS_REGISTERS.md#reg-768), bit 2). <a id="alarm-high-water-temperature-al03"></a>
- **Alarm: low water temperature (AL04)**: Winter: the water is below [PC08](references/MODBUS_REGISTERS.md#pc08); heating is blocked ([768](references/MODBUS_REGISTERS.md#reg-768), bit 3). <a id="alarm-low-water-temperature-al04"></a>
- **Alarm: water antifreeze**: AL16, on while the fan is stopped by the antifreeze protection ([768](references/MODBUS_REGISTERS.md#reg-768), bit 15). <a id="alarm-water-antifreeze"></a>
- **Alarm: dirty filter**: AL22, a maintenance reminder; the unit keeps running. Reset at the unit ([769](references/MODBUS_REGISTERS.md#reg-769), bit 5). <a id="alarm-dirty-filter"></a>
- **Unit heats on its own**: On while the unit, switched on in winter, can heat by itself below [SEtH](references/MODBUS_REGISTERS.md#seth) − [PF12](references/MODBUS_REGISTERS.md#pf12). Its attributes give the band and whether it heats now. See [The unit heats on its own](using.md#the-unit-heats-on-its-own). <a id="unit-heats-on-its-own"></a>
  - **Available for**: units with a room temperature source (display or probe) and the integration function.
- **Brine temperature guard**: On while the guard refuses to start requests: the brine is too cold, or the sensor is stale or unavailable. <a id="brine-temperature-guard"></a>
  - **Available for**: installations with a [brine temperature guard](water-and-brine.md#brine-temperature-guard) configured.

### Climate

- **Climate**: Current temperature and humidity, an HVAC mode to pick the operating mode, and the action the unit performs. There is no fan mode: the unit has no register for a fan speed ([fan](references/UNIT_BEHAVIOUR.md#61-fan)). <a id="climate"></a>
  - **Off** switches the unit off and clears the dehumidify and integration requests.
  - **Standby** (Home Assistant's *fan only*): the unit is on with nothing requested, and nothing on the unit can start a request by itself. The action is *Idle*, or *Fan* while the fan runs with nothing requested. Offered without a display or room probe.
  - **Auto**: the unit is on with nothing requested and regulates on its own setpoints. Offered instead of Standby with a display or room probe, while that reading is healthy. Not tested on a real unit.
  - **Dry**, **Cool** (summer), **Heat** (winter, when *Allow winter heating* is on): the dehumidify or the integration request. Cool and Heat are offered only on units with the integration function ([PG02](references/MODBUS_REGISTERS.md#pg02)); an integration request that cannot act (brine in winter, no integration function) does not show as Cool or Heat, and one set elsewhere in winter shows as Heat whatever *Allow winter heating* says.
  - *Turn on* switches the unit on with nothing requested (Standby, or Auto where offered); *turn off* is Off.
  - The action is *Cooling* only for a summer integration request the unit acts on with the compressor running and no AL03.
  - The action is *Heating* only when the unit can be doing it: there is a winter integration request (one from Home Assistant or a display, or the unit's own while the room is below [SEtH](references/MODBUS_REGISTERS.md#seth) + [PF12](references/MODBUS_REGISTERS.md#pf12)), the unit has the integration function ([PG02](references/MODBUS_REGISTERS.md#pg02)), the water valve / pump output is on, AL04 is not active, the compressor is off and the water is at least [PC08](references/MODBUS_REGISTERS.md#pc08). Otherwise the action is *Idle*, or *Drying* while the unit dehumidifies. *Allow winter heating* does not enter, because the unit knows nothing of it. On a brine circuit a winter integration request only circulates cold brine and never shows as *Heat* or *Heating*. Not tested on a real unit.
  - **Available for**: all units. Current temperature, target temperature and target humidity only with a display or a room probe.
  - **Remarks**: The target humidity is limited to [PH29](references/MODBUS_REGISTERS.md#ph29)–[PH30](references/MODBUS_REGISTERS.md#ph30). The target temperature is [SEtC](references/MODBUS_REGISTERS.md#setc) in summer, limited to [PH07](references/MODBUS_REGISTERS.md#ph07)–[PH08](references/MODBUS_REGISTERS.md#ph08), and [SEtH](references/MODBUS_REGISTERS.md#seth) in winter, limited to [PH09](references/MODBUS_REGISTERS.md#ph09)–[PH10](references/MODBUS_REGISTERS.md#ph10) (factory 14 °C both).

### Numbers

- **Humidity setpoint**: Target humidity for the unit's own dehumidifying, 0–100 %RH ([PU01](references/MODBUS_REGISTERS.md#pu01), [1586](references/MODBUS_REGISTERS.md#reg-1586)). <a id="humidity-setpoint"></a>
  - **Available for**: units with a display or a humidity probe.
  - **Remarks**: Configuration entity.
- **Summer setpoint**: Target room temperature for the unit's own cooling, 15–35 °C ([SEtC](references/MODBUS_REGISTERS.md#setc), [1584](references/MODBUS_REGISTERS.md#reg-1584)), limited by the unit to [PH07](references/MODBUS_REGISTERS.md#ph07)–[PH08](references/MODBUS_REGISTERS.md#ph08). <a id="summer-setpoint"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.
- **Winter setpoint**: Target room temperature for the unit's own heating, 5–35 °C ([SEtH](references/MODBUS_REGISTERS.md#seth), [1585](references/MODBUS_REGISTERS.md#reg-1585)): the unit heats by itself below [SEtH](references/MODBUS_REGISTERS.md#seth) − [PF12](references/MODBUS_REGISTERS.md#pf12) (see [The unit heats on its own](using.md#the-unit-heats-on-its-own)). Limited by the unit to [PH09](references/MODBUS_REGISTERS.md#ph09)–[PH10](references/MODBUS_REGISTERS.md#ph10) (factory 14 °C both). <a id="winter-setpoint"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.
- **Fan min speed (dehumidify)**: Lower fan limit while dehumidifying, and the fan's start speed, 0–100 % ([PF28](references/MODBUS_REGISTERS.md#pf28), [1853](references/MODBUS_REGISTERS.md#reg-1853)). The proven way to raise the fan: raising it above the running speed raises the fan; lowering it does not slow a running fan. <a id="fan-min-speed-dehumidify"></a>
  - **Available for**: `R` units.
  - **Remarks**: The unit stores each change in a memory that wears with every write, so change it when needed, not from a control loop. Configuration entity.
- **Fan max speed (dehumidify)**: Upper fan limit while dehumidifying, 0–100 % ([PF10](references/MODBUS_REGISTERS.md#pf10), [1647](references/MODBUS_REGISTERS.md#reg-1647)). <a id="fan-max-speed-dehumidify"></a>
  - **Available for**: `R` units.
  - **Remarks**: Configuration entity.
- **Fan min speed (cooling)**: Lower fan limit while cooling, 0–100 % ([PF27](references/MODBUS_REGISTERS.md#pf27), [1852](references/MODBUS_REGISTERS.md#reg-1852)). <a id="fan-min-speed-cooling"></a>
  - **Available for**: `R` units.
  - **Remarks**: Configuration entity.
- **Fan max speed (cooling)**: Upper fan limit while cooling, 0–100 % ([PF09](references/MODBUS_REGISTERS.md#pf09), [1646](references/MODBUS_REGISTERS.md#reg-1646)). <a id="fan-max-speed-cooling"></a>
  - **Available for**: `R` units.
  - **Remarks**: Configuration entity.
- **Fan min speed (VMC)**: Lower fan limit in ventilation-only (VMC) mode, 0–100 % ([PF07](references/MODBUS_REGISTERS.md#pf07), [1644](references/MODBUS_REGISTERS.md#reg-1644)). <a id="fan-min-speed-vmc"></a>
  - **Available for**: `R` units.
  - **Remarks**: Configuration entity.
- **Dehumidify differential**: The unit's own dehumidify hysteresis, 0–100 %RH ([PU07](references/MODBUS_REGISTERS.md#pu07), [1694](references/MODBUS_REGISTERS.md#reg-1694)). <a id="dehumidify-differential"></a>
  - **Available for**: units with a display or a humidity probe.
  - **Remarks**: Configuration entity.
- **Min room temp for dehumidify**: Below this room temperature the unit refuses to dehumidify, **also when Home Assistant asks**, if the unit knows the room temperature, 0–30 °C ([PU13](references/MODBUS_REGISTERS.md#pu13), [1889](references/MODBUS_REGISTERS.md#reg-1889)). <a id="min-room-temp-for-dehumidify"></a>
  - **Remarks**: Configuration entity.
- **Min room temp differential**: How far above *Min room temp for dehumidify* the unit allows dehumidifying again, 0.1–20 °C ([PU14](references/MODBUS_REGISTERS.md#pu14), [1890](references/MODBUS_REGISTERS.md#reg-1890)). <a id="min-room-temp-differential"></a>
  - **Remarks**: Configuration entity.
- **Fan minimum runtime**: The unit's minimum fan run time, 0–999 s ([PF01](references/MODBUS_REGISTERS.md#pf01), [1638](references/MODBUS_REGISTERS.md#reg-1638)). <a id="fan-minimum-runtime"></a>
  - **Remarks**: Configuration entity.
- **Fan post-run time**: How long the fan runs on after a request, 0–999 s ([PF03](references/MODBUS_REGISTERS.md#pf03), [1640](references/MODBUS_REGISTERS.md#reg-1640)). <a id="fan-post-run-time"></a>
  - **Remarks**: Configuration entity.
- **Humidity setpoint minimum**: Lowest humidity setpoint the unit accepts, 0–100 %RH ([PH29](references/MODBUS_REGISTERS.md#ph29), [1892](references/MODBUS_REGISTERS.md#reg-1892)). <a id="humidity-setpoint-minimum"></a>
  - **Remarks**: Configuration entity.
- **Humidity setpoint maximum**: Highest humidity setpoint the unit accepts, 0–100 %RH ([PH30](references/MODBUS_REGISTERS.md#ph30), [1893](references/MODBUS_REGISTERS.md#reg-1893)). <a id="humidity-setpoint-maximum"></a>
  - **Remarks**: Configuration entity.
- **Summer setpoint minimum**: Lowest summer setpoint the unit accepts, 5–35 °C; hej.luft's value is 14 °C ([PH07](references/MODBUS_REGISTERS.md#ph07), [1783](references/MODBUS_REGISTERS.md#reg-1783)). <a id="summer-setpoint-minimum"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.
- **Summer setpoint maximum**: Highest summer setpoint the unit accepts, 5–35 °C; hej.luft's value is 28 °C ([PH08](references/MODBUS_REGISTERS.md#ph08), [1784](references/MODBUS_REGISTERS.md#reg-1784)). <a id="summer-setpoint-maximum"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.
- **Winter setpoint minimum**: Lowest winter setpoint the unit accepts, 5–35 °C (factory 14 °C). Raising it above the winter setpoint makes the unit heat earlier on its own; lower it, then the winter setpoint, to stop that ([PH09](references/MODBUS_REGISTERS.md#ph09), [1785](references/MODBUS_REGISTERS.md#reg-1785)). <a id="winter-setpoint-minimum"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.
- **Winter setpoint maximum**: Highest winter setpoint the unit accepts, 5–35 °C (factory 14 °C) ([PH10](references/MODBUS_REGISTERS.md#ph10), [1786](references/MODBUS_REGISTERS.md#reg-1786)). <a id="winter-setpoint-maximum"></a>
  - **Available for**: units with a display or a room temperature probe.
  - **Remarks**: Configuration entity.

### Selects

- **Season**: Summer or winter, for a unit without a display ([HB04](references/MODBUS_REGISTERS.md#hb04), [1825](references/MODBUS_REGISTERS.md#reg-1825)): the Modbus manual's method, it flips how the open DI4 contact is read. *Operating mode (season)* shows what the unit uses. Switching to winter is refused while an integration request is on (it would turn into heating) and, on brine, while dehumidifying. <a id="season"></a>
  - **Options**: Summer, Winter.
  - **Remarks**: **If a contact is wired to DI4, closing it inverts the meaning.**
- **Winter dehumidification**: Whether and how the unit dehumidifies in the heating season; the option without water does not work on an HRDS+ ([PU02](references/MODBUS_REGISTERS.md#pu02), [1689](references/MODBUS_REGISTERS.md#reg-1689)). <a id="winter-dehumidification"></a>
  - **Options**: Disabled, With water, Without water.
  - **Remarks**: Configuration entity.

### Sensors

- **Room temperature**: Room temperature in °C; the unit's automatic cooling and heating use it ([499](references/MODBUS_REGISTERS.md#reg-499)). <a id="room-temperature"></a>
  - **Available for**: units with a display or a room temperature probe.
- **Room humidity**: Room humidity in %RH; the unit's automatic dehumidifying uses it ([505](references/MODBUS_REGISTERS.md#reg-505)). <a id="room-humidity"></a>
  - **Available for**: units with a display or a humidity probe.
- **Water temperature**: Water temperature at the unit in °C; the unit's over- and under-temperature protection uses it ([501](references/MODBUS_REGISTERS.md#reg-501)). <a id="water-temperature"></a>
- **Evaporator temperature**: Evaporator temperature in °C; the unit modulates the compressor on it ([511](references/MODBUS_REGISTERS.md#reg-511)). <a id="evaporator-temperature"></a>
- **Active setpoint**: The room temperature setpoint the unit uses right now, in °C ([1111](references/MODBUS_REGISTERS.md#reg-1111)). <a id="active-setpoint"></a>
- **Supply fan output**: The speed the fan is driven at, in % ([639](references/MODBUS_REGISTERS.md#reg-639)). <a id="supply-fan-output"></a>
  - **Available for**: `R` units.
- **Supply fan speed**: Fan speed in rpm. **Unknown** unless an input of the unit is allocated to the fan tachometer (input function 45 or 46 on [HA01](references/MODBUS_REGISTERS.md#ha01), [HA04](references/MODBUS_REGISTERS.md#ha04)–[HA07](references/MODBUS_REGISTERS.md#ha07), [HB01](references/MODBUS_REGISTERS.md#hb01), [HB02](references/MODBUS_REGISTERS.md#hb02), read at start); without one the unit reports 0 with the fan running ([1117](references/MODBUS_REGISTERS.md#reg-1117)). <a id="supply-fan-speed"></a>
  - **Available for**: `R` units.
- **Supply fan status**: The unit's fan status: Off, Starting, On, Stopping or Alarm ([1119](references/MODBUS_REGISTERS.md#reg-1119)). <a id="supply-fan-status"></a>
  - **Available for**: `R` units.
- **Manual fan speed**: The unit's own manual fan request in % ([PM20](references/MODBUS_REGISTERS.md#pm20), [1614](references/MODBUS_REGISTERS.md#reg-1614)), read-only. The unit sets it to the band minimum ([PF28](references/MODBUS_REGISTERS.md#pf28)) when the fan starts, up to a raised minimum during a run, and to 0 when a request ends; the fan runs at it. It reads the same as *Manual fan request (display)*. <a id="manual-fan-speed"></a>
  - **Available for**: `R` units.
- **Supply fan airflow**: Estimated recirculation airflow in m³/h, from the fan output and the airflow calibration; see [Airflow sensors](fan-and-airflow.md#airflow-sensors). <a id="supply-fan-airflow"></a>
  - **Available for**: `R` units.
- **Recirculation damper**: The motorised recirculation damper: *On* when room air is recirculated across the coil, *Off*, or *Disabled* when no damper is wired ([1134](references/MODBUS_REGISTERS.md#reg-1134)). <a id="recirculation-damper"></a>
- **Compressor output**: Compressor modulation in % ([641](references/MODBUS_REGISTERS.md#reg-641)). <a id="compressor-output"></a>
- **Compressor status**: The compressor's status: Off, Wait, On, Alarm or Manual ([1122](references/MODBUS_REGISTERS.md#reg-1122)). <a id="compressor-status"></a>
- **Mode status**: Summer or winter, each as manual, automatic or set by a digital input ([1110](references/MODBUS_REGISTERS.md#reg-1110)). <a id="mode-status"></a>
- **Operating mode (season)**: The season setting: Summer, Winter or Auto ([1583](references/MODBUS_REGISTERS.md#reg-1583)). <a id="operating-mode-season"></a>

There is no air quality sensor, although the controller has a register for one
([506](references/MODBUS_REGISTERS_UNUSED.md#reg-506)): hej.luft says such a probe
is only meant for units with an extract fan, which the HRDS+ does not have.

### Switches

- **Unit on/off request**: The on/off command: switches the unit on and off over Modbus. The unit follows it only while [Enable on/off via Modbus (PH02)](#enable-on-off-via-modbus-ph02) is on ([1105](references/MODBUS_REGISTERS.md#reg-1105)). <a id="unit-on-off-request"></a>
  - **Remarks**: Needs *Enable on/off via Modbus (PH02)* on the setup device.
- **Dehumidify request**: The dehumidify request. In winter on a brine circuit only with a passing brine temperature guard ([1140](references/MODBUS_REGISTERS.md#reg-1140)). <a id="dehumidify-request"></a>
  - **Remarks**: Needs *Enable dehumidify (DEU) via Modbus (PH28)* on the setup device.
- **Integration request (cool in summer, heat in winter)**: The integration request: dehumidify and cool in summer, **heat in winter**. Refused outside summer unless *Allow winter heating* is on in the integration options; always refused in winter on a brine circuit ([1139](references/MODBUS_REGISTERS.md#reg-1139)). <a id="integration-request-cool-in-summer-heat-in-winter"></a>
  - **Remarks**: Needs *Enable integration (INT) via Modbus (PH27)* on the setup device.
- **Force dehumidify when cooling**: On (factory): an integration request also starts the compressor. Off: the integration request cools only with the water, according to the handbook; not tested ([PU05](references/MODBUS_REGISTERS.md#pu05), [1692](references/MODBUS_REGISTERS.md#reg-1692)); see [Operating modes in summer](using.md#operating-modes-in-summer). <a id="force-dehumidify-when-cooling"></a>
  - **Remarks**: Configuration entity.

### Diagnostic

Read-only values for troubleshooting. Home Assistant shows them in the Diagnostic section of the device page.

- **Manual fan request (display)**: The display's manual fan request in %. Without a display the unit sets it to the band minimum when the fan starts and raises it with a raised minimum ([1114](references/MODBUS_REGISTERS.md#reg-1114)). <a id="manual-fan-request-display"></a>
  - **Available for**: `R` units.
- **Fan integration request**: The fan request of the room-temperature fan control during an integration request in %; it needs a room temperature probe ([1112](references/MODBUS_REGISTERS.md#reg-1112)). 0 while dehumidifying; a non-zero value during an integration request has not been seen on a real unit yet. <a id="fan-integration-request"></a>
  - **Available for**: `R` units.
- **Water valve / pump output**: Relay K5, the external water valve (V3V) and the pump output (PM) switched with it: Off, On or Not configured ([1126](references/MODBUS_REGISTERS.md#reg-1126)). <a id="water-valve-pump-output"></a>
- **Water condenser valve**: Relay K4, the internal valve. On in standby and while dehumidifying, because the output is set as normally closed. It should read Off while cooling, which has not been seen yet ([UNIT_BEHAVIOUR §6.4](references/UNIT_BEHAVIOUR.md#64-internal-valve)); the climate action does not use it ([1124](references/MODBUS_REGISTERS.md#reg-1124)). <a id="water-condenser-valve"></a>
- **Water circuit check**: `ok` or `attention`; the attribute `issues` lists what is wrong, see [Water circuit](water-and-brine.md#water-circuit). <a id="water-circuit-check"></a>
- **Supply fan max airflow**: The maximum fan airflow in m³/h, from the airflow calibration in the integration options. <a id="supply-fan-max-airflow"></a>
- **Max total airflow**: The same value as *Supply fan max airflow*, kept for convenience. <a id="max-total-airflow"></a>
- **Firmware**: The firmware revision the unit's controller reports when the integration sets up, for example `V01.00.09.02` (Modbus device identification). Unknown when the Modbus gateway does not forward the device identification. After a firmware update, reload the integration to see the new revision. <a id="firmware"></a>
## HRDS+ setup

**Why it exists.** A headless unit needs a dozen settings reviewed before it is
safe to operate: display priority, probes, the Modbus enables, time programs,
the remote contact. They are one checklist on their own device. **Why it is
separate:** the main device stays an operating surface, and nothing here is
touched day to day. The Modbus enables are yours to set and the integration
never writes them; *Allow operational requests* is the integration's own gate.
The **Setup check** sensor lists what is left to fix; the
[first-use checklist](setup.md#first-use-checklist) walks through it.

### Binary sensors

- **Room temperature probe OK**: On while the room temperature probe is healthy (AL28 not active; [769](references/MODBUS_REGISTERS.md#reg-769), bit 11). **Unknown** without a display or a probe on AI2 ([HA02](references/MODBUS_REGISTERS.md#ha02)): there is nothing to check. <a id="room-temperature-probe-ok"></a>
- **Room humidity probe OK**: On while the room humidity probe is healthy (AL34 not active; [770](references/MODBUS_REGISTERS.md#reg-770), bit 1). **Unknown** without a display or a probe on AI3 ([HA03](references/MODBUS_REGISTERS.md#ha03)). <a id="room-humidity-probe-ok"></a>
- **Unit has integration function (PG02)**: On when the unit has the integration (INT) function, [PG02](references/MODBUS_REGISTERS.md#pg02) = 1 ([1798](references/MODBUS_REGISTERS.md#reg-1798)). An installer setting, read-only, not a Modbus permission. <a id="unit-has-integration-function-pg02"></a>
- **Remote on/off contact closed**: State of the remote on/off contact (meaning inferred, unverified) ([257](references/MODBUS_REGISTERS.md#reg-257), bit 0). <a id="remote-on-off-contact-closed"></a>

### Numbers

- **Evaporator temperature for dehumidifying**: What a dehumidify request sets the evaporator (the cold coil that dries the air) to, while the switch below is on; 5–10 °C, default 6 °C ([PU11](references/MODBUS_REGISTERS.md#pu11), [1873](references/MODBUS_REGISTERS.md#reg-1873)). <a id="evaporator-temperature-for-dehumidifying"></a>
  - **Remarks**: From about 10 °C there is little or no drying. Much below 6 °C the coils can ice up. Kept by Home Assistant and across restarts; changing it writes nothing to the unit. See [Evaporator temperature per request](using.md#evaporator-temperature-per-request).
- **Evaporator temperature for cooling**: The same for a cooling request in summer, 8–12 °C, default 11 °C ([PU11](references/MODBUS_REGISTERS.md#pu11), [1873](references/MODBUS_REGISTERS.md#reg-1873)). <a id="evaporator-temperature-for-cooling"></a>
  - **Remarks**: With a low value the supply ducts can sweat, above all uninsulated ones in humid rooms ([Cooling and the supply ducts](using.md#cooling-and-the-supply-ducts)). Kept by Home Assistant and across restarts; changing it writes nothing to the unit.

### Selects

- **T/H probe source (HA00)**: Which source feeds the room temperature and humidity ([HA00](references/MODBUS_REGISTERS.md#ha00), [1803](references/MODBUS_REGISTERS.md#reg-1803)). **Set to *None / external probes* when running without a display.** With a display fitted, that setting also ends the display's automatic requests, but its room temperature and humidity are then missing. <a id="t-h-probe-source-ha00"></a>
  - **Options**: None/external, CNU2 T, CNU2 T+H, CNU T, CNU T+H, EPJ T, EPJ T+H.
- **T/H probe temperature input (AI2, HA02)**: What is wired to analog input AI2, terminal M2 ([HA02](references/MODBUS_REGISTERS.md#ha02), [1805](references/MODBUS_REGISTERS.md#reg-1805)). Without a display this is the only room temperature the unit can regulate on. **Leave on *Unused* unless a probe is wired**, or the unit raises AL28. <a id="t-h-probe-temperature-input-ai2-ha02"></a>
  - **Options**: Unused, Room temperature probe (NTC 10 kΩ).
- **T/H probe humidity input (AI3, HA03)**: The same for AI3 (terminal M3) and a humidity probe ([HA03](references/MODBUS_REGISTERS.md#ha03), [1806](references/MODBUS_REGISTERS.md#reg-1806)); with nothing wired it raises AL34. A code other than these shows as unknown and the setup check reports `probe_input_unrecognised`. <a id="t-h-probe-humidity-input-ai3-ha03"></a>
  - **Options**: Unused, Room humidity probe (4–20 mA), Room humidity probe (0–10 V).

### Sensors

- **Setup check**: `ok` or `attention`; the attribute `issues` lists the open items and `to_fix` says what to do about each. <a id="setup-check"></a>
- **Unit status**: Why the unit is off (by display, digital input, Modbus, time program or clock), or On ([1104](references/MODBUS_REGISTERS.md#reg-1104)). <a id="unit-status"></a>
- **Remote on/off input (HB03)**: How the remote on/off contact is used ([HB03](references/MODBUS_REGISTERS.md#hb03), [1824](references/MODBUS_REGISTERS.md#reg-1824)): unused, normally closed or normally open. <a id="remote-on-off-input-hb03"></a>
- **Season change owner (PC11)**: Who owns the season change when a display is connected ([PC11](references/MODBUS_REGISTERS.md#pc11), [1878](references/MODBUS_REGISTERS.md#reg-1878)). <a id="season-change-owner-pc11"></a>
- **Temperature unit (PH05)**: Celsius or Fahrenheit ([PH05](references/MODBUS_REGISTERS.md#ph05), [1781](references/MODBUS_REGISTERS.md#reg-1781)). <a id="temperature-unit-ph05"></a>
- **Damper pre-start time (PS01)**: How long the damper opens before the fan starts, in seconds ([PS01](references/MODBUS_REGISTERS.md#ps01), [1698](references/MODBUS_REGISTERS.md#reg-1698)). <a id="damper-pre-start-time-ps01"></a>

### Switches

- **Allow operational requests**: The integration's own safety gate. Off after installing; while off, switching on, dehumidifying, cooling and heating are refused. Kept across restarts. See [Allow operational requests](setup.md#allow-operational-requests). <a id="allow-operational-requests"></a>
- **Set evaporator temperature with requests (PU11)**: Allows a dehumidify or cooling request from Home Assistant to set the evaporator temperature to the matching number above ([PU11](references/MODBUS_REGISTERS.md#pu11), [1873](references/MODBUS_REGISTERS.md#reg-1873)). Off after installing; kept across restarts. See [Evaporator temperature per request](using.md#evaporator-temperature-per-request). <a id="set-evaporator-temperature-with-requests-pu11"></a>
- **Enable on/off via Modbus (PH02)**: Lets Home Assistant switch the unit on and off ([PH02](references/MODBUS_REGISTERS.md#ph02), [1778](references/MODBUS_REGISTERS.md#reg-1778)). This is the permission, not the on/off command, which is [Unit on/off request](#unit-on-off-request). Without the permission the unit ignores that request, so a unit that only its *off* keeps off starts: see [Taking back the on/off permission can start the unit](setup.md#taking-back-the-onoff-permission-can-start-the-unit). Yours to set; the integration never changes it ([What Home Assistant may control](setup.md#what-home-assistant-may-control)). <a id="enable-on-off-via-modbus-ph02"></a>
- **Enable dehumidify (DEU) via Modbus (PH28)**: Lets Home Assistant request dehumidifying ([PH28](references/MODBUS_REGISTERS.md#ph28), [1870](references/MODBUS_REGISTERS.md#reg-1870)). Yours to set. <a id="enable-dehumidify-deu-via-modbus-ph28"></a>
- **Enable integration (INT) via Modbus (PH27)**: Lets Home Assistant request integration: cool in summer, heat in winter ([PH27](references/MODBUS_REGISTERS.md#ph27), [1869](references/MODBUS_REGISTERS.md#reg-1869)). Yours to set. <a id="enable-integration-int-via-modbus-ph27"></a>
- **Enable on/off via display (PH01)**: On/off by a wired display ([PH01](references/MODBUS_REGISTERS.md#ph01), [1777](references/MODBUS_REGISTERS.md#reg-1777)). Kept **off** while the option *A wired CNU2 display is connected* is off (the default); turning it on by hand is undone on the next poll. With a display fitted, *off* only stops the display from switching the unit off; it still raises its automatic requests. <a id="enable-on-off-via-display-ph01"></a>
- **Time programs enabled (PH03)**: Time programs can switch the unit off ([PH03](references/MODBUS_REGISTERS.md#ph03), [1779](references/MODBUS_REGISTERS.md#reg-1779)); switch it off for control from Home Assistant only. <a id="time-programs-enabled-ph03"></a>
- **Unit on by DI request (PC12)**: A request on a digital input starts the unit even with the OFF contact open ([PC12](references/MODBUS_REGISTERS.md#pc12), [1894](references/MODBUS_REGISTERS.md#reg-1894)). <a id="unit-on-by-di-request-pc12"></a>

## HRDS+ installer

**Why it exists.** The handbook's installer menu (§5.3) has about 120
parameters that the HRDS+ uses and that have no entity on the other devices. They
are not needed for setup or normal use.
**Why it is separate and opt-in:** a few of them cut the connection or are
destructive, and reading them all makes the poll too heavy for the real unit,
so the device is **off by default** and its registers are never part of the
regular poll. Turn on *Installer device* in the integration options
(**Settings → Devices & services → HRDS+ → Configure**); turning it off again
removes the device and its entities. Each parameter's name starts with its
code, for example *PC07 Max water temperature for dehumidify / summer
integration*.

The parameters are read when the option is turned on, at each start of the
integration, and when you press **Refresh installer parameters**; after you
change one, just that register is read back.
([PC07](references/MODBUS_REGISTERS.md#pc07), [PC08](references/MODBUS_REGISTERS.md#pc08),
[PU08](references/MODBUS_REGISTERS.md#pu08) and [PF12](references/MODBUS_REGISTERS.md#pf12),
which the water check and the heating logic use, are read once at start even
without the installer device.)

**A value Home Assistant accepts here is not always a good one for the HRDS+.**
Most parameters can be set in the full range of the controller, which is made for
other units too. Only where hej.luft gave a tighter limit does the entity keep to
it: [PE06](references/MODBUS_REGISTERS.md#pe06), [PE07](references/MODBUS_REGISTERS.md#pe07),
[PE21](references/MODBUS_REGISTERS.md#pe21), [PE22](references/MODBUS_REGISTERS.md#pe22) and
[PU11](references/MODBUS_REGISTERS.md#pu11). Change the others only if you know what they do, and
compare with [hej.luft's values](references/VENDOR_PARAMETERS.md).

The parameters are grouped as in the unit's menus and the register reference.
They are **not listed one by one** here: each section links to the full list
with addresses, ranges and scaling. Because each name starts with its code, Home
Assistant shows a group together, as far as it separates writable parameters
(*Configuration*) from read-only ones (*Diagnostic*).

| Section | Holds | In Home Assistant |
|---|---|---|
| [§6 Maintenance menu (level 2)](references/MODBUS_REGISTERS.md#6-maintenance-menu-level-2) | Hour counters, probe offsets, manual settings | Configuration entities; read-only: compressor hours [PM04](references/MODBUS_REGISTERS.md#pm04), forced compressor [PM21](references/MODBUS_REGISTERS.md#pm21) |
| [§7.1 Control (PC)](references/MODBUS_REGISTERS.md#71-control-pc) | Season change, water temperature limits | Configuration entities |
| [§7.2 Fans (PF)](references/MODBUS_REGISTERS.md#72-fans-pf) | Fan speeds, steps and timing | Configuration entities |
| [§7.3 Compressor (PE)](references/MODBUS_REGISTERS.md#73-compressor-pe) | Compressor times, output and speed | Configuration entities; read-only: safety-time bypass [PE05](references/MODBUS_REGISTERS.md#pe05), fixed speeds [PE27](references/MODBUS_REGISTERS.md#pe27) and [PE28](references/MODBUS_REGISTERS.md#pe28) |
| [§7.4 Water valves (Pb)](references/MODBUS_REGISTERS.md#74-water-valves-pb) | Valve delays, anti-stagnation | Configuration entities |
| [§7.5 Dehumidification (PU)](references/MODBUS_REGISTERS.md#75-dehumidification-pu) | Dehumidify conditions, evaporator setpoint | Configuration entities |
| [§7.8 Protection and alarm settings (PA)](references/MODBUS_REGISTERS.md#78-protection-and-alarm-settings-pa) | Alarm delays, relays and limits | Configuration entities |
| [§7.9 Other: Modbus link, enables, limits and display (PH)](references/MODBUS_REGISTERS.md#79-other-modbus-link-enables-limits-and-display-ph) | Holiday program, Modbus and CAN link, refrigerant | Configuration entity: [PH04](references/MODBUS_REGISTERS.md#ph04); the rest is read-only (changing the link would cut the connection) |
| [§7.10 Test mode (PT)](references/MODBUS_REGISTERS.md#710-test-mode-pt) | Test mode | Read-only, diagnostic |
| [§8.2 Analog inputs (HA)](references/MODBUS_REGISTERS.md#82-analog-inputs-ha) | What each analog input is used for (probes, requests) | Read-only, diagnostic, as text |
| [§8.3 Digital inputs (HB)](references/MODBUS_REGISTERS.md#83-digital-inputs-hb) | What each digital input is used for (pressure switches) | Read-only, diagnostic, as text |
| [§8.4 Analog outputs (HC)](references/MODBUS_REGISTERS.md#84-analog-outputs-hc) | What each analog output drives (fan, compressor) | Read-only, diagnostic, as text |
| [§8.5 Digital outputs (HD)](references/MODBUS_REGISTERS.md#85-digital-outputs-hd) | What each relay switches (damper, alarm, valves, compressor) | Read-only, diagnostic, as text |

* Parameters the HRDS+ does not use (for example for a return fan, a heat
  exchanger or an expansion board) have no entity; see
  [the list](references/MODBUS_REGISTERS_UNUSED.md).
* A few that only matter with extra probes or contacts, or for a function not
  intended for the HRDS+ (automatic season change), are **disabled by default**.
* Never exposed: passwords, [PH15](references/MODBUS_REGISTERS.md#ph15)
  *restore factory defaults*, [PH18](references/MODBUS_REGISTERS.md#ph18)
  *clear alarm history*.

### Buttons

- **Refresh installer parameters**: Reads every installer register once. <a id="refresh-installer-parameters"></a>
  - **Remarks**: Configuration entity.

### Diagnostic

Read-only; Home Assistant shows it in the Diagnostic section of the device page.

- **Installer parameters last read**: When the installer parameters were last read. <a id="installer-parameters-last-read"></a>
