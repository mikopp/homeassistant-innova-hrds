# Troubleshooting

Back to the [README](../README.md).

- [Setup check needs attention](#setup-check-needs-attention)
- [Cannot reach the unit](#cannot-reach-the-unit)
- [The unit does not start](#the-unit-does-not-start)
- [A request is refused](#a-request-is-refused)
- [Entities are unavailable or unknown](#entities-are-unavailable-or-unknown)
- [Reporting issues](#reporting-issues)

For the [*Water circuit check*](entity-reference.md#water-circuit-check), see
[Water circuit and brine](water-and-brine.md#water-circuit-and-brine).

To save the unit's parameters or load them after a firmware update, see
[Parameter backup and restore](parameter-backup.md).

## Setup check needs attention

Open [*Setup check*](entity-reference.md#setup-check) on the **HRDS+ setup** device: click the row, then
*Attributes* (the device page itself cannot show them). `to_fix` lists each open
item in plain words, in the Home Assistant language, with what to do about it.
`issues` has the same items as short codes:

| Issue | Meaning and what to do |
|-------|------------------------|
| `headless_settings_pending` | Without a display, [PH01_Enable_OnOffByKey](references/MODBUS_REGISTERS.md#ph01) and [HA00_TH_Probe_Source](references/MODBUS_REGISTERS.md#ha00) must be 0. The integration writes them on the next poll; if this persists, the unit does not keep the write and the integration gives up (check the log). |
| `unit_off_by_digital_input` | The remote on/off contact (OFF/OFF terminals, [HB03_DI3_Configuration](references/MODBUS_REGISTERS.md#hb03)) is open, so the unit is forced off. Close it (the factory bridge) or set [HB03](references/MODBUS_REGISTERS.md#hb03) accordingly. |
| `unit_off_by_scheduler` / `unit_off_by_clock` | A time program or the internal clock holds the unit off. Switch off [*Time programs enabled (PH03)*](entity-reference.md#time-programs-enabled-ph03) for Modbus-only control. |
| `unit_waiting_for_first_on` | Without a display, [*Unit status*](entity-reference.md#unit-status) still reads *off by display* although [PH01_Enable_OnOffByKey](references/MODBUS_REGISTERS.md#ph01) is 0: the unit keeps a stored OFF until the first Modbus ON. Turn on [*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02) and [*Allow operational requests*](entity-reference.md#allow-operational-requests), then switch on [*Unit on/off request*](entity-reference.md#unit-on-off-request) once. |
| `unit_off_by_display` | Only with the display option ticked: the display has switched the unit off. |
| `room_temperature_probe_missing` / `room_humidity_probe_missing` | A probe input ([*T/H probe temperature input (AI2, HA02)*](entity-reference.md#t-h-probe-temperature-input-ai2-ha02) or [*T/H probe humidity input (AI3, HA03)*](entity-reference.md#t-h-probe-humidity-input-ai3-ha03)) says a probe is connected, but nothing is wired, so the unit waits for a reading. Set the input to *Unused* or wire the probe. |
| `probe_input_unrecognised` | [*T/H probe temperature input (AI2, HA02)*](entity-reference.md#t-h-probe-temperature-input-ai2-ha02) or [*T/H probe humidity input (AI3, HA03)*](entity-reference.md#t-h-probe-humidity-input-ai3-ha03) holds a code that is not a documented probe code, so the select shows unknown (the raw code is in the log). Pick an option, or ask the installer. |
| `time_programs_enabled` | [*Time programs enabled (PH03)*](entity-reference.md#time-programs-enabled-ph03) is on; the unit may switch itself off on schedule. |
| `temperature_unit_fahrenheit` | [*Temperature unit (PH05)*](entity-reference.md#temperature-unit-ph05) is °F; the integration assumes °C. |
| `water_pump_output_not_configured` | Relay K5 (external water valve and pump output) is not configured, so the unit cannot start the circulation pump. Check [HD05_DO5_Allocation](references/MODBUS_REGISTERS.md#hd05) on the installer device (12 = water valve) and the wiring. |
| `winter_dehumidify_on_brine` | Brine circuit, no brine temperature guard, but [*Winter dehumidification*](entity-reference.md#winter-dehumidification) is not *Disabled*: the coil can freeze. Set it to *Disabled*, or configure a [brine temperature guard](water-and-brine.md#brine-temperature-guard). |
| `unit_heats_on_its_own` | In winter the unit heats by itself and *Allow winter heating* is off. Accept it (turn the option on) or stop it, see [The unit heats on its own](using.md#the-unit-heats-on-its-own). |
| `unit_heats_on_its_own_on_brine` | The same on a brine circuit, where the unit pumps cold brine through the register instead of heating. Lower [*Winter setpoint minimum*](entity-reference.md#winter-setpoint-minimum) and then the winter setpoint, or switch the unit off in winter. |
| `winter_heating_without_integration` | *Allow winter heating* is on but the unit has no integration function ([PG02_EnableIntegration](references/MODBUS_REGISTERS.md#pg02) = 0), so nothing can heat. Turn the option off or enable [PG02](references/MODBUS_REGISTERS.md#pg02) on the unit. |

## Cannot reach the unit

The HRDS+ has no network connection of its own, so Home Assistant always talks to
the [Modbus gateway](setup.md#the-modbus-gateway). Check that:

* the host is the gateway's address and the port is the gateway's Modbus TCP port;
* the gateway converts to Modbus TCP and is not in a transparent mode;
* its serial settings and the Modbus slave ID match the unit;
* `RS+` and `RS−` are not swapped.

## The unit does not start

1. Is [*Setup check*](entity-reference.md#setup-check) `ok`?
2. Did Home Assistant show an error for the request? It names the reason, see
   [below](#a-request-is-refused).
3. Is a request on? Only turning on [*Unit on/off request*](entity-reference.md#unit-on-off-request) is not enough on
   a unit without a display or room probe: it then has nothing to act on, so
   the climate entity shows *Standby* with the action *Idle*. Set the climate
   to **Dry**.
4. Look at the Home Assistant log. If nothing helps, [report it](#reporting-issues).

## A request is refused

* *"Operational requests are not allowed yet …"*: turn on
  [*Allow operational requests*](entity-reference.md#allow-operational-requests) ([what it does](setup.md#allow-operational-requests)).
* The message names a Modbus enable: turn on that switch on the setup device
  ([which enable gives which function](setup.md#which-enable-gives-which-function)).
* The season or winter heating: see
  [Season and winter heating](using.md#season-and-winter-heating).
* The brine temperature: see [Brine temperature guard](water-and-brine.md#brine-temperature-guard).

## Entities are unavailable or unknown

* **Unavailable**: the last poll failed. Check the gateway and the network.
* **Unknown**: the unit has no such reading, usually because no probe or display
  is wired. That is expected, see [Probe requirements](setup.md#probe-requirements).

## Reporting issues

**Issues without the diagnostic output cannot be supported.** Whatever the
problem (a wrong value, a refused write, a unit that does not start), the
read-only diagnostic script shows what the unit reports and what the
integration would do, and without it there is nothing to go on.

It only reads (Modbus function codes 03, 04 and 43) and never writes to the
unit. It needs a copy of this repository (the Marketplace download contains only the
component) and `pymodbus`:

```
git clone https://github.com/mikopp/homeassistant-innova-hrds.git
cd homeassistant-innova-hrds
pip install 'pymodbus>=3.13.1'
python3 scripts/diagnose_hrds.py <gateway-ip> --json diag.json
```

Add `--port N` / `--unit N` if your gateway does not use port 502 / slave id 1,
and `--display` if a CNU2 display is fitted. **Attach `diag.json` to the issue.**
The file contains the gateway address in its `host` field: replace it before
posting.

Please also say which unit it is (HRDS+ 30 or 50, `R` or non-`R`, display or
headless, which probes are wired), its [*Firmware*](entity-reference.md#firmware),
the Home Assistant and integration versions,
the `issues` of [*Setup check*](entity-reference.md#setup-check), and the relevant part of the Home
Assistant log. The issue form asks for all of this.
[Open an issue](https://github.com/mikopp/homeassistant-innova-hrds/issues/new/choose).
