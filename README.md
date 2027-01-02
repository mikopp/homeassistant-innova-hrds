# hej.luft / Innova HRDS+ for Home Assistant

[![Release](https://img.shields.io/github/v/release/mikopp/homeassistant-innova-hrds)](https://github.com/mikopp/homeassistant-innova-hrds/releases)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)
[![Lint](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/lint.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/lint.yaml)
[![hassfest](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hassfest.yaml)
[![HACS](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hacs.yaml/badge.svg)](https://github.com/mikopp/homeassistant-innova-hrds/actions/workflows/hacs.yaml)
[![hacs_badge](https://img.shields.io/badge/HACS-Default-orange.svg)](https://github.com/hacs/integration)

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mikopp&repository=homeassistant-innova-hrds&category=integration)
<!-- ha-marketplace:exclude-end -->

**English** · [Deutsch](README.de.md) · [What's new](https://github.com/mikopp/homeassistant-innova-hrds/releases/latest) · [All release notes](https://github.com/mikopp/homeassistant-innova-hrds/releases)

Bring your [**hej.luft HRDS+ 30 / 50**](https://www.hejluft.at/hrds) dehumidification and cooling module,
made by [**Innova**](https://www.innova.it/en/), fully into Home Assistant.
The module sits in the supply air duct of a central home ventilation system (MVHR)
and dries and cools the air.

With this integration you can see everything it does, control it, and automate it. It
runs locally over Modbus, without any cloud.

<img src="doc/images/controls.png" width="420" alt="Controls of the HRDS+ device in Home Assistant: climate, dehumidify request, integration request, season and unit on/off">

## What it gives you

**The whole unit in Home Assistant.** One climate entity to dry, cool and heat,
live readings of temperatures, compressor, fan, water circuit and alarms, and the
unit's settings. If you want, even the installer menu with about 120 parameters.
[All entities](doc/entity-reference.md)

**Full automation.** Every reading can trigger an automation, and every control
can be used in one. Dry the air when your own humidity sensors say so, run the unit
together with your ventilation, heat pump or solar power, or get a message when an
alarm comes up. This works even if the unit has no display and no room probes.
The unit sets its fan speed itself; you can change the minimum and maximum.
[Using it in automations](doc/using.md#in-automations) ·
[Fan speed](doc/fan-and-airflow.md#fan-speed)

**Guard rails that protect the unit.**

* **You stay in charge.** After installing, Home Assistant cannot start the unit. It
  shows the readings and lets you change settings; you turn on what else it may
  control.
* **Risky requests are refused**, with the reason: for example heating on a brine
  circuit, where the unit can freeze. An optional
  [brine temperature guard](doc/water-and-brine.md#brine-temperature-guard) blocks
  a start when the brine is too cold.
* **Installer settings follow the vendor's advice.** The compressor's output can
  only be set within the limits hej.luft recommends. Values that should not be
  changed are read-only, and destructive functions such as the factory reset are
  left out. [Installer device](doc/entity-reference.md#hrds-installer)
* **Problems are explained.** A setup check and a water circuit check tell you what
  is wrong and what to do.

## What you need

* A [hej.luft HRDS+](https://www.hejluft.at/hrds) with its Modbus control board
  ([tested units and installations](doc/tested-setups.md)), or the
  [same unit from another brand](#same-unit-other-names), such as Vortice or VMC Group.
* **A Modbus gateway, which you buy separately.** The HRDS+ has no network
  connection and no Modbus TCP of its own, only a serial port (Modbus RTU over
  RS-485). The gateway connects that port to your network.
  [How it works and what to set](doc/setup.md#the-modbus-gateway)
* Home Assistant 2026.11 or newer.

You do not need to change any settings on the unit beforehand. Once it is wired to the
gateway, all setup happens in Home Assistant.

A display or room probes are optional. Without them, Home Assistant decides when
the unit runs.

## Set up

<!-- ha-marketplace:exclude-start -->
### 1. Install

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mikopp&repository=homeassistant-innova-hrds&category=integration)

Or go to **Settings → Marketplace**, search for **hej.luft HRDS+ Dehumidifier**
and select **Install**.
<!-- ha-marketplace:exclude-end -->

### 2. Add the integration

The setup form opens after the installation. You can also open it with this button,
or under **Settings → Devices & services → Add integration**:

[![Open your Home Assistant instance and start setting up the HRDS+.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=innova_hrds)

Enter the **host** (the IP address of your gateway) and choose your **model** (30
or 50). Then check two more fields:

* **A wired CNU2 display is connected**: turn it on only if you have one.
* **Water register connected to**: choose *Brine circuit* if the unit is on the
  brine of a ground-source heat pump.

The other fields can stay as they are, and you can change all of them later.
[All fields explained](doc/setup.md#fields-and-options)

When it is connected, you see your unit with its firmware:

<img src="doc/images/device-info.png" width="420" alt="Device info card: HRDS+ by hej.luft (Innova) with the firmware version">

### 3. Check the setup

Open the **HRDS+ setup** device and look at [*Setup check*](doc/entity-reference.md#setup-check). It should read
**OK**.

<img src="doc/images/setup-check.png" width="420" alt="Sensors of the HRDS+ setup device, with Setup check showing OK">

Does it say *Needs attention*? Click it and open *Attributes*: `to_fix` tells you
what to do. More help: [Setup check needs attention](doc/troubleshooting.md#setup-check-needs-attention)

### 4. Choose what Home Assistant may control

At first, Home Assistant shows the readings and can change settings, but it cannot
start anything. On the same **HRDS+ setup** device, turn
on what you want to control:

| To do this | Turn on |
|---|---|
| Switch the unit on and off | [*Enable on/off via Modbus (PH02)*](doc/entity-reference.md#enable-on-off-via-modbus-ph02) |
| Dehumidify | [*Enable dehumidify (DEU) via Modbus (PH28)*](doc/entity-reference.md#enable-dehumidify-deu-via-modbus-ph28) |
| Cool in summer, heat in winter | [*Enable integration (INT) via Modbus (PH27)*](doc/entity-reference.md#enable-integration-int-via-modbus-ph27) |

Then turn on [*Allow operational requests*](doc/entity-reference.md#allow-operational-requests). It is the main safety switch: while
it is off, Home Assistant cannot start anything.

<img src="doc/images/modbus-enables.png" width="420" alt="Controls of the HRDS+ setup device with Allow operational requests and the three Modbus enables turned on">

[What each switch does in detail](doc/setup.md#what-home-assistant-may-control)

### 5. First run

Set the climate entity on the **HRDS+** device to **Dry**. [*Unit status*](doc/entity-reference.md#unit-status) changes to
*On*, and the unit starts its water circuit, fan and compressor one after the
other. In winter this works only if [*Winter dehumidification*](doc/entity-reference.md#winter-dehumidification) allows it; it
is disabled from the factory.

Nothing happens? See [The unit does not start](doc/troubleshooting.md#the-unit-does-not-start).

## Everyday use

| Climate mode | What it does |
|---|---|
| **Dry** | Dries the air; it leaves slightly below room temperature, colder with cold brine |
| **Cool** | Dries and cools the air (summer) |
| **Heat** | Warms the air with water from your heating circuit (winter, never on brine). Home Assistant requests it only if you allow it |
| **Auto** | The unit decides by itself (only with a display or room probe) |
| **Standby** | On, waiting for a request |
| **Off** | Off |

With a display or room probe, the unit can also **heat by itself** in winter, even if
you did not allow it in Home Assistant: [the unit heats on its own](doc/using.md#the-unit-heats-on-its-own)

Without a display, set [*Season*](doc/entity-reference.md#season) to summer or winter to match the time of year.
Without a display or room probe, the unit runs for as long as **Dry** or **Cool**
is on, so let an automation or a hygrostat switch it on and off.

## More about the integration

| I want to… | Read |
|---|---|
| understand the modes, heating and target values | [Using the integration](doc/using.md) |
| know what a form field or setup switch does | [Setup in detail](doc/setup.md) |
| fix a problem or report one | [Troubleshooting](doc/troubleshooting.md) |
| save the unit's parameters and restore them after a firmware update | [Parameter backup and restore](doc/parameter-backup.md) |
| run the unit on brine, or protect it from cold water | [Water circuit and brine](doc/water-and-brine.md) |
| know what you can change about the fan, or read the airflow | [Fan and airflow](doc/fan-and-airflow.md) |
| look up an entity | [Entity reference](doc/entity-reference.md) |
| see which units and installations work | [Tested units and installations](doc/tested-setups.md) |
| see what changed | [Changelog](CHANGELOG.md) |
| know why it is built this way | [Design decisions](doc/adr/README.md) |

## Release 0.10.3

Developed and tested on one **HRDS+ 30 with recirculation**, without a display or
probes, on the brine circuit of a ground-source heat pump.

Not yet tested on real hardware: the HRDS+ 50, units without recirculation, units
with a display or probes, cooling on request and heating. If you
have one of these, [your report](https://github.com/mikopp/homeassistant-innova-hrds/issues/new?template=hardware_report.yml) helps a lot.

Version 1.0 follows when a full automation together with the home ventilation has
proven itself, planned for summer 2027 ([open items](plans/todo.md)).

> [!WARNING]
> Use at your own risk. Some settings change how the unit works at installer
> level. Only change what you understand.

## Reporting issues

Please [open an issue](https://github.com/mikopp/homeassistant-innova-hrds/issues/new/choose)
and attach the diagnostic output. [How to create it](doc/troubleshooting.md#reporting-issues)

Please also report it if your **HRDS+ behaves differently** from what is described here,
even if nothing is broken. Units can differ in firmware and settings.

## Knowledge about the unit itself

The pages above are about the integration. Everything known about the **HRDS+
itself** is collected in [`doc/references/`](doc/references/README.md). It is useful even
without Home Assistant, for example when you plan the installation, talk to your
installer or wonder why the unit does something.

| You want to know… | Look here |
|---|---|
| how the unit behaves: start and stop, summer and winter, fan, compressor, water, alarms, and what was tested on a real unit | [Unit behaviour](doc/references/UNIT_BEHAVIOUR.md) |
| the airflow, cooling capacity and power draw | [Technical data](doc/references/README.md#technical-data-airflow-capacity-power) |
| which parameter values hej.luft intends, and how to load them after a firmware update | [Vendor parameters](doc/references/VENDOR_PARAMETERS.md) |
| what a Modbus register such as [PH02_Enable_OnOffByBMS](doc/references/MODBUS_REGISTERS.md#ph02) means, also by its parameter code | [Modbus registers](doc/references/MODBUS_REGISTERS.md) |
| what the manufacturer says: handbooks, hydraulic plans and Modbus manual (PDF, in German) | [Source documents](doc/references/README.md#source-documents) |

The manuals are © hej.luft / INNOVA S.r.l.

## Same unit, other names

[**Innova**](https://www.innova.it/en/) (INNOVA S.r.l., Italy) makes the unit. Other companies
sell it too, in the same or a slightly different form, for example with another
compressor or display:

| Brand | Product | With this integration |
|---|---|---|
| **hej.luft** | [HRDS+ 30](https://www.hejluft.at/hrds) | **Tested** |
| **hej.luft** | [HRDS+ 50](https://www.hejluft.at/hrds) | Not tested yet, but should work |
| **Vortice** | [HRDS 30 DC, 30 R DC, 50 DC, 50 R DC](https://www.vortice.it/it/vmc_recupero_calore/moduli-aggiuntivi-da-condotto/per-deumidificazione) | Not tested yet |
| **VMC Group** | [MDR K, MDR K R](https://www.vmcgroup.it/prodotti-deumidificatori/mdr-k) | Not tested yet |
| **Geatherm** | [GEA INDEU](https://www.geatherm.it/vmc-deumidificazione/deumidificatore-vmc/) (matches by its data) | Not tested yet |
| **Cappellotto** | probably [Air Fresh I-S](https://www.cappellottosrl.com/prodotti/trattamento-aria/sistemi-di-ventilazione-residenziale/air-fresh-i-s/) | Not tested yet |

The **HRDS+ 50** should work because it differs from the HRDS+ 30 only in its size and
a few settings. For the other brands it is open: the integration connects only if it
recognises the unit's controller, and it changes nothing on a unit it does not
recognise. [What is known about each](doc/tested-setups.md#the-same-unit-under-other-names)

### Do you have one of these? Please tell us!

Try the integration and **[send a hardware report](https://github.com/mikopp/homeassistant-innova-hrds/issues/new?template=hardware_report.yml)**,
whether it works or not. The form asks for the diagnostic output
([how to create it](doc/troubleshooting.md#reporting-issues)). Every report helps the
next owner of the same unit.

## Thank you

* **Murphy08** from hej.luft, for patiently answering questions about the HRDS+ in
  the [energiesparhaus.at forum](https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636)
  and via email. Much of what this project knows about the unit comes from those answers.
* **[hstrohmaier](https://github.com/hstrohmaier)**, whose
  [`ha_comfoconnectpro`](https://github.com/hstrohmaier/ha_comfoconnectpro) was
  used as the skeleton for this integration.
