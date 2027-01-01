# Evaporator setpoint per request: implementation plan

The unit has one evaporator setpoint, [PU11](../doc/references/MODBUS_REGISTERS.md#pu11), for both requests; the vendor
suggests a low one for dehumidifying (DEU) and a higher one for cooling (INT in
summer) ([`UNIT_BEHAVIOUR.md` §2.1](../doc/references/UNIT_BEHAVIOUR.md#21-air-path)). When the user has turned it on with a
switch, the integration checks PU11 before a request and writes it only if the
request needs another value. It never refuses a request because of PU11.

## Status

2027-01-01: revised against the repository and the open issues; not started, no
code, no ADR. Tracked in [#101](https://github.com/mikopp/homeassistant-innova-hrds/issues/101), whose proposal still has the older
ranges and behaviour: update it when this plan is approved.

Decided by the owner (2027-01-01):

* No guard that refuses INT at a low PU11. It is 6.0 °C as delivered, so a guard
  would block cooling on every new unit.
* Ranges follow the vendor's values for each request.
* PU11 is read first and written only if it has to change.
* PU11 is not set back when a request ends.
* As low a PU11 as possible, as long as the supply ducts do not sweat.

Waiting for the owner: approval of this plan, including

* the dehumidify range **5 to 7 °C** (see *Ranges*: no source gives a range for
  the setpoint in DEU alone),
* **11 °C** as the default for cooling (recommended) or 12 °C; the user can set
  another value in the range (see *Supply air and ducts when cooling*).

## Behaviour

### Entities

On the setup device, held by the integration and kept across restarts:

* **A switch** that allows the PU11 writes, off by default. With it off the
  integration never writes PU11 on its own.
* **Two numbers**, the setpoints for dehumidifying and for cooling. They are the
  integration's own policy, not a copy of a register; PU11 itself keeps showing
  the unit's read-back.

Like [*Allow operational requests*](../doc/entity-reference.md#allow-operational-requests), all three restore only a state stored
with their own unique id (ADR-0012), so a re-added entry starts with the defaults.

### Ranges

The vendor's 5 to 12 °C is the limit for PU11 as a whole. Each request gets the
part of it the sources name:

| Setting | Default | Range | Source |
|---------|---------|-------|--------|
| Dehumidify | 6.0 °C | 5.0–7.0 °C | Default and lower end: [VC], [V#7] (much below 6.0 °C the coils can ice up). Upper end: in DEU the evaporator should settle at 5.0–7.0 °C [HB 8.2]; that is the evaporator's temperature, using it for the setpoint is our choice. At 10–12 °C there is little or no dehumidification [V#7] |
| Cool | 11.0 °C | 8.0–12.0 °C | 11 °C [VC], 10–12 °C [V#7], never above 12 °C [V#106]. Lower end: our choice, inside the vendor's 5–12 °C, for insulated ducts or dry rooms |

11 rather than 12 °C: the unit holds PU11 ± [PU12](../doc/references/MODBUS_REGISTERS.md#pu12) (1.0 °C), so at 11 °C the
evaporator stays within the 12 °C of the compressor's data sheet.

The numbers enforce the range. It is checked again before every PU11 write: a
stored value outside it is not written, the default is used and a warning logged.

### Supply air and ducts when cooling

An uninsulated duct sweats on the outside when its surface is colder than the
dew point of the air around it. So the room decides, not PU11 alone.

**Estimate, not measured.** The only measurement is the vendor's: evaporator
5.8 °C, air before the coil 23.3 °C, supply air 10.7 °C, fan at 70 % [V#116].
The supply air was 28 % of the way from the evaporator to the incoming air.
With the same share at 24 °C incoming air:

| PU11 | Supply air about | Enough for a room at 24 °C up to about |
|------|------------------|------------------------------------|
| 6 °C | 11 °C | 44 % humidity |
| 8 °C | 12.5 °C | 49 % |
| 10 °C | 14 °C | 53 % |
| 11 °C | 14.5 °C | 56 % |
| 12 °C | 15.5 °C | 59 % |

* The right column takes the duct as cold as the air in it. A real duct surface
  is somewhat warmer, which is a margin. Less airflow makes the air colder.
* **No PU11 in the range is safe for every uninsulated duct:** at 26 °C and 60 %
  the dew point is 17.6 °C. Such a house needs insulated ducts or *Dry* first.
* At a start the evaporator falls far below PU11 for some minutes
  ([`UNIT_BEHAVIOUR.md` §6.3](../doc/references/UNIT_BEHAVIOUR.md#63-compressor)); PU11 does not prevent that.
* DEU is different: the water register warms the air again (22.6 °C in the
  vendor's measurement [V#116]), so a low PU11 does not make the ducts sweat.
  Very cold water or a high flow can, whatever PU11 is.

Step 6 replaces the estimate by a measurement.

### Which value a request needs

PU11 only steers the compressor, so it matters only when the compressor runs.
Judged when Home Assistant raises DEU or INT, for the requests as they are
after this one:

| Requests after this one | Compressor | PU11 |
|-------------------------|------------|------|
| DEU only | on | dehumidify setting |
| INT in summer, with or without DEU | on | cool setting |
| INT in summer, no DEU, [PU05](../doc/references/MODBUS_REGISTERS.md#pu05) off | off [INFERRED] | not touched |
| INT in winter (heating), no DEU | **off** | **not touched** |
| INT in winter with DEU | on for DEU only ([PU02](../doc/references/MODBUS_REGISTERS.md#pu02)) [INFERRED] | dehumidify setting |

* Winter INT heats with the building's warm water and the compressor off
  ([`UNIT_BEHAVIOUR.md` §3.6](../doc/references/UNIT_BEHAVIOUR.md#36-heat-in-winter-int)), so it needs no PU11.
* Season: `hub.active_season` (ADR-0013); unknown counts as not summer. PU05
  unknown counts as on.
* PU05 off is the compressor-free cooling of
  [#124](https://github.com/mikopp/homeassistant-innova-hrds/issues/124) (way C). Water below [PU08](../doc/references/MODBUS_REGISTERS.md#pu08) is no exception: the compressor can
  still join after [PU10](../doc/references/MODBUS_REGISTERS.md#pu10).

### As few writes as possible

* **Read first, write only a different value.** The live register is compared,
  not the value in `hub.data`: PU11 is not polled (ADR-0017), and someone may
  have changed it on the unit.
* **Not readable, not written.** `_write_registers` writes anyway when its read
  before the write gets an error reply or no answer. That is right for a
  request, not for PU11: here it is a failed write.
* **Never set back.** Not when a request ends, when INT ends while DEU stays on,
  at a restart, or when the switch is turned on or off.
* So there is at most one write each time the need changes between dehumidifying
  and cooling; repeated requests of the same kind, and heating, write nothing.
  An automation that alternates *Dry* and *Cool* every day causes two writes a
  day: say so in `doc/using.md`.

**A failed PU11 write does not stop the request.** Log a warning and still send
DEU or INT: the request is what the user asked for.

### What the user has to know

Goes into the entity reference and `doc/using.md`:

* After cooling, PU11 stays at the cool setting until Home Assistant next raises
  DEU. A dehumidify request from the display, a contact or the unit's own room
  probe then runs at 11 °C and dries little. The switch suits units whose
  requests come from Home Assistant.
* The same holds when only INT is switched off and DEU stays on: choose *Dry*.
* After turning the switch off, PU11 keeps its last value. Set it back with the
  installer number if needed.
* With the switch on, the next request overwrites a PU11 set by hand.
* Which cool setting suits which room humidity, and that uninsulated ducts can
  still sweat at 12 °C.

## Water circuit check

`evaporator_above_target` judges only while PU11 is exactly 6.0 °C, so another
dehumidify setting would silently switch it off. Judge it at any PU11 from 5.0 to
7.0 °C instead. The limit stays the higher of 7.0 °C and PU11 + PU12. At a cool
setting it stays silent: the handbook's check is for dehumidifying.

The check uses the PU11 in `hub.data`, so PU11 must be read back after each
write, or it would judge a cooling setpoint as 6.0 °C.

## ADRs

A new ADR (`/adr new`) before any code: PU11 is written with a request. It has to
settle:

* **ADR-0023** says installer parameters SHOULD NOT be toggled per operating
  cycle from code. This is a deliberate exception: opt-in, and only when the kind
  of request changes, not per cycle. The write limit of the EEPROM is not
  documented.
* **ADR-0010** (only PH01/HA00 written unasked): PU11 is written only as part of
  a request the user raises, with the switch on. Adjust the invariant in
  `CLAUDE.md` to name it.
* **ADR-0006**: every write goes through `write_entity_value`. So PU11 goes
  through it too, not straight to `_write_registers`; that also reads an
  installer register back.

No conflict: ADR-0012, 0013, 0014 (PU11 is written only after the request, and
in the climate entity every write of the mode, has passed
`check_write_allowed`; no new guard), ADR-0016 (setup device), ADR-0017 (PU11 is
in `INSTALLER_LOGIC_KEYS`, still not polled), ADR-0034 (the numbers say what to
write, not what PU11 holds).

## Steps

1. [TODO] (needs the approval in Status) Update #101 to this plan, then the ADR.
2. [TODO] (after 1) `const.py`: the switch, the two numbers with their ranges,
   `SETUP_KEYS`, en/de translations. Integration-held numbers are new: add the
   entity class in `number.py` and check that `wiring_check.py` covers it.
3. [TODO] (after 2) `__init__.py`:
   * one function that returns the PU11 a request needs, or none (table above);
   * in `write_entity_value`, for DEU or INT on, after `check_write_allowed` and
     before the request: write PU11 through `write_entity_value`, with a
     read that must succeed; catch the failure and log it. The climate modes
     need no code of their own: *Dry* clears INT before it raises DEU;
   * the `evaporator_above_target` condition.
4. [TODO] (after 3) Tests (`tests/ha`, simulator), counting PU11 writes:
   * DEU: PU11 becomes the dehumidify setting before DEU. Again: no write.
     PU11 already right: no write at all.
   * INT in summer: the cool setting before INT. DEU added: no write.
   * *Cool* → *Dry* → *Cool*: one write each.
   * INT in winter, *Heat*: no PU11 write. DEU added in winter: dehumidify
     setting.
   * PU05 off: INT alone writes nothing; with DEU the cool setting.
   * Request off, restart, switch on or off: no write.
   * Switch off: never written, and INT is sent at any PU11.
   * PU11 changed on the unit since the last read: the live value decides.
   * PU11 read fails: no PU11 write, request sent, warning. Write fails: same.
   * Request refused by a guard: no PU11 write.
   * Ranges: refused by the entity; a stored value outside is not written.
   * A state of another entry is not restored.
   * `evaporator_above_target`: judged at 5.0 and 7.0 °C, silent at 11 °C, also
     right after the integration changed PU11.
5. [TODO] (with 3) `doc/entity-reference.md` (three entities), `doc/using.md`
   (short section, *What the user has to know*), `doc/water-and-brine.md` (when
   the check judges), READMEs if they list such features, CHANGELOG.
6. [TODO] (after 3, owner, summer) One cooling run with the switch on, then *Dry*.
   PU11 reads the cool setting before the compressor starts and the dehumidify
   setting after *Dry*; the evaporator settles on each. It is the first INT cycle
   on a real unit and can serve [#92](https://github.com/mikopp/homeassistant-innova-hrds/issues/92) as well. Log the supply air after the
   unit, and temperature and humidity around the duct, at 11 °C and, if the duct
   stays dry, at a lower setting: this checks the estimate and the default, and
   gives data for [#123](https://github.com/mikopp/homeassistant-innova-hrds/issues/123).
7. [TODO] Close: per the new-plan skill. Homes: the new ADR,
   `doc/entity-reference.md`, `doc/using.md`, CHANGELOG, a `T` row in
   `UNIT_EVIDENCE.md` §2; close #101.

## Scope

PU11 is checked only when Home Assistant raises DEU or INT. Not covered:

* Requests from the display, the terminals or the unit's own room logic. INT
  from them cannot be read, so a DEU from Home Assistant beside such an INT uses
  the dehumidify setting.
* What changes under a request that is already on: the season, PU05, a Modbus
  enable, or PU11 itself. The next request from Home Assistant checks again.
* Changing PU11 to control the humidity (field report in #101): that would mean
  repeated writes (ADR-0023).

[V#7]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_1#894759
[V#106]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#929229
[V#116]: https://www.energiesparhaus.at/forum-hrds-kwl-entfeuchtung-kuehlung-einbau-optimierung-parametrierung/83636_6#930842
