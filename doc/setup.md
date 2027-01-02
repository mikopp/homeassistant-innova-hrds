# Setup in detail

Everything about setting up the integration that the short version in the
README leaves out. Back to the [README](../README.md).

- [The Modbus gateway](#the-modbus-gateway)
- [Fields and options](#fields-and-options)
- [Is it really an HRDS+?](#is-it-really-an-hrds)
- [Without a display](#without-a-display)
- [The devices](#the-devices)
- [First-use checklist](#first-use-checklist)
- [What Home Assistant may control](#what-home-assistant-may-control)
- [Probe requirements](#probe-requirements)
- [Updating](#updating)

## The Modbus gateway

The HRDS+ **does not speak Modbus TCP itself**. Its control board only has a serial
port: Modbus RTU over RS-485, on the terminals `RS+` and `RS−`. Home Assistant
speaks Modbus TCP over the network. A gateway (also sold as a converter) sits
between them and translates:

```
HRDS+  ── RS-485, two wires (Modbus RTU) ──  Gateway  ── network (Modbus TCP) ──  Home Assistant
```

**Choosing one.** It must convert **Modbus RTU to Modbus TCP**. An adapter that only
passes the serial data on unchanged ("transparent" or "RTU over TCP" mode) does not
work with this integration. Many devices can do both: select the Modbus TCP mode.

**Setting it up.** The serial side of the gateway must match the unit. Factory
settings of the HRDS+ ([details](references/MODBUS_REGISTERS.md#1-transport-and-framing)):

| Setting | Value |
|---|---|
| Baud rate | 9600 |
| Data bits, parity, stop bits | 8, none, 1 |
| Modbus address | 1 |

Give the gateway a fixed IP address. That address is the **Host** in Home Assistant,
not an address of the HRDS+; the **Modbus slave ID** is the unit's Modbus address.

**Slow reading?** Every read takes about 30 requests. Some gateways have an extra
function that can slow each of them down. On a Waveshare *RS232/485 TO WIFI ETH* it is called
**Modbus Polling**: if only Home Assistant uses the gateway, turn it off, press
*Apply* and restart the gateway. On one unit that cut the reading of the installer
parameters from about 30 to under 10 seconds. Leave the working mode on Modbus TCP
to Modbus RTU; that is a different setting.

**Wiring.** Have it done by a qualified person. The polarity matters: connect `+` to
`+` and `−` to `−`. The vendor's
[Modbus manual](references/HRDS+_Modbus_RTU_RS485_DE.pdf) (German) describes the
cable and the termination switch on the board.

## Fields and options

| Field | Default | Notes |
|-------|---------|-------|
| Name  | `HRDS+` | Display name / device name |
| Host  | —       | IP / hostname of the [Modbus gateway](#the-modbus-gateway) |
| Port  | 502   | Modbus TCP port |
| Modbus slave ID | `1` | Factory default unit address |
| Scan interval | `30 s` | Polling period (min 5 s) |
| Model | `30`    | Device size: `30` = HRDS+ 30 (max 300 m³/h), `50` = HRDS+ 50 (max 500 m³/h). Sets the airflow defaults. |
| A wired CNU2 display is connected | off | Leave **off** for a unit driven only from Home Assistant (see below). |
| Water register connected to | Heating/cooling circuit | Choose **Brine circuit** if the unit is on the brine of a ground-source heat pump ([Water circuit and brine](water-and-brine.md#water-circuit-and-brine)). |
| Allow winter heating | off | Lets Home Assistant request heating in winter, with water from the heating circuit, and accepts that the unit heats on its own ([The unit heats on its own](using.md#the-unit-heats-on-its-own)). Off: Home Assistant refuses its own winter integration requests. Cannot be turned on together with a brine circuit. |
| Brine temperature guard sensor | empty | Optional Home Assistant temperature sensor on the brine supply ([Brine temperature guard](water-and-brine.md#brine-temperature-guard)). |
| Brine guard minimum temperature | 8 °C | Lowest brine temperature at which a request may start. |

All fields can be changed later under **Configure**. Two more options are only
there: *Supply fan max airflow (m³/h)* (see [Airflow sensors](fan-and-airflow.md#airflow-sensors))
and *Installer device*, which adds the
[installer device](entity-reference.md#hrds-installer).

## Is it really an HRDS+?

Before anything is written, the integration checks that the address really is an
HRDS+: the controller must identify itself as EVCO `EPB9…` over Modbus (FC 43)
and its status registers must make sense. Anything else is refused with
*"not an HRDS+"*, so a wrong IP or slave ID cannot have settings written into it.
If the form says *"Cannot reach the unit"*, check the host, the port and the
slave ID.

## Without a display

Without a display, the integration keeps two registers at the values the unit
needs to run under Modbus control. They are the only registers it writes without
being asked:

* **[PH01_Enable_OnOffByKey](references/MODBUS_REGISTERS.md#ph01) = 0**: no on/off from a display. With [PH01](references/MODBUS_REGISTERS.md#ph01) = 1 and no display
  the unit stays *Off (display)* and ignores Modbus.
* **[HA00_TH_Probe_Source](references/MODBUS_REGISTERS.md#ha00) = 0**: no display sensors.

It reads both with every poll and writes one only when it reads back a wrong
value, for example after a factory reset or a manual change. While both hold 0
nothing is written, not on connection, restart or power cycle, because the
unit keeps its settings and its memory wears with every write. If the unit does
not keep a write, the integration stops trying after a few polls (see
[ADR-0010](../.claude/rules/adr/0010-headless-by-default.md)). If you *do* have a
display, tick the option and the integration leaves both alone. Nothing else is
written on connection: the Modbus enables are yours
([What Home Assistant may control](#what-home-assistant-may-control)). With the
switch
[*Set evaporator temperature with requests (PU11)*](entity-reference.md#set-evaporator-temperature-with-requests-pu11)
on, a request also
sets [PU11_Evaporation_Setpoint](references/MODBUS_REGISTERS.md#pu11), see
[Evaporator temperature per request](using.md#evaporator-temperature-per-request).

## The devices

The entities are split over three devices by purpose:

| Device | What is there | When you touch it |
|--------|---------------|-------------------|
| **HRDS+ setup** (linked to the main device) | What decides whether the unit can run at all: the [*Setup check*](entity-reference.md#setup-check), [*Allow operational requests*](entity-reference.md#allow-operational-requests), the Modbus and display enables, probe allocation, remote on/off and season inputs, time programs, wiring facts; also the optional [evaporator temperature per request](using.md#evaporator-temperature-per-request) | Once, after installing, and again if the wiring changes |
| **HRDS+**, main section | Climate, season, the request switches, live readings, status and alarms | Day to day |
| **HRDS+**, *Configuration* section | Tuning: setpoints (only with a probe), fan bands, minimum room temperature, fan run times | Occasionally |
| **HRDS+**, *Diagnostic* section | Water valve and pump, water circuit check, airflow calibration | When troubleshooting |
| **HRDS+ installer** (linked, opt-in) | The rest of the installer menu ([Installer device](entity-reference.md#hrds-installer)) | Rarely, by an installer |

Entity names start with the name you gave the unit when adding the integration
(*HRDS+* by default); the setup and installer devices add *setup* and
*installer*. Every entity, by device: the [entity reference](entity-reference.md).

<details>
<summary>What the controls of the setup device look like</summary>

<img src="images/setup-controls.png" width="400" alt="Controls of the HRDS+ setup device: the operation gate, the Modbus and display enables, the probe selects and time programs">

</details>

## First-use checklist

1. [*Setup check*](entity-reference.md#setup-check) reads `ok`. If not, see
   [Setup check needs attention](troubleshooting.md#setup-check-needs-attention).
2. **Probe settings match what is wired.** Without a display and without
   probes, [*T/H probe source (HA00)*](entity-reference.md#t-h-probe-source-ha00) is *None / external probes* (the
   integration sets it) and both
   [*T/H probe temperature input (AI2, HA02)*](entity-reference.md#t-h-probe-temperature-input-ai2-ha02) and
   [*T/H probe humidity input (AI3, HA03)*](entity-reference.md#t-h-probe-humidity-input-ai3-ha03) are *Unused*. Select a probe type only where a probe is really
   wired, otherwise the unit raises alarm AL28 / AL34.
3. **The unit facts are right:** [*Recirculation damper*](entity-reference.md#recirculation-damper)
   (not *Disabled* on an `R` model), [*Remote on/off input (HB03)*](entity-reference.md#remote-on-off-input-hb03) and
   [*Remote on/off contact closed*](entity-reference.md#remote-on-off-contact-closed), [*Temperature unit (PH05)*](entity-reference.md#temperature-unit-ph05) (°C).
4. **Season and water circuit fit your installation:** [*Season*](entity-reference.md#season), and the options
   *Water register connected to* and *Allow winter heating*. On a circuit fed by
   a pump the HRDS+ switches (brine in particular), watch [*Water valve / pump output*](entity-reference.md#water-valve-pump-output) turn *On* with the first request and [*Water circuit check*](entity-reference.md#water-circuit-check) stay
   `ok` ([Water circuit and brine](water-and-brine.md#water-circuit-and-brine)).
5. [*Min room temp for dehumidify*](entity-reference.md#min-room-temp-for-dehumidify) in the Configuration section: the unit
   refuses to dehumidify below it. With no room temperature probe, a Modbus
   dehumidify request started the compressor at the shipped 10 °C
   ([T15](references/UNIT_EVIDENCE.md#t15));
   a higher value is untested.
6. The Modbus enables and the evaporator settings carry their description as
   the attribute `hint`, which says when to turn them on. One matters most: leave [*Enable on/off via display (PH01)*](entity-reference.md#enable-on-off-via-display-ph01)
   **off** without a CNU2 display. The Modbus enables are your choice
   ([What Home Assistant may control](#what-home-assistant-may-control)).

## What Home Assistant may control

You are in charge of two things, both on the **HRDS+ setup** device. The
integration never turns either on by itself.

1. **The Modbus enables on the unit**, one per function. Turn on the ones for
   the functions you want Home Assistant to control. Leave a function's enable
   off to keep it on the unit's own controls (display, remote contact, digital
   inputs): Home Assistant then only shows what the unit does, and refuses that
   operation with a message naming the switch to turn on.
2. [*Allow operational requests*](entity-reference.md#allow-operational-requests), the integration's own safety gate (below).

With every enable off (or the gate off), the integration is a monitor: every
reading, status, alarm and setting works, and nothing can make the unit act.

### Which enable gives which function

| To do this from Home Assistant | Turn on (setup device) | Register | While it is off |
|---|---|---|---|
| Switch the unit **on and off**: climate *Off*, climate *turn on/off*, switching from *Off* to any mode, [*Unit on/off request*](entity-reference.md#unit-on-off-request) | **[*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02)** | [PH02_Enable_OnOffByBMS](references/MODBUS_REGISTERS.md#ph02) | The unit's own controls switch it. The climate offers only the modes on the side the unit is on: no *Off* while it runs, only *Off* while it is off. |
| **Dehumidify**: climate *Dry*, [*Dehumidify request*](entity-reference.md#dehumidify-request) | **[*Enable dehumidify (DEU) via Modbus (PH28)*](entity-reference.md#enable-dehumidify-deu-via-modbus-ph28)** | [PH28_Enable_DehumByBMS](references/MODBUS_REGISTERS.md#ph28) | No *Dry*. A dehumidify request from the unit's own humidity logic or the DEU input still shows as *Dry*. *Cool* then needs [*Force dehumidify when cooling*](entity-reference.md#force-dehumidify-when-cooling) on, or it is refused. |
| **Cool in summer, heat in winter**: climate *Cool* / *Heat*, [*Integration request (cool in summer, heat in winter)*](entity-reference.md#integration-request-cool-in-summer-heat-in-winter) | **[*Enable integration (INT) via Modbus (PH27)*](entity-reference.md#enable-integration-int-via-modbus-ph27)**; the unit also needs the integration function ([*Unit has integration function (PG02)*](entity-reference.md#unit-has-integration-function-pg02), `DC` models) | [PH27_Enable_IntegByBMS](references/MODBUS_REGISTERS.md#ph27) | No *Cool* / *Heat*. The unit's own integration (its room temperature logic, the INT input) still shows. |

Good to know:

* **Full control** of a unit without a display: turn on all three, then [*Allow operational requests*](entity-reference.md#allow-operational-requests).
* A request that is still on when you turn its enable on starts at once
  ([UNIT_BEHAVIOUR §4.3](references/UNIT_BEHAVIOUR.md#43-requests-deu-and-int)).
  The integration therefore checks that like a start (the gate, the brine guard,
  the season).
* Turning [*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02) off can start the unit
  ([see below](#taking-back-the-onoff-permission-can-start-the-unit)).
* The unit keeps its settings across a power cycle, so the enables stay as you
  left them ([UNIT_BEHAVIOUR §4.5](references/UNIT_BEHAVIOUR.md#45-after-a-power-cut)).
* Fan speed bands and every other setting (setpoints, selects, setup entities)
  need no enable.

### Taking back the on/off permission can start the unit

Two switches with similar names do different things:

| Switch | What it is | Register |
|---|---|---|
| [*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02) | The **permission**: may Home Assistant switch the unit on and off? | [PH02_Enable_OnOffByBMS](references/MODBUS_REGISTERS.md#ph02) |
| [*Unit on/off request*](entity-reference.md#unit-on-off-request) | The **command**: on or off. The unit follows it only while the permission is on. | [Status_OnOff_byBMS](references/MODBUS_REGISTERS.md#reg-1105) |

The unit runs unless something says *off*
([UNIT_BEHAVIOUR §4.1](references/UNIT_BEHAVIOUR.md#41-on--off) lists everything that can, with a picture in
[§4](references/UNIT_BEHAVIOUR.md#4-who-controls-it)). So this happens on a typical unit without a display:

1. The remote on/off contact is closed (the factory bridge), so it does not say *off*.
   No display or time program does either.
2. The permission is on and you switch the command off. The unit is off, and your
   command is the only thing that keeps it off.
3. You turn the **permission** off. The unit now ignores your command, nothing says
   *off* any more, and **the unit starts**, although nobody switched it on.

Without a dehumidify or integration request it then only stands by, with short pulses
of the water pump. With a request it starts to work.

The integration therefore treats step 3 like switching the unit on: it refuses it
while [*Allow operational requests*](entity-reference.md#allow-operational-requests) is off or the brine temperature guard blocks a
start. If both allow it, the permission goes off and the unit starts. To keep such a
unit off, leave the permission on and the command off.

If [*Unit status*](entity-reference.md#unit-status) names something else as what keeps the unit off (the display,
the open contact, a time program), the permission can be turned off without this check.

### Allow operational requests

> **This is the switch that makes the unit operational.** After a fresh install
> [*Allow operational requests*](entity-reference.md#allow-operational-requests) (on the **HRDS+ setup** device) is **off**.
> While it is off, Home Assistant cannot make the unit act.

| Blocked while the switch is off | Always works |
|---|---|
| Turning the unit **on** (also climate *Auto*), **dehumidify** (climate *Dry*, [*Dehumidify request*](entity-reference.md#dehumidify-request)), **integration** (climate *Cool* / *Heat*, [*Integration request (cool in summer, heat in winter)*](entity-reference.md#integration-request-cool-in-summer-heat-in-winter)) | Turning things **off** (climate *Off*, switches off), reading every sensor, and every configuration write (setpoints, selects, setup entities) |

A blocked request fails with *"Operational requests are not allowed yet. Review
the setup entities, then turn on 'Allow operational requests'."* That message
means this switch is still off.

To turn it on, open the **HRDS+ setup** device and toggle **[*Allow operational requests*](entity-reference.md#allow-operational-requests)**, or call the service (the entity ID of a unit named *HRDS+*):

```yaml
action: switch.turn_on
target:
  entity_id: switch.hrds_setup_allow_operational_requests
```

* It is the integration's own safety gate, not a register on the unit, and it
  is not tied to the setup check: you decide when you have looked at the setup
  entities. Turn it on once the setup check is `ok`. Your choice is remembered
  across restarts and reloads.
* Turning it off again does not stop a running unit; it only refuses new
  requests. To stop the unit, set the climate to *Off*: that clears both
  requests and switches the unit off (with [*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02) on).

## Probe requirements

The unit's control board exposes temperature and humidity readings, but most
probes must be **installed by the installer**; they do not come built in.

| What you need | Hardware | Notes |
|--------------|----------|-------|
| Room temperature | NTC 10 kΩ B3435 (wall or duct mount) **or** CNU2 display | For automatic cooling/heating and dehumidify gating |
| Room humidity | 0–10 V or 4–20 mA humidity transmitter **or** CNU2 display | For automatic dehumidify |

**With no display and no external probes** (the default, with *A wired CNU2
display is connected* left off) the integration sets [HA00_TH_Probe_Source](references/MODBUS_REGISTERS.md#ha00) = 0 and [PH01_Enable_OnOffByKey](references/MODBUS_REGISTERS.md#ph01) = 0
for you. The unit then responds only to explicit Modbus commands: dehumidify and
cooling work the same way (cooling has not been tried on a unit yet); only the automatic setpoint-based triggers are inactive.
Probe readings that are not wired (room temperature and humidity, the
probe-OK flags) show **unknown**, and the
climate entity shows no current temperature or humidity. That is expected, not
an error. The factory-wired water and evaporator temperatures keep working.

**With a display**, turning [*Enable on/off via display (PH01)*](entity-reference.md#enable-on-off-via-display-ph01) off only stops the
display from switching the unit off. It still raises dehumidify and cooling
requests from its own sensors. To stop those, choose setpoints that raise none, or
set [*T/H probe source (HA00)*](entity-reference.md#t-h-probe-source-ha00) to *None / external probes*; the display's room
temperature and humidity are then missing in Home Assistant too.

What each display and probe configuration does:
[UNIT_BEHAVIOUR §4.4](references/UNIT_BEHAVIOUR.md#44-room-sensors-and-setpoints).
The inputs, probe types and values of [HA00_TH_Probe_Source](references/MODBUS_REGISTERS.md#ha00):
[MODBUS_REGISTERS §5.4](references/MODBUS_REGISTERS.md#54-sensors-and-probes).

## Updating

New versions appear under **Settings → Updates**. Read the release notes before
you update: breaking changes list what to change in automations, scripts and
dashboards. Restart Home Assistant after the update.
