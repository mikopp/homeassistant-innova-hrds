# Changelog

All notable changes to this project are documented here, newest first.

Pull requests add their entries under `## Unreleased` and never set a version;
`scripts/release.py` turns it into the release heading, and the release notes
are cut from it (ADR-0032, style in `.claude/rules/changelog.md`). Subsections,
in this order, empty ones left out: `### ⚠️ Breaking changes`,
`### ✨ Highlights`, `### 🛠️ Fixes and other changes`, `### 📚 Documentation`,
`### 🧪 Tests and CI`. Sections before 0.9.4 use the older free-form style.

## Unreleased

### ⚠️ Breaking changes

- **Three test mode sensors are gone from the installer device:** *PT02 Supply fan speed in test mode*, *PT03 Return fan speed in test mode* and *PT04 External damper in test mode*. They only matter to a technician who runs the unit's test mode, and were off by default. *PT01 Test mode enabled* stays.
  - If a dashboard shows one of them, remove it there.

### ✨ Highlights

- **New: Home Assistant can set the evaporator temperature to suit each request.** One value for drying, a higher one for cooling. It is off until you turn it on on the setup device ([how it works](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/using.md#evaporator-temperature-per-request), [#101](https://github.com/mikopp/homeassistant-innova-hrds/issues/101)).

### 🛠️ Fixes and other changes

- **The water circuit check now also warns at other evaporator settings.** It judges a too warm evaporator at any setpoint from 5 to 10 °C, not only at 6 °C ([#101](https://github.com/mikopp/homeassistant-innova-hrds/issues/101)).
- **The integration is easier to find in the Marketplace.** It now shows up when you filter by the connection type *Modbus*.
- ***Cool* no longer runs without the compressor unnoticed.** With both [*Enable dehumidify (DEU) via Modbus (PH28)*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#enable-dehumidify-deu-via-modbus-ph28) and [*Force dehumidify when cooling*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#force-dehumidify-when-cooling) off, it is now refused, and the message says which switch to turn on ([#150](https://github.com/mikopp/homeassistant-innova-hrds/issues/150)).
- **The brine temperature guard no longer accepts a sensor that reads `nan`.** Such a reading, for example from a template whose source failed, now blocks a start like any other missing temperature ([#152](https://github.com/mikopp/homeassistant-innova-hrds/issues/152)).
- **Heating water is no longer reported as too warm.** [*Water circuit check*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#water-circuit-check) compares the water with the summer limits only in summer ([#153](https://github.com/mikopp/homeassistant-innova-hrds/issues/153)).
- **Clearing the brine temperature sensor in the options now also removes its guard entity.** It used to stay behind without a value ([#154](https://github.com/mikopp/homeassistant-innova-hrds/issues/154)).
- **The source of a dehumidify request is now also shown when the unit's `DEU` or `INT` input is switched off.** The attribute `sources` of [*Dehumidify request active*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#dehumidify-request-active) stayed unknown on such a unit ([#173](https://github.com/mikopp/homeassistant-innova-hrds/issues/173)).
- **The fan potentiometer offset now sets the value you enter.** The number *PM88 Fan potentiometer offset* on the installer device wrote a hundredth of it: 5 % became 0.05 % ([#130](https://github.com/mikopp/homeassistant-innova-hrds/issues/130)).
  - If you have set it, check the value after updating. It now shows what the unit really uses.
- **Taking back Home Assistant's permission to switch the unit no longer starts it unchecked.** This concerns a unit you switched off with [*Unit on/off request*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#unit-on-off-request), with no display and the remote on/off contact closed. If you then turned off the permission, [*Enable on/off via Modbus (PH02)*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#enable-on-off-via-modbus-ph02), the unit ignored your *off* and started. This is now checked like switching the unit on ([why it happens](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/setup.md#taking-back-the-onoff-permission-can-start-the-unit), [#169](https://github.com/mikopp/homeassistant-innova-hrds/issues/169)).
- **The description of a setup switch in Home Assistant is now the one in the documentation.** The attribute `hint` of the Modbus enables and the evaporator settings says what the entity does, when to turn it on, and the full name of its register in the Modbus manual. Dashboards that show the attribute show the new text.
- **Eleven settings on the installer device have clearer names.** For example, *PE28 Compressor step 1 speed* is now *PE28 Compressor start speed*, and *PA05 Probe alarm relay* is now *PA05 Probe alarm signal*, because it sets how serious the alarm is. This only concerns the optional [installer device](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#hrds-installer), which is off by default.
  - Nothing to do: existing entities keep their entity IDs, history, automations and the names you gave them. Only an installer device turned on for the first time gets entity IDs made from the new names.

### 📚 Documentation

- **Every page now names a Modbus register by its full name,** linked to its row in the [register reference](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md), for example [PH02_Enable_OnOffByBMS](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#ph02) instead of only its code or address. The permission for on/off over Modbus and the on/off request itself can no longer be confused.
- **The [register reference](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md) now explains what most settings do,** not only what they are called, for example what each value of an alarm signal setting means.
- **Slow reading with a Waveshare gateway has a simple fix.** [The setup page](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/setup.md#the-modbus-gateway) says which gateway function to turn off.
- **A button in the README opens the setup form.** It takes you straight to it in your own Home Assistant once the integration is installed.
- **You can now [request a feature](https://github.com/mikopp/homeassistant-innova-hrds/issues/new/choose) with its own form.** Every issue now also has a type: Bug, Feature or Task.
- **The release notes are now one click away.** The top of the README, which the Marketplace also shows, links to what is new in the latest version and to the notes of all versions.

### 🧪 Tests and CI

- **The wiring check compares register names in all documents.** It fails on a wrong or unlinked name, on an address in its place, and when a description in Home Assistant differs from the entity reference.
- **Three checks that could miss a mistake now find it.** They cover every platform of the integration, every command that proves a design decision, and every kind of Modbus write.
- **Coding agents load only the rules of a design decision.** The background of each ADR is now in `doc/adr/accepted/` and read on demand; the ADR check also fails when a decision does not load for the code it is about.
- **The tests check what the unit and the user see, not how the code stores it.** The simulated unit now follows the handbook and the logged runs for alarm AL03, cooling without a dehumidify request, cold summer water and a cold room; one test had confirmed the opposite of what a real unit did. New tests cover the brine guard's readings, winter operation on brine and the setup check.
- **The code that talks to the unit is split into modules by topic.** Reading, writing, guards and checks each have their own file, and a check keeps the list of files for coding agents correct. Nothing changes in Home Assistant, except that debug log lines now name the module, for example `custom_components.innova_hrds.hub_polling`.

---

## 0.10.3 (2027-01-01): Parameter backup, and only what the HRDS+ uses

### ⚠️ Breaking changes

- **The installer device now holds only parameters the HRDS+ uses.** About half of its entities are gone, for example those for a return fan, a heat exchanger or an expansion board: hej.luft asked not to offer them. The backup and restore programs still cover them ([full list](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS_UNUSED.md)).
  - If an automation, script or dashboard uses one of them, remove it there.
- **The *Air quality* sensor is gone.** hej.luft: an air quality probe is only meant for units with an extract fan, and the HRDS+ has none, so the sensor could only show unknown.
  - If a dashboard shows it, remove it there.
- **The *Supply air temperature* sensor is gone.** It was no supply air sensor: the register belongs to a probe on the compressor that the HRDS+ does not have, so it could only show unknown ([#138](https://github.com/mikopp/homeassistant-innova-hrds/issues/138)).
  - If an automation or dashboard uses it, remove it there. To measure the supply air, use a sensor of your own in the duct.
- **The *Exhaust air temperature* sensor is gone too.** The HRDS+ has no such probe either, so it could only show unknown ([#138](https://github.com/mikopp/homeassistant-innova-hrds/issues/138)).
  - If an automation or dashboard uses it, remove it there.
- **The *Outdoor temperature* sensor and the switch *Enable free cooling/heating* are gone.** They belong to a function that opens an air bypass by the outdoor temperature, and the HRDS+ has no such bypass. The setup check no longer asks you to switch it off either ([#138](https://github.com/mikopp/homeassistant-innova-hrds/issues/138)).
  - If an automation or dashboard uses one of them, remove it there. On the unit there is nothing to change. Cooling with cold water and no compressor is not affected.
- **The *Machine type* sensor is gone from the setup device.** It reads *supply fan only* on every HRDS+, with or without recirculation, so it told you nothing about your unit. Whether yours has recirculation shows in [*Recirculation damper*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#recirculation-damper).
  - If an automation or dashboard uses it, remove it there.
- **Two sensors moved from the setup device to the installer device:** *Supply fan output allocation (HC04)* and *Recirculation damper relay allocation (HD01)*. They describe the unit's internal wiring, which a normal setup does not need.
  - If you use them, turn on the [installer device](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#hrds-installer) and choose the new entities, `HC04 …` and `HD01 …`.
- **The input and output sensors on the installer device (HA, HB, HC and HD) now show text instead of a code number,** for example *Recirculation damper, normally open* instead of 10.
  - If an automation compares one of them with a number, change it to the text value.

### ✨ Highlights

- **New: back up and restore the unit's parameters over Modbus, for example around a firmware update.** A small program, separate from the integration; writing values back is so far tested only against a simulated unit ([how to use it](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/parameter-backup.md)).
- **New: change a few parameters in one go, for example a list of values from hej.luft.** A second small program loads them from a file, accepts only plain settings, and saves the old values first ([how to use it](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/parameter-backup.md#load-a-few-values)).

### 🛠️ Fixes and other changes

- **The climate card offers only summer target temperatures the unit accepts.** The unit limits the target to its own minimum and maximum (PH07 and PH08), so a value outside them had no effect; winter already worked this way.
- **You can now change these limits on the HRDS+ device itself,** without the installer device: minimum and maximum of the summer and winter setpoint are in its *Configuration* section, for units with a display or a room temperature probe ([setting targets](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/using.md#setting-target-humidity-and-target-temperature)).
- **Three numbers on the installer device no longer offer a value that does not exist.** The reset types PA49, PA51 and PA53 now take only 0 (automatic) or 1 (manual) ([#134](https://github.com/mikopp/homeassistant-innova-hrds/issues/134)).
- **The evaporator dead band PU12 on the installer device now goes up to 10 °C instead of 18.** The 18 in the manuals is a °F value ([#139](https://github.com/mikopp/homeassistant-innova-hrds/issues/139)).
- **The test mode values PT02, PT03 and PT04 on the installer device are now read as whole percent,** as hej.luft's files show them; not confirmed on a unit yet ([#140](https://github.com/mikopp/homeassistant-innova-hrds/issues/140)).
- **The diagnostic script for issue reports is now `scripts/diagnose_hrds.py`.** Run it from there when you [report a problem](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/troubleshooting.md#reporting-issues).
- **You can now see where a dehumidify request comes from.** [*Dehumidify request active*](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/entity-reference.md#dehumidify-request-active) has a new attribute `sources`: Modbus, the `DEU` contact, an integration request, or the unit's own display or room probe ([#99](https://github.com/mikopp/homeassistant-innova-hrds/issues/99), [using it](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/using.md#where-a-dehumidify-request-comes-from)).

### 📚 Documentation

- **The unit behaviour reference is rebuilt and has diagrams.** [It explains](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/UNIT_BEHAVIOUR.md) each operating mode, start and stop, limits and quirks of the HRDS+; test results and sources are on [their own page](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/UNIT_EVIDENCE.md).
- **The guide explains when the unit's VMC contact opens,** for those who switch their ventilation unit or heat pump with it ([VMC contact](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/fan-and-airflow.md#the-vmc-contact-for-the-mvhr), [#93](https://github.com/mikopp/homeassistant-innova-hrds/issues/93)).
- **Registers the HRDS+ does not use are on their own page,** [with the reason for each](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS_UNUSED.md).
- **The register reference shows hej.luft's range for the HRDS+ where there is one.** The other ranges have a footnote: they are the controller's, so a value Home Assistant accepts there can still be wrong for your unit ([ranges](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#range-controller)).
- **Answers from hej.luft are included:** the analog outputs AO2 and AO3 cannot be set over Modbus ([#106](https://github.com/mikopp/homeassistant-innova-hrds/issues/106)), and winter dehumidifying without water does not work on the HRDS+.
- **The guide now says what to do when the supply air gets too cold while dehumidifying.** This can happen with cold brine or a high water flow: throttle the flow first, then raise the airflow ([#121](https://github.com/mikopp/homeassistant-innova-hrds/issues/121)).
- **The installer device is now described by section,** as in the unit's menus and the register reference: which parameters each section holds and which you can change.
- **The register reference has the right lower limit for the summer setpoint,** −15 °C instead of 15 °C, and the right upper limit, 70 °C instead of 158 ([#130](https://github.com/mikopp/homeassistant-innova-hrds/issues/130)).
- **The register reference is more complete.** It lists what each code of an input or output means ([inputs](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#82-analog-inputs-ha), [analog outputs](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#84-analog-outputs-hc), [relays](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#85-digital-outputs-hd)), and scale and range are filled in for the hour counters, the output percentages and the room temperature limit for dehumidifying ([PU13, PU14](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/references/MODBUS_REGISTERS.md#75-dehumidification-pu)).

### 🧪 Tests and CI

- **The checks on every pull request now compare each place that names a Modbus register with the register reference:** address, code, access, scale, range, values, installer names and sections, and every link. The integration, the diagnostic script and the backup program now share one register table (`registers.py`), and entity names are only in the translations.
- The simulated unit resets the right alarm for each reset register.
- **A test that failed at random under load is fixed.** The test clock now fires due timers in order instead of all at once.

---

## 0.10.1 (2026-12-27): New README and user guide

### 🛠️ Fixes and other changes

- **The integration itself works exactly as in 0.10.0.** This release brings a new README and user guide, so there is nothing to do after updating.

### 📚 Documentation

- **The README now starts with what the integration gives you, then a short setup guide with screenshots.** The details moved to their own pages: [setup](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/setup.md), [using it](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/using.md), [water circuit and brine](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/water-and-brine.md), [fan and airflow](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/fan-and-airflow.md) and [troubleshooting](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/troubleshooting.md). The German README covers the same steps.
- **It is now clear that the HRDS+ needs a Modbus gateway.** The unit itself has no Modbus TCP, only a serial port; [the setup page](https://github.com/mikopp/homeassistant-innova-hrds/blob/main/doc/setup.md#the-modbus-gateway) says what to choose and set.
- **Installing is described for Home Assistant's built-in Marketplace.** It replaces HACS since Home Assistant 2026.11.
- **The README lists the other names the unit is sold under.** The same unit is also sold by Vortice, VMC Group and others. If you own one, or an HRDS+ 50, please [send a hardware report](https://github.com/mikopp/homeassistant-innova-hrds/issues/new?template=hardware_report.yml).
- **The encoding of the unit's clock is documented.** Registers 1101/1102 count seconds since 2000-01-01.

### 🧪 Tests and CI

- **Plan files now have rules that CI checks.** A plan holds open work only, shrinks as steps finish and is deleted when done; new `tests/plans_check.py` and `/new-plan` skill (ADR-0038).

---

## 0.10.0 (2026-12-25): Evaporator check and vendor limits for the compressor

### ⚠️ Breaking changes

- **The installer numbers *PE27 Compressor max speed* and *PE28 Compressor step 1 speed* are now read-only sensors.** They are fixed values chosen for the compressor, and the vendor asks to allow no changes ([#103](https://github.com/mikopp/homeassistant-innova-hrds/issues/103)).
  - This concerns only setups with the optional installer device. The old `number` entities are removed at the first start; update automations, scripts and dashboards that use them to the new `sensor` entities.

### ✨ Highlights

- **The [*Water circuit check*](doc/entity-reference.md#water-circuit-check) now reports an evaporator that stays too warm while dehumidifying.** The new issue `evaporator_above_target` points to a possible cause before an alarm: the water flow may be too low, the water too warm, or the airflow too high for the unit. It only reports and changes nothing on the unit ([#110](https://github.com/mikopp/homeassistant-innova-hrds/issues/110)).

### 🛠️ Fixes and other changes

- **The installer number *PE32 Maximum time below step 1* is now shown in minutes instead of seconds.** The unit has always counted it in minutes; the value itself does not change, so a unit that showed 90 s now shows 90 min ([#81](https://github.com/mikopp/homeassistant-innova-hrds/issues/81)).
- **Ready for Home Assistant 2026.12.** On 2026.12 the integration logged deprecation warnings about device information at every setup, for something that stops working in 2027.12. It no longer does, and still works with 2026.11 ([#79](https://github.com/mikopp/homeassistant-innova-hrds/issues/79)).
- **The installer numbers for the compressor's maximum output keep to the vendor's limits.** *PE07* and *PE22* accept 46 to 69.5 %. Before, a value beyond the compressor's design limit (69.5 %, 80 rps) could be set. A value outside the range that the unit already holds is still shown and not changed ([#83](https://github.com/mikopp/homeassistant-innova-hrds/issues/83)).
- **The installer numbers for the compressor's minimum output keep to the vendor's range.** *PE06* and *PE21* accept 20 to 40 %. Below 20 % the compressor's oil supply is at risk ([#103](https://github.com/mikopp/homeassistant-innova-hrds/issues/103)).
- **The installer number *Pr05 Cross-flow bypass cycle time* is now shown in minutes instead of seconds.** The handbook gives it in minutes; the value itself does not change ([#82](https://github.com/mikopp/homeassistant-innova-hrds/issues/82)).
- **The installer number *PE16 Condenser valve switch time* now shows the right time.** It counts tenths of a second, so a unit that showed 10 s now shows 1.0 s; the unit's setting does not change. The HRDS+ does not use this parameter, so on new installations the entity is disabled by default ([#102](https://github.com/mikopp/homeassistant-innova-hrds/issues/102)).
- **The installer number *PE31 Minimum time at step 2* is disabled by default on new installations.** The vendor says the HRDS+ does not use the compressor's step 2; existing entities stay as they are ([#103](https://github.com/mikopp/homeassistant-innova-hrds/issues/103)).

### 📚 Documentation

- **What [*Enable on/off via display (PH01)*](doc/entity-reference.md#enable-on-off-via-display-ph01) does not do is now described.** With a display fitted, turning it off does not stop the display's own dehumidify and cooling requests; the README says what does ([#99](https://github.com/mikopp/homeassistant-innova-hrds/issues/99)).
- **Three open questions about the unit are settled.** The winter setpoint ships at 14 °C ([#114](https://github.com/mikopp/homeassistant-innova-hrds/issues/114)), the recommended water flow is not a limit when the air is also to be cooled ([#115](https://github.com/mikopp/homeassistant-innova-hrds/issues/115)), and units can be upgraded to firmware 9.3, but as far as we know none shipped with it from the factory ([#97](https://github.com/mikopp/homeassistant-innova-hrds/issues/97)).
- **The technical handbook and the hydraulic plans are the December 2026 editions.** New in them: the brine and heating circuit variants must keep the unit's own minimum water flow too, not only the heat pump's ([#107](https://github.com/mikopp/homeassistant-innova-hrds/issues/107)).
- **The unit documentation no longer carries untested forum reports about the HRDS+ 50.** What it says about the HRDS+ 50 comes from the handbook, hej.luft's files and the vendor ([#88](https://github.com/mikopp/homeassistant-innova-hrds/issues/88)).
- **The unit documentation has more of what the vendor confirms.** Water temperature and flow, what too little water or air does, measured power draw and supply-air temperatures, hydraulic advice, the `VMC` contact, what stops a display's requests, and what cools the inverter ([#108](https://github.com/mikopp/homeassistant-innova-hrds/issues/108)).
- **The compressor's speed limits are documented.** The [unit behaviour reference](doc/references/UNIT_BEHAVIOUR.md#63-compressor) has the vendor's table of output, speed and the parameters behind them.

### 🧪 Tests and CI

- **The e2e restarts stop Home Assistant through its own `homeassistant.stop` service instead of `docker stop`.** On `docker stop` the image's s6 tear-down could send SIGTERM twice; Home Assistant drops its handler after the first, so the second killed it before it wrote its registries, and `test_setup_survives_restart` failed with missing entities (nightly run of 2026-12-04). A restart that does not exit cleanly now fails at once with the container's exit code.
- **A bug in a released version now gets a GitHub issue, closed by the PR that fixes it and linked from the release notes.** The changelog check refuses a bare `#N` in Unreleased, since GitHub links it in the release notes but not in `CHANGELOG.md`.
- **The in-process tests install the dependency versions Home Assistant ships.** Its `package_constraints.txt` now applies to the test install; without it, pip picked `habluetooth` 10.0.1 instead of 7.2.1 and every test failed in setup.
- **The changelog check refuses an entry or a subsection heading in the intro, and the ADR check works in a checkout under `.claude/`.** An entry pasted into the intro passed the first; the second reported false failures in a git worktree there.

---

## 0.9.7 (2026-11-13): Home Assistant 2026.11 and firmware sensor

### ⚠️ Breaking changes

- **Home Assistant 2026.11 or newer is now required.** The climate entity uses the native temperature attributes that Home Assistant introduced in 2026.11; the old ones are deprecated and will be removed in 2027.11 (#74).
  - Update Home Assistant to 2026.11 before updating the integration.

### ✨ Highlights

- **New diagnostic sensor [*Firmware*](doc/entity-reference.md#firmware).** It shows the firmware revision the unit's controller reports (for example `V01.00.09.02`), so reports can name the firmware: several firmware versions of the HRDS+ are in use. After a firmware update, reload the integration.

### 🛠️ Fixes and other changes

- **The installer number *PU11 Evaporator temperature setpoint* is limited to 5 to 12 °C.** That is the vendor's safe range, so the compressor is not brought into unpleasant operating conditions; the controller itself accepts 0 to 68 °C.
- **The integration is named *hej.luft HRDS+ Dehumidifier*.** The device shows manufacturer *hej.luft (Innova)* and model *HRDS+*. Entity IDs and the configuration do not change.

### 📚 Documentation

- **The unit is described as the hej.luft HRDS+, made by INNOVA S.r.l.** README, German README and references name only the HRDS+; the DEH+ installation manual is removed from `doc/references/`, and the facts that rested on it are backed by the hardware tests.
- **Reference manuals updated to the vendor's current editions.** Technical handbook Sept. 2026 (with its text copy), user handbook Aug. 2026, the new hydraulic plans (Aug. 2026), Innova's declaration of conformity, and the HRD+ handbook and Modbus manual as background. Changed figures folded in: maximum electrical power 800 / 1110 W (recirculation fan 90 / 150 W), page citations, AL29 as outdoor probe fault, the commissioning check of the evaporator temperature, hydraulic variant 6b, and the firmware versions in the field.
- **Firmware updates and hej.luft's parameter values.** The parameter reference explains what to do after a firmware update: every parameter is reset, and hej.luft's parameter files turn off [*Enable on/off via Modbus (PH02)*](doc/entity-reference.md#enable-on-off-via-modbus-ph02). The registers do not change between firmware versions.
  - hej.luft's parameter files for the HRDS+ 30 and 50 (with and without display, firmware 9.2 and 9.3 / 9.4) are in `doc/references/parameter-files/`; [`VENDOR_PARAMETERS.md`](doc/references/VENDOR_PARAMETERS.md) lists the values hej.luft intends per firmware and size and how to load them.
  - The unit references describe what firmware 9.3 changes (the recirculation damper waits for the water valve) and how to get most of it on 9.2 (Pb01 = 0), and list firmware versions, part numbers, type plate data, who builds and sells the unit and the brine variant's check valves.
- **The same unit under other names.** Who builds and sells the unit (Sinergia, an Innova subsidiary; Innova; hej.luft as the first under the Innova name), and the Italian sellers Vortice (HRDS), VMC Group (MDR K), Cappellotto and Geatherm, listed as not tested, with how the Vortice and VMC Group units differ from the HRDS+, in [Tested units and installations](doc/tested-setups.md#the-same-unit-under-other-names). Their manuals are in `doc/references/`.
- **Open vendor questions recorded** in `plans/todo.md`: firmware revisions, the PE24–PE26 scale, the product code of other variants, and defaults per firmware.

### 🧪 Tests and CI

- **The in-process tests run on Home Assistant 2026.11.1.** They moved from `pytest-homeassistant-custom-component` (no release for 2026.11) to Home Assistant's own `pytest-homeassistant`, whose version number is the Home Assistant release; `pytest-timeout` and `pytest-cov` are now listed explicitly, and the e2e image is 2026.11.1 (#74).
- **The release workflow's HACS check no longer ignores `brands`.** The integration ships its own `brand/icon.png`, so the check passes without the exception, as `hacs.yaml` already does.

---

## 0.9.6 (2026-11-04): Default listing and documentation

### ✨ Highlights

- **The integration is in HACS' default list.** Install is *search, Download, restart*; the custom-repository and copy-by-hand steps are gone, and so are their links in the German table of contents.

### 🛠️ Fixes and other changes

- **The integration now names its categories.** Home Assistant and HACS list it under *Climate: air purifiers and humidifiers* and *Climate: fans and ventilation*, and HACS no longer warns about missing categories.
- **The request switches are named as requests.** *Unit on/off (Modbus)* is now [*Unit on/off request*](doc/entity-reference.md#unit-on-off-request), *Dehumidify (Modbus)* is [*Dehumidify request*](doc/entity-reference.md#dehumidify-request) and the sensor *Dehumidify requested* is [*Dehumidify request active*](doc/entity-reference.md#dehumidify-request-active) (German: *Gerät Ein/Aus-Anforderung*, *Entfeuchtungsanforderung*, *Entfeuchtungsanforderung aktiv*). They ask the unit for something it may delay or refuse; the sensor shows the request from any source. Entity IDs of existing installations do not change; new installations get IDs from the new names.

### 📚 Documentation

- **The README says how to update through HACS:** read the release notes there, select *Update*, restart.
- **Tested setups and the open hardware questions are up to date.** A full dehumidify cycle, the season switch, a power cycle, the compressor's timers and a lost brine flow are recorded as seen on the reference unit; `plans/todo.md` keeps only what is still open, sorted by topic.
- **The register reference is complete, and every document links to it.** All registers of the manufacturer's list are in `MODBUS_REGISTERS.md`, each row with an anchor. Parameter codes (PH02), short names and addresses (1105) link to their row wherever they appear, and the reference says how to write them. The READMEs, references, ADRs, plans and test notes were checked against each other: the airflow and alarm sensor counts, entity names, a broken release-notice and winter-table layout and duplicated register rows are fixed.
- **The entity reference reads like a Home Assistant integration page.** Entities are listed per device and platform by the name Home Assistant shows, each with a one-line description, its Modbus register and the units it applies to. Configuration entities are marked, diagnostic entities have their own section, and the other documents name entities the same way and link to their entry.
- **The README is shorter and easier to read.** Unit and Modbus detail (operating modes, the passive cold-water path, winter heating, fan bands) is left to the unit behaviour reference; the setup check and the first-use checklist are one list; the climate's *Heating* conditions moved to the entity reference. The German summary follows.
- **The fan reference lists the fan-speed sources.** The unit behaviour reference names the handbook's inputs for the fan speed (display, 0–10 V, and room temperature during integration) and why a unit without display or probes stays at the band minimum. The fan test plan drops the tests that cannot work; the README and the entity reference no longer say the fan cannot be changed: the band raises it, and a 0–10 V signal sets it freely.
- **The Modbus register reference follows the unit's own menus.** Setup and operation come first, then maintenance, installer and manufacturer settings, each grouped by topic as in the handbook's parameter list. A table explains the code groups (`PF`, `PE`, `HA`, …) and the menu levels, and an address map shows where each range lives. Anchors and links are unchanged.

---

## 0.9.5 (2026-10-23): Read-only fan, recirculation from damper and fan

### ⚠️ Breaking changes

- **The fan is no longer a fan entity; sensors show it instead.** Modbus can neither switch the unit's fan nor set its speed: the unit runs it with every request and ignores written speeds. So `fan.hrds_supply_fan` and the climate fan mode are gone, *Manual fan speed* is a sensor, and the new *Supply fan running* is on while the fan runs or runs on.
  * Remove `fan.*` service calls, `climate.set_fan_mode` and `number.set_value` on the manual fan speed from automations and scripts; they now fail.
  * Use *Supply fan running* for on/off and *Supply fan output* for the speed instead of the fan entity's state and attributes.
  * To run the fan faster, raise *Fan min speed (dehumidify)* or *(cooling)*. Lowering it does not slow a running fan.

  | Old | New |
  |-----|-----|
  | `fan.hrds_supply_fan` (state) | `binary_sensor.hrds_supply_fan_running` |
  | `fan.hrds_supply_fan` (`percentage`) | `sensor.hrds_supply_fan_output` |
  | `fan.hrds_supply_fan` (`commanded_percent`) | `sensor.hrds_manual_fan_speed` |
  | `number.hrds_manual_fan_speed` | `sensor.hrds_manual_fan_speed` |

  Update automations, scripts and dashboards.

### 🛠️ Fixes and other changes

- **The installer parameter Pb08 (anti-stagnation wait) now shows minutes, not hours.**
  The handbook gives minutes; on a real unit the valve and pump open for about a minute every hour while the unit is on.
- **Recirculation active now shows when the unit recirculates.** It is on while the damper is open and the fan runs; before, it read a register that stayed off. That register is now its own diagnostic sensor, *Fan integration request*, in percent.
- **Supply fan speed shows unknown when the unit cannot measure it.** It needs an input allocated to the fan tachometer; without one the unit reports 0 rpm with the fan running.
- **The room probe OK sensors show unknown when no room probe is set up.** They used to say OK for a probe that is not there.

### 📚 Documentation

- **Why the fan speed cannot be set over Modbus, and what works instead:** PM20 (1614) is the display's setpoint and no register takes a fan-speed request from the BMS (T23). The band clamps the unit's own manual request: a raised PF28 raised a running fan, a lowered one did not (`UNIT_BEHAVIOUR.md` §9.1, T24–T26). Test plan: `plans/fan-speed-tests.md`.
- **A fan speed written to PM20 is never taken:** inside the band the unit acknowledges it and keeps its own value, below the band it refuses it (T27, T28). The evidence row T23 now gives the right run and values.
- **The running-hour counters (PM00–PM04) count whole hours,** not tenths as the docs said; the handbook's "Hours x10" is the display's unit (T29). The installer entities already showed hours.
- **Unit behaviour cites parameters by code, with a lookup of handbook default and shipped value** (`UNIT_BEHAVIOUR.md` §15), plus evidence rows T11 to T22 from the first two dehumidify runs and new open points in `plans/todo.md`.
- **Why the supply fan speed reads 0:** the unit only measures it when an input is allocated to the fan tachometer, and the reference unit has none. Also documented: the stop sequence, that the unit sets the manual fan speed itself at each start and stop, and that register 1112 is a 0–100 % fan request, neither "supply fan running" nor a recirculation flag (it stayed 0 while the fan ran).

### 🧪 Tests and CI

- **A pull request that changes only documentation no longer runs the in-process and Home Assistant container tests.** The two required checks pass at once; `main`, the nightly run and releases still run everything (ADR-0035).
- **The simulator runs the fan as the real unit does:** it owns PM20 (1614), clamps it into the band and drives the fan at it; a PM20 write is not kept, one outside the band answers exception 04. The three fan hypotheses (`fan_model`) are gone. It can also run the fan on at PF26 after a request (`run_on`) and raise a fan alarm (`set_fan_fault`). Decisions: ADR-0034, which supersedes ADR-0008, and ADR-0028 (when the fan runs).
- **The bring-up diagnostic's watch (`--watch`) also reads PM20 and the fan band registers.**
- **The bring-up diagnostic reports whether an input is allocated to the fan tachometer.** Run observations moved to `tests/devices/runs/`, so the seed tests no longer load them as register dumps.

---

## 0.9.4 (2026-10-23): New repository name, German README, entity reference by device

### ✨ Highlights

- **New repository name: `mikopp/homeassistant-innova-hrds`.** GitHub redirects
  the old address and HACS follows it, so installed copies keep updating.
  Domain (`innova_hrds`) and entity IDs are unchanged.
  - If updates stop appearing in HACS, remove the custom repository and add
    `https://github.com/mikopp/homeassistant-innova-hrds` again.
- **New name in HACS and Home Assistant:** *Innova DEH+ / hej.luft HRDS+
  Dehumidifier*.

### 📚 Documentation

- **German README** ([`README.de.md`](README.de.md)): intro, devices, quick
  start and a table of contents of the English sections.
- **Entity reference by device:** moved to
  [`doc/entity-reference.md`](doc/entity-reference.md), grouped as main, setup
  and installer, with why each device exists. CI fails when it differs from the
  code (ADR-0030).
- **Compatible devices** now lists only units with a linked product page
  (hej.luft HRDS+, Innova DEH+); unconfirmed sellers and model names were
  removed.
- **Architecture decisions** are recorded as ADRs in
  [`doc/adr/`](doc/adr/README.md).
- **New [tested setups](doc/tested-setups.md) page:** which units and
  installations are known to work, with the evidence. The first entry is the
  maintainer's unit on the brine circuit of a ground-source heat pump.
- The beta section says what was tested and what was not;
  `UNIT_BEHAVIOUR.md` gained evidence T10 (a pump on `PM` runs with a request).

### 🧪 Tests and CI

- **Releases are prepared by `scripts/release.py`**, locally or by an agent:
  it sets the version, turns `Unreleased` into the release heading, and the
  merge drafts the GitHub release with notes cut from this file. Publishing
  checks that tag, manifest, changelog and README agree (ADR-0031, ADR-0032).

---

## 0.9.3 (2026-10-21): Modbus enables are yours, climate follows what the unit does

**Breaking:** the Modbus enables **PH02** (on/off), **PH28** (dehumidify) and
**PH27** (integration) are now yours: the integration no longer writes them at
setup or on any poll, and switching one off stays off. With an enable off,
Home Assistant observes that function and refuses to operate it (climate
modes, `switch.unit_on_off`, `switch.dehumidify`, `switch.integration_request`)
with a message naming the switch to turn on; a request register the unit
ignores no longer decides the climate mode. To control the unit from Home
Assistant, turn on the enables you need on the setup device (the README's
setup step 4 lists which gives what), then *Allow operational requests*. A unit
whose PH02 was set by an earlier version keeps it: nothing changes there. A
display unit is no longer switched off when the integration is added (writing
PH02 used to hand on/off to a Modbus register that read off). The
`modbus_enables_pending` setup issue is gone.

**Fixed (tests):** the simulator no longer resets PH01/PH02/PH27/PH28/HA00 on a
power cycle. The unit keeps its settings (a real unit kept PH01 and PH02, and
the Innova display-panel manual says its memory survives a power failure), so
nothing has to be re-asserted after one.

**Changed:** the unit's settings live in EEPROM, which wears with every write,
so nothing is written that the unit already holds. A write reads the register
first and skips it when the value is already there (an automation repeating a
mode, fan speed or setpoint no longer writes). The required settings
(headless PH01/HA00) are judged on the same poll's read-back,
so a restart or reload no longer rewrites them all. A setting the unit does not
keep is written on three polls in a row at most, then left alone and reported
by the setup check until it reads back right or the integration is reloaded.

**Changed:** climate *Off* now always means the unit is off: it clears both
requests and switches the unit off (Modbus on/off), so it stops the unit's own
logic, digital-input requests and a manual fan, and never disagrees with
`switch.unit_on_off`. A unit that is on with nothing requested and no display
or room probe (nothing can start it) now shows the new mode **Standby** (Home
Assistant's *fan only*, renamed) instead of *Off*; its action is *Idle*, or
*Fan* while a manual fan speed runs an R unit's fan. Climate *turn on* clears
both requests and switches the unit on (Standby, or Auto where the unit
regulates by itself; it used to start Dry); *turn off* is Off.

**Fixed:** a non-R unit has no fan of its own, yet got a fan entity, climate
fan modes, fan speed numbers and fan sensors. They are no longer created when
the damper output (1134) reads *disabled*.

**Breaking:** register 1139 is the integration (INT) request, not "active
cooling": it cools in summer and heats in winter. Its keys now say so:
`switch.active_cooling` is `integration_request`, and
`binary_sensor.active_cooling_available` (PG02) is `integration_available`.
The entities are migrated at startup with their history; an entity id that
still carries the old key follows (e.g. `switch.hrds_active_cooling_modbus`
becomes `switch.hrds_integration_request_modbus`), other entity ids stay.
Update automations, scripts and dashboards that use the old entity ids.

**Changed:** the unit's own winter heating is reported instead of ignored. With
a room temperature source (display or AI2 probe) and the integration function
(PG02), the unit raises a winter integration request by itself when the room
falls below its winter setpoint minus PF12 (with the factory PH09/PH10 = 14 °C
and PF12 = 0.5 K: below 13.5 °C). *Allow winter heating* never stopped that,
since the unit knows nothing of the option. Now:
the new `binary_sensor.automatic_heating` (*Unit heats on its own*) is on while
the unit, switched on in winter, can heat by itself, and its attributes give
the band (`starts_below`, `stops_above`), the setpoint and its PH09/PH10 clamp,
and whether it heats now. The setup check lists `unit_heats_on_its_own` while
the option is off (turning the option on accepts it; lowering PH09 and the
winter setpoint to 5 °C stops it) and `unit_heats_on_its_own_on_brine` on a
brine circuit. The climate shows *Auto* with the action *Heating* while it
heats, and *Off* switches such a unit off. A winter integration request set
elsewhere (display, a season change under a latched *Cool*) now shows as
*Heat* / *Heating* whatever the option says; on brine it never does. PF12,
PH09 and PH10 are read once at setup.

**Changed:** *Allow winter heating* can no longer be turned on together with a
brine circuit (the setup and options forms refuse it; an older entry with both
keeps ignoring it), and the setup check lists
`winter_heating_without_integration` when it is on for a unit without the
integration function (PG02 = 0).

**Fixed:** on brine without a passing guard, switching the season to winter
(or the unit on in winter) is also refused while a dehumidify request from
another source (a digital input) is on, not only when the room probe could
start one. The climate's target temperature range follows the season: in
winter it is the unit's own SEtH clamp PH09..PH10 (factory 14 °C both), so the
card no longer offers a winter setpoint the unit cannot take (it offered 15-35
°C while SEtH was 14 °C). The options form starts with *Allow winter heating*
unticked on a brine circuit, so an older entry holding both can be saved.

**Fixed:** climate *Off* switches the unit off if clearing a request fails,
instead of leaving the request latched on a running unit (and reports the
request's failure if that fails too). A refused climate mode (operation gate,
brine guard) no longer clears a running request first: every write of a mode
change is checked before the first one, so a refused *Auto* or *Dry* leaves a
running *Dry*/*Cool* alone. On brine without a passing guard, switching the season to winter is
refused while the unit is on and its room probe could make it dehumidify in
winter by itself.

**Changed:** the climate action now says what the unit does, not what was
requested. The unit has no heat source of its own: a winter integration
request only opens the water valve and runs the pump, so it warms the air only
with warm water from a heating circuit. *Heating* is shown only when the
unit has a winter integration request (never on brine), the
valve/pump output is on, AL04 is not active, the compressor is off and the
water is at least PC08 (now read once at setup). *Cooling* needs a summer
integration request the unit acts on, the compressor running and no AL03;
otherwise the action is *Drying* or *Idle*. An integration request that cannot
act (brine in winter, no integration function) no longer shows the mode as
*Heat*/*Cool*. *Cool*/*Heat* are not offered, and an
integration request is refused, on a unit without the integration function
(PG02 = 0). With the season on *auto*, the mode status decides which season is
in force.

**Changed:** the climate entity no longer shows *Dry* for a unit that is just
switched on. The unit acts only on a request (its own room-probe logic, a
digital input or Modbus), so a unit that is on with nothing requested and no
display or room probe now shows **Off** with the action *Idle*. Setting the
climate to **Off** now clears the dehumidify and integration requests. It
switches the unit off only when a display or room probe (or a request from
another source) could start it again by itself; otherwise `switch.unit_on_off`
stays as it is.

**Added:** an **Auto** climate mode, offered only when a display or room probe
lets the unit raise requests itself and its reading is healthy. Auto turns the
unit on with no Modbus request, so it regulates on its own setpoints. With a
brine temperature guard configured, turning the unit on in that state needs a
passing guard. Auto mode is **not tested on a real device**: CI covers it with
a simulated display unit derived from the headless dump.

**Fixed:** switching *Unit on/off (Modbus)* (and the dehumidify and integration
requests) off could flick back to on for several seconds. The unit mirrors a
request into its register late, so the next poll read the old value. The switch
now shows what you commanded until the unit agrees, re-reading just that
register after 3, 6, 12 and 25 s. If the unit has not confirmed after 25 s the
switch shows the unit's value and the log says so. The fan and the climate
entity still show what the unit actually does.

**Changed:** the *Brine guard minimum temperature* now defaults to 8 °C
(was 10 °C). That is still well above the unit's own frost alarm (AL16, PA43
factory 3 °C) and lets early-summer brine below PU08 (10 °C) run the passive
cold-water path. An install that already saved 10 °C keeps it; change it in the
options if you want the new value.

**Docs:** the README has a new section, *How the unit works*, right after the
setup steps: what is inside the unit, the two requests (DEU, INT), the summer
and winter operating modes, including the passive cold-water path (compressor
off while the water is below PU08, handbook §6.3), what PU05 *Force dehumidify
when cooling* does, and how to drive the modes from Home Assistant. The entity
reference moved below the usage sections.

**Docs:** the `references/` folder moved to `doc/references/`. New [`doc/references/UNIT_BEHAVIOUR.md`](doc/references/UNIT_BEHAVIOUR.md),
the single description of how the unit itself behaves: variants, a state
diagram with start and stop sequences, the decision procedure as pseudo-code,
summer and winter operation, display and probe configurations, fan,
compressor, water circuit, alarm effects, and how each action is done at the
display, the terminals and over Modbus. Every statement names its source
(handbook section, Modbus manual page, forum post) or is marked as tested on
the real unit or as inferred. An evidence log lists what has been seen on real
hardware, and a table compares the reference unit's as-delivered settings with
the handbook defaults (they differ, e.g. PC08 10 °C instead of 20 °C, PU13
10 °C instead of 22 °C, PS01 90 s instead of 20 s). `MODBUS_REGISTERS.md` now
only defines registers; `doc/references/README.md` is an index plus the technical
data. Corrected: PC08's factory value is 20 °C (handbook), not 10 °C; the
factory PH10 cap does not stop the unit's own winter heating, it only caps the
winter setpoint.

---

## 0.9.2 (2026-10-21): readable probe inputs, setup hints

**Changed:** the *AI2 allocation (HA02)* and *AI3 allocation (HA03)* numbers on
the setup device are now dropdowns named *T/H probe temperature input* and
*T/H probe humidity input*, with the options *Unused*, *Room temperature probe
(NTC 10 kΩ)*, and *Room humidity probe (4–20 mA / 0–10 V)* instead of raw codes.
They sort next to *T/H probe source (HA00)*. The old number entities are removed
on update; automations that set `number.*ai2_allocation` / `*ai3_allocation`
must use the new selects. A code other than the documented ones shows as
unknown, and the setup check reports `probe_input_unrecognised`.

**Changed:** the device has two requests, DEU and INT, and the setup switches
now say so. `enable_cooling_bms` (PH27, 1869) is the permission for the INT
request, not a cooling mode, and is now `switch.enable_integration_bms`
("Enable integration (INT) via Modbus (PH27)"); PH28 is labelled DEU. Existing
installs keep the entity and its entity id; only the name changes.

**Added:** the setup switches for free cooling (PG03), the display on/off
(PH01) and the three Modbus enables carry a `hint` attribute (English or
German, following the Home Assistant language) that says when to leave them on
or turn them off. Home Assistant has no tooltip for entities; the attribute
shows in the entity's *Attributes*. The README setup step lists the same advice.

**Added:** the *Setup check* sensor reads *Needs attention (see attributes)* and
has a new `to_fix` attribute: each open setup item in plain words with what to
do about it (English or German). `issues` keeps the short codes.

**Added:** *Unit status* is now on the setup device, and a headless unit that
still reads *off by display* gets the setup issue `unit_waiting_for_first_on`.
On a real unit PH01 = 0 and a power cycle did not clear that state; the first
Modbus ON did.

**Removed:** `switch.enable_integration` (PG02, 1798). PG02 is an installer
setting that says whether the unit has the integration function, already shown
read-only as `binary_sensor.active_cooling_available` (now "Unit has
integration function (PG02)"). The switch is removed from the entity registry
on the next start.

---

## 0.9.1 (2026-10-20): fix setup on real hardware, installer device opt-in

**Fixed:** 0.9.0 did not load on a real unit. The installer device added about
240 registers to the poll, so the integration read them in 120-register
blocks, which the unit / RS-485 gateway did not answer (`No valid reply to
Modbus block read (holding @ 1602+120)`). Reads are now at most 10 registers.
If a block still goes unanswered while a single register answers, the
integration halves the block size by itself instead of failing.

**Changed:** the installer device is now **opt-in** (*Installer device* in the
integration options, off by default and for new installs). Its parameters are
no longer part of the regular poll: they are read when the option is turned
on, at each start, and with the new *Refresh installer parameters* button. A
new *Installer parameters last read* sensor shows when. Turning the option off
removes the device and its entities. If you used installer entities with
0.9.0, turn the option on after updating; renamed or enabled installer
entities have to be set up again.

---

## 0.9.0 (2026-10-20): first public release (beta)

First release. The integration is usable, but it is a beta and not 1.0 yet.

**What is in:** climate and fan entities, sensors, binary sensors, switches,
numbers and selects for the whole documented register map, computed airflow
sensors, a `setup` device with a setup check and an operation gate
(*Allow operational requests*, off by default), an `installer` device with the
installer menu, headless operation (the required PH01/HA00/PH02/PH27/PH28
settings are written and re-checked every poll), device identity check before
anything is written, season and winter-heating guards, water-circuit
diagnostics, and an optional brine temperature guard. Tested in CI against a
simulated unit and in a real Home Assistant container.

**Tested on:** one HRDS+ 30 with recirculation (`R`), headless (no CNU2 display,
no external probes).

**Not yet tested outside CI / on real hardware:** HRDS+ 50, non-`R` units,
units with a display or external probes, brine circuits, winter heating, free
cooling, and the manual fan speed to actual fan output mapping. See
`plans/todo.md`.

**Support:** please attach the output of `tests/diagnose_hrds.py --json` to
every issue (see the README, *Reporting issues*).

---

## 2026-10-20 (3)

### fix: a register that stops answering goes unavailable

* When the device stopped answering for one address (its block fell back to
  per-register reads) the entity kept showing its last value forever. The
  reading is now dropped, so the entity is `unavailable` until the address
  answers again.

### fix: a re-added entry does not inherit an open operation gate

* Home Assistant restores state by entity id, and a re-added entry gets the
  same entity id as the one it replaces, so *Allow operational requests* could
  come back **on** for a brand-new entry. The gate now stores its unique id
  (which contains the config entry id) and only restores a state it owns.
* A state stored by an earlier version has no owner, so the gate is closed
  once after this update; switch it on again.

---

## 2026-10-20 (2)

### fix: setup and installer devices use `via_device_id`

* `via_device` is deprecated and stops working in Home Assistant 2027.8; HA
  2026.10 already logged a warning at every setup. The main device is now
  registered first and the setup and installer devices link to it with
  `via_device_id` (also in the `DeviceInfo` of their entities).

### test: each layer only tests what it alone can show

* `tests/e2e` (real Home Assistant) is down from 40 to 15 tests and from about
  6 to 2.5 minutes. About 34 repeated a scenario that `tests/ha` already covers
  in-process; those are gone. What stays needs a real container, and every
  test says why (`@pytest.mark.needs_real_ha("<reason>")`, enforced at
  collection): the integration installed and loaded by HA itself, flows and
  services as HTTP/JSON, the real scheduler, restarts, and the real log.
* **Restart tests.** In-process (`tests/ha/test_restart.py`): a running unit is
  left alone (only the required settings are written), season and fan setpoint
  are untouched, a unit that lost its settings gets them back, booting before
  the unit is reachable ends loaded by itself, the gate is restored, options
  stay authoritative, user registry edits are kept, every entity comes back
  identical. Real restarts (`tests/e2e/test_restart.py`, four container
  restarts): the same contract from disk, including options, a renamed entity,
  an enabled installer entity and the restored gate.
* **Deprecation guards.** In-process: a test fails when HA logs a deprecation
  naming this integration (this is what found `via_device`). Real HA: the whole
  session's container log must be free of errors, tracebacks and deprecations
  from the integration.
* The test rules are documented in `tests/CLAUDE.md` (with short
  `tests/ha/CLAUDE.md` and `tests/e2e/CLAUDE.md`); the main `CLAUDE.md` only
  points there. A bare `pytest` no longer collects `tests/e2e`.
* Removed the leftover `tests/out.json` (the dump lives in `tests/devices/`).

## 2026-10-20

### fix: entities show the primed read-back right after setup

* Setup reads the unit once before creating entities, but the entities did
  not use that read: every entity was `unknown` until the first scheduled poll
  (30 s by default). They now publish the cached values when added. Found by
  the new simulator tests.
* The *Allow operational requests* switch restores its last state before
  publishing, so it no longer flickers off on startup.

### fix: a slow gateway could show wrong values

* After a read timed out, pymodbus handed the late answer to the next
  request, so every following block decoded another block's registers (a
  running unit could show `off_by_display`). Replies must now have exactly the
  requested length; a missing or mismatched reply drops the connection and
  the entities go `unavailable` instead. A dead link now fails in seconds
  instead of retrying every register one by one.
* A write just before unload no longer leaves its refresh timer running.

### test: simulator, in-process and Docker e2e tests in CI

* `tests/sim`: a simulated HRDS+ seeded from real-device dumps
  (`tests/devices/`), serving Modbus TCP with the documented behaviour (BMS
  enables, display/OFF priority, season/AL25, setpoint clamps, request
  sequence, three fan-output hypotheses, alarms, probe faults, power cycle)
  and transport faults (offline, slow, rejected addresses/writes, identity).
* `tests/ha` (workflow `tests.yaml`): the real Home Assistant core with the
  integration's real client against the simulator; coverage gate 90 %.
* `tests/e2e` (workflow `e2e.yaml`): the integration in the official Home
  Assistant container, driven over REST/websocket; headless and display
  units, both operation modes, fan speeds, failures. Nightly also on `beta`.
* `tests/out.json` moved to `tests/devices/hrds_30+_headless_factory_state.json`.
### fix: hassfest requirement, brand images, release packaging

- **Minimum Home Assistant is now 2026.10** (`hacs.json`, README, CLAUDE.md).
  HA 2026.10 still ships `pymodbus` 3.13.1, so the requirement below is unchanged.
- **hassfest was failing** on `pymodbus==3.13.1`: it rejects an exact pin on a
  package Home Assistant itself depends on. The manifest now requires
  `pymodbus>=3.13.1`, which still resolves to the version HA ships.
- **Brand images** now ship in `custom_components/innova_hrds/brand/`
  (`icon`, `logo`, and `dark_` variants, each with an `@2x`), which Home
  Assistant 2026.3+ serves for custom integrations. The artwork is the Innova
  mark and wordmark taken from the vector logo on
  [innova.it](https://www.innova.it/en/products/vmc/active-integration/hrd/),
  recoloured to Innova green (`#00643e`) and white for dark mode. The Innova
  name and logo are their trademarks; they identify the hardware this
  integration talks to and imply no endorsement.
- **Releases are packaged by CI.** Publishing a release now also stamps the tag
  into `manifest.json` with `.github/scripts/update_hacs_manifest.py`, zips the
  integration and attaches `innova_hrds.zip`. `hacs.json` sets `zip_release` /
  `filename` so HACS installs that asset. The script now strips a leading `v`,
  refuses non-version input and keeps the manifest's key order.
- `release.yaml` runs the HACS check with `ignore: brands` like `hacs.yaml`.
- `tests/wiring_check.py` also checks the brand image sizes and that no manifest
  requirement is an exact pin.
- Removed `strings.json`: it was an exact copy of `translations/en.json`, and a
  custom integration only needs the `translations/` files (hassfest reads those).

## 2026-10-19

### feat: brine temperature guard

* New options *Brine temperature guard sensor* (any HA temperature sensor,
  e.g. the heat pump's brine reading) and *Brine guard minimum temperature*
  (default 10 °C). When set, a dehumidify / integration request (or unit on
  with one latched) only starts while the sensor reads at least the minimum
  and has reported within 24 h, in every season. Unavailable, non-numeric or
  non-temperature readings block too.
* On brine, a passing guard permits winter dehumidifying; without a guard it
  stays refused. Winter heating on brine stays refused. The PU02 setup issue
  is only raised without a guard.
* `binary_sensor.brine_temperature_guard` (problem class) is on while the
  guard blocks, with source, temperature, minimum, last report and reason as
  attributes; the water check gains `brine_guard_blocking`.

### feat: installer device, season control, winter-heating and brine guards

From the technical handbook (§2.7, §3.8, §5.1, §5.3, §6) and the Modbus
manual's full parameter table.

* **Installer device.** About 240 installer-menu parameters (PF, PE, Pb, PU,
  PS, Pr, PA, PC, PH, PG, HA-HD, PM, PT) on a linked `<name> installer` device
  (`installer_params.py`). Writable ones under Configuration, link settings /
  I/O allocation / safety bypass / test mode read-only under Diagnostic, unused
  ones disabled by default. Passwords, PH15 and PH18 are not exposed.
* **Season select** (HB04: 4 = summer, 3 = winter), replacing the read-only
  `sensor.season_input`.
* **Integration request renamed** and guarded: it heats in winter, so it is
  refused unless the unit is in summer or the new option *Allow winter
  heating* is on. Climate offers Cool only in summer and Heat only in winter
  with the option. New option *Water register connected to* (heating/cooling
  circuit or brine): on brine, winter heating and winter dehumidify are always
  refused and PU02 is flagged in the setup check.
* **Water diagnostics:** valve/pump output (1126), condenser valve (1124),
  AL03/AL04 alarms and a *Water circuit check* sensor. Read-only by design.
* **Headless setpoints hidden:** without a display or room probe the unit
  ignores PU01/SEtC/SEtH/PU07, so they are not created and the climate entity
  offers no targets.
* **PC12 is at 1894** (1879 is PE24), new setup switch. Winter setpoint range
  lowered to 5 °C (factory PH10 cap is 14 °C).

### feat: setup through the integration, operation gate, grouped device page

* **Setup check** sensor (`ok` / `attention`, `issues` attribute) computed from
  the polled read-back: pending Modbus/headless enables, remote contact open,
  scheduler/clock holds, probes allocated but not wired, time programs, free
  cooling without an outdoor probe, Fahrenheit.
* **Allow operational requests** switch (default off, restored on restart). While
  off, `write_entity_value` refuses non-zero writes to unit on/off, dehumidify,
  active cooling and the manual fan speed. OFF and configuration writes pass; the
  hub's own enable/headless writes bypass the gate.
* New read-only entities for how the unit is configured (HB03, HB04, PC11, PH05,
  HC04, HD01, PS01, remote contact) plus writable HA02/HA03 and PH03.
* **Device page:** a linked `<name> setup` device holds the setup items; post-setup
  parameters are `EntityCategory.CONFIG` and read-only extras `DIAGNOSTIC` on the
  main device, which keeps the operational surface. Unique ids are unchanged.
* README gains the device layout and a first-use checklist.

### fix: run without a display, verify the device, stop misreading PG01 and unwired probes

Driven by the first bring-up against a real HRDS+ 30 R (`tests/diagnose_hrds.py`).

**Device identity is checked** (`identity.py`). Setup and the config/options
flow now require FC 43/14 vendor `EVCO` with a product code starting `EPB9`
(the unit reports `EVCO` / `EPB9ORSINDEU` / `V01.00.09.02`) **and** the four
status registers holding documented enum values. A wrong device is refused
before any register is written (`wrong_device` / `ConfigEntryError`); an
unreachable one gives `cannot_connect` / `ConfigEntryNotReady`. Without FC 43
the register fingerprint decides alone. The product code and firmware revision
now appear in the device registry.

**Headless operation.** New option `has_display` (default **off**). While off,
the hub asserts **PH01 = 0** (display on/off) and **HA00 = 0** (T/H source
none) on every poll, next to PH02/PH27/PH28. Before this the unit reported
`off_by_display` forever, because PH01 = 1 with no display, and a Modbus ON
cannot override it. New `switch.enable_onoff_display` exposes PH01. Set
`has_display` if you do have a CNU2: the integration then leaves both alone.
`_sync_bms_enables_locked` became `_sync_required_settings_locked`.

**Unwired probes no longer read -3276.4 °C.** An unconnected analog input
returns `0x8004` (and `0x7FFA` next to it), not 0. INT16 words in
`0x7FF0..0x800F` now decode to "no value" and the entity is `unknown`. The
climate entity also stops holding the previous temperature/humidity when the
value disappears.

**PG01 was misread.** The handbook defines it as the fan arrangement (0 =
supply fan only, 1 = supply + exhaust fan), not "has a recirculation fan". An
`R` unit reads 0, so `binary_sensor.has_recirculation` wrongly said "no
recirculation". It is replaced by `sensor.machine_type`; detect `R` from the
recirculation damper output (1134, `disabled` = no damper). Docs corrected.

**Diagnostic script** now flags the sentinel instead of printing -3276.4,
reports the identity verdict, lists the PH01/HA00 writes, and takes `--display`.

---

## 2026-09-10 (2)

### refactor: fan entities report actual speed; drop the shadowed fan minimum

**`fan.hrds_supply_fan` and the climate entity's `fan_mode` now report the
ACTUAL fan output** (`outAO_SupplyFan`, reg 639) rather than the commanded
setpoint. Writing still goes to `PM20_SupplyFan_Manual` (1614) via
`fan.set_percentage`, `climate.set_fan_mode` or `number.fan_manual_speed`, so
read and write are cleanly separated: sensors and entity state tell you what the
fan is doing, the number tells you what was asked of it.

Neither entity updates optimistically on write any more — the state means
*actual*, which the unit decides. The commanded value is visible on
`number.fan_manual_speed` and the fan entity's `commanded_percent` attribute.

**Removed the `fan_min_output_pct` config option.** It duplicated device state:
the fan minimum is per-mode and register-backed (PF28 dehumidify 1853, PF27
integration 1852, PF07 VMC 1644), all writable and all exposed as `number`
entities. The integration should mirror the device, not shadow it. The m³/h
estimate now treats the fan as stopped when the device's own
`supply_fan_status` says so, instead of when output falls below a percentage of
our choosing — which previously reported 0 m³/h while the fan was really running
below 50 %.

`airflow_max_m3h` stays a config option: maximum airflow is a model property
with no register.

**New `number.fan_min_speed_vmc`** — PF07 (reg 1644), the third per-mode
minimum, completing the set.

**Documented in `doc/references/MODBUS_REGISTERS.md` §6.1:** the technical handbook
states the manual fan request is *scaled linearly between the active mode's min
and max*, so it is a position within the band rather than an absolute
percentage. If that applies to PM20, a request of 30 at the factory 50–85 %
band yields ≈60.5 % output and a request of 0 does not stop the fan. This is
recorded as the key open hardware question in `plans/todo.md`, with a sweep that
distinguishes rescaling from clamping — it decides whether an external airflow
controller can command percent directly or must open the band first.

---

## 2026-09-10

### feat: Home Assistant 2026.9 baseline, select + fan platforms, availability

**Minimum Home Assistant is now 2026.9**; `pymodbus` is pinned to `3.13.1`, the
version HA 2026.9 ships (the code already relied on the `device_id=` kwarg,
which needs >= 3.9). `manifest.json` gains `integration_type` and `loggers`.

**Two behaviour changes worth knowing before upgrading:**

- **Entities now go `unavailable`** when a poll fails, instead of reporting the
  last good reading indefinitely. Templates and automations driving this
  integration should gate on `has_value()`.
- **Writes the unit rejects now raise** instead of appearing to succeed. In an
  automation a failed service call aborts the remaining steps, so if you issue
  several writes in sequence, put the critical one first or mark the rest
  `continue_on_error: true`.

**Fixed — the select platform was missing entirely.** `SELECT_TYPES` was built
and translations existed, but there was no `select.py` and no `Platform.SELECT`,
so `select.probe_source` was never created and the documented headless-setup
workflow could not be performed.

**New `fan.hrds_supply_fan`** — the supply/recirculation fan as a percentage
(`fan.set_percentage`, turn on/off), with actual output %, RPM and fan status as
attributes. (Superseded the same day — see the entry above: both it and the
climate `fan_mode` now report the *actual* output rather than the commanded
setpoint.)

**New registers:** exhaust (502) and evaporator (511) temperatures, display
manual fan request (1114), `PU07` dehumidify differential (1694), `PU13`/`PU14`
minimum-room-temperature interlock (1889/1890), `PF01`/`PF03` fan min-runtime
and post-run (1638/1640), `PH29`/`PH30` humidity clamps (1892/1893), `PU05`
(1692), `PG02` (1798), `PG03` (1799) and `PU02` winter dehumidification (1689).
`PU13` is the notable one: it disables dehumidification below a room
temperature, and that interlock applies to Modbus requests too, so on a unit
with no room probe it can silently block a dehumidify command.

**Other fixes:**

- Climate `turn_on`/`turn_off` were rejected outright — HA 2026.9 removed the
  backwards-compatibility shim and the feature flags were never declared.
- The "by BMS" enables were written once per hub lifetime and marked as enabled
  even when the device rejected them, so a power-cycle that cleared them left
  every later write silently doing nothing until a restart. They are now
  re-asserted each poll from the read-back.
- Block reads could span a holding register and read it with FC 04, and one bad
  address failed the whole cycle. Blocks no longer cross function codes, and a
  failed block falls back to per-register reads.
- Percentage sensors were reported as `device_class: humidity`; air quality
  paired `ppm` with `AQI`, which HA only permits with no unit.
- A write triggered an immediate full poll, so the read of the pre-write value
  clobbered optimistic entity state. Now debounced.
- Number descriptions used the fields HA type-overrides to `None`; the options
  flow used the removed `config_entry` assignment; entities were push-only but
  did not set `should_poll = False`; `close()` took a lock on the event loop.
- Target-humidity bounds follow the unit's own PH29/PH30 clamps.
- `hass.data` replaced by `entry.runtime_data`, so two entries sharing a name no
  longer clobber each other's hub.
- `strings.json` carried only `config`/`options` while `translations/en.json`
  had the whole `entity` block; regenerating would have dropped every entity
  name and enum state.

**New `tests/wiring_check.py`** — consistency checks that run without Home
Assistant installed: every entity classified, every declared platform has a
module, translations complete, every register documented, no input block
spanning a holding address, and composite entities resolving availability
correctly.

---

## 2026-06-28 (2)

### feat: alarm sensors and min-airflow doc corrections

**New alarm binary sensors** (ON = alarm active) via bitmask extraction from
`PackedAlarm_1` (reg 768) and `PackedAlarm_2` (reg 769):

- `binary_sensor.alarm_compressor_lowpressure` — AL11, reg 768 bit 10;
  compressor low-pressure / frost-thermostat. Auto-stops compressor. This is
  the effective protection against insufficient airflow (evaporator icing →
  pressure drop → alarm).
- `binary_sensor.alarm_compressor_highpressure` — AL12, reg 768 bit 11;
  compressor high-pressure switch. Auto-stops compressor.
- `binary_sensor.alarm_water_antifreeze` — AL16, reg 768 bit 15;
  water-circuit antifreeze. Stops fan.
- `binary_sensor.alarm_dirty_filter` — AL22, reg 769 bit 5; filter service
  required. Display-only; manual reset (write 0 to reg 1604).

**Documentation corrections** (`doc/references/README.md`):
- The 130 m³/h (30) / 190 m³/h (50) figures are the **tested spec range**, not
  a firmware-enforced floor. Removed incorrect "fan never runs below 130 m³/h"
  claim.
- Fan minimum speed during DEU/INT is configurable: `PF28` / `PF27` default
  50 % but allow 0 %. The firmware floor is configurable, not fixed.
- Fan-off (passive MVHR flow) confirmed valid from multiple sources: non-R
  variant has no fan and always runs this way; Innova manual Alarm 9 ("does
  not activate fan, keeps other loads unchanged"); PF28 min = 0 % in firmware.
- Remaining open question: does firmware clamp a manual 0 % setpoint up to
  PF28 floor during active DEU on the R variant? Verify by writing 0 to reg
  1614 and reading `outAO_SupplyFan` (639).

**`CLAUDE.md`:** added reference-folder guide, bitmask pattern documentation
(including alarm bit-position table), computed-sensor pattern, and device
variant / fan-minimum notes for future sessions.

**New reference files:** `doc/references/HRDS+_Technisches_Handbuch_DE.txt` and
`doc/references/Innova_DEH+_H_Installation_Manual_EN.txt` (searchable text
extracted from the manufacturer PDFs).

---

## 2026-06-28

### feat: model parameter, airflow sensors, and variant detection

Required `model` field (30/50) in integration setup drives calibration defaults
for the supply-fan airflow range. Calibration is refinable via the options flow.

**New computed sensors (m³/h, not register-backed):**
- `sensor.max_total_airflow` — nominal total from model spec
- `sensor.supply_fan_min_airflow` / `supply_fan_max_airflow` — calibrated band
- `sensor.supply_fan_airflow` — live estimate from `supply_fan_output %` using the
  affinity-law formula; `0 %` → `0 m³/h`, running range clamped to `[min, max]`

**New hardware-variant read-only binary sensors:**
- `binary_sensor.has_recirculation` — `PG01_MachineType` (1797); `on` = unit has
  recirculation fan (`R` variant), `off` = dehumidifier-only
- `binary_sensor.active_cooling_available` — `PG02_EnableIntegration` (1798);
  reflects installer configuration, not hard-wired hardware identity

**New enum sensor:**
- `sensor.recirculation_damper` — `outDO_RecircDamper` (1134); motorised flap
  in the room-air return duct: `off` = closed (MVHR passive flow only),
  `on` = open (room air drawn in and blended), `disabled` = no damper wired
  (non-`R` variant without recirculation assembly)

**BMS enable fix:** `enable_cooling_bms` (PH27, reg 1869) was missing from
`BMS_ENABLE_KEYS`; added so active-cooling writes are actually unlocked.

**Documentation:** passive-airflow proof added (non-`R` variant confirms the
compressor works on MVHR flow alone by design); damper physical role documented
in `doc/references/README.md` and `MODBUS_REGISTERS.md`; `plans/todo.md` updated to
reflect resolved items and narrow the open firmware-clamping question to the
`R` variant only.

---

## 2026-06-25

### feat: probe-source select, probe-OK sensors, and headless-mode docs

- `select.probe_source` — `HA00` (reg 1803) controls which sensor supplies room
  T/H: CNU2 display, older display variants, or `none/external` for fully
  sensorless BMS-controlled operation.
- `binary_sensor.temp_probe_ok` — AL28 decoded from `PackedAlarm_2` (769 bit 11)
- `binary_sensor.humidity_probe_ok` — AL34 decoded from `PackedAlarm_3` (770 bit 1)
- Climate entity suppresses `current_temperature`/`current_humidity` (reports
  `None`) when the respective probe-fault alarm is active.
- `BITMASK` / `BITMASK_INVERT` fields added to `ENTITIES_DICT` for single-bit
  extraction from packed alarm registers.
- `doc/references/MODBUS_REGISTERS.md` §14: probe types, specs, alarm bits, and a
  step-by-step headless (no display, no probes) setup guide.

### feat: climate fan mode (off / low / medium / high)

Writes to `PM20_SupplyFan_Manual` (reg 1614, ×0.01):

| Mode   | Output % |
|--------|----------|
| off    | 0 %      |
| low    | 30 %     |
| medium | 55 %     |
| high   | 85 %     |

Read-back maps `outAO_SupplyFan` (639) to the nearest preset via midpoint
thresholds (42.5 % / 70.0 %). `SupplyFan_Status` (1119) = OFF overrides to `off`
regardless of the output value.

Fan mode `off` while HVAC mode is Dry or Cool relies on the central MVHR's
passive inflow — verified as architecturally correct (see 2026-06-28 entry).

### feat: fan-integration sensor and airflow mode documentation

- `binary_sensor.recirculation_active` — `FanIntegration_Request` (reg 1112);
  `on` when the unit's own fan is running and blending room air with MVHR inflow.
- Documents the three distinct airflow states (passive, fan integration, active
  cooling) and why "integration" is overloaded in the manufacturer's terminology.

### ci: harden CI and configure Dependabot

- Pin all GitHub Actions to exact commit SHAs; Dependabot configured to open
  bump PRs for `github-actions` ecosystem.
- `hassfest` reverted to `@master` per HA team recommendation.
- HACS `validate.yaml` removed (was broken and redundant with `hacs.yaml`);
  `ignore: brands` added until integration is published to `home-assistant/brands`.
- `hacs.json` minimum HA version bumped to `2026.1.0`.
- `actions/checkout` bumped 4.3.1 → 7.0.0; `actions/setup-python` bumped
  5.6.0 → 6.3.0 (Dependabot).

### Initial Innova DEH+ / hej.luft HRDS+ Modbus integration

- Composite **climate** entity: room temperature & humidity, derived HVAC action,
  HVAC mode (off / dry / cool) driving on/off + dehumidify + active-cooling
  registers; target humidity and temperature.
- Sensors, enum status sensors, binary sensors, switches, and numbers generated
  from a single `ENTITIES_DICT` register table classified at import time.
- `HrdsModbusHub`: chunked block reads for the wide/sparse address space;
  automatic enabling of the mandatory "by BMS" control registers on connect.
- EN/DE translations; config and options flow.
- Manufacturer PDFs and distilled register reference under `doc/references/`.
- CI: Ruff lint/format, hassfest, HACS validation.

> Register addresses and scaling come from the manufacturer documentation
> and have not yet been verified against physical hardware. See `plans/todo.md`.
