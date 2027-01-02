"""Limits, key groups and texts that only the hub's rules are about.

Entities, options and everything an entity change touches stay in ``const.py``;
this module imports from it, never the reverse.
"""

from __future__ import annotations

from typing import Dict

from .const import (
    C_DEHUM_DIFFERENTIAL,
    C_DEHUMIDIFY,
    C_ENABLE_DEHUM_BMS,
    C_ENABLE_INT_BMS,
    C_ENABLE_ONOFF_BMS,
    C_ENABLE_ONOFF_DISPLAY,
    C_HUMIDITY_SETPOINT,
    C_INTEGRATION_REQUEST,
    C_PROBE_SOURCE,
    C_SUMMER_SETPOINT,
    C_SUMMER_SETPOINT_MAX,
    C_SUMMER_SETPOINT_MIN,
    C_UNIT_ON_OFF,
    C_WINTER_SETPOINT,
    C_WINTER_SETPOINT_MAX,
    C_WINTER_SETPOINT_MIN,
    ROOM_HUMIDITY_PROBE_INPUT,
    ROOM_TEMP_PROBE_INPUT,
)

# ------------------------------------------------------------------
# Device identity (ADR-0009)
# ------------------------------------------------------------------
# FC 43/14 (Read Device Identification) as reported by a real HRDS+ 30:
# vendor "EVCO", product code "EPB9ORSINDEU", revision "V01.00.09.02". The
# controller is an EVCO board, so the vendor is a hard requirement. The product
# code is matched on its family prefix only; it was seen on a single unit.
EXPECTED_VENDOR = "EVCO"
EXPECTED_PRODUCT_PREFIX = "EPB9"

# ------------------------------------------------------------------
# Reading (ADR-0011, ADR-0018)
# ------------------------------------------------------------------
# Maximum registers per Modbus request and the largest gap we will bridge when
# grouping scattered addresses into a single block read. Modbus allows 125, and
# a real HRDS+ answered 120, but an earlier 120-register read through a gateway
# got no reply at all, while 10-register reads covered the whole map. A higher
# cap saves only about 3 of 30 requests per poll. The hub halves this further
# if a block goes unanswered but a single register does (``_shrink_blocks``).
C_MAX_BLOCK = 10
C_MAX_GAP = 8
# An unwired or failed analog input reads as a value in this raw (unsigned)
# window instead of a temperature: 0x8004 was observed on every missing probe
# and 0x7FFA next to them. Decoded as INT16 these are about -3276 degC, which
# is never a real reading, so they mean "no value".
PROBE_SENTINEL_LOW = 0x7FF0
PROBE_SENTINEL_HIGH = 0x800F


def is_probe_sentinel(raw_word: int) -> bool:
    """True if an unsigned register word is the "no probe / failed" marker."""
    return PROBE_SENTINEL_LOW <= raw_word <= PROBE_SENTINEL_HIGH


# ------------------------------------------------------------------
# Requests and the Modbus enables (ADR-0012, ADR-0022, ADR-0024)
# ------------------------------------------------------------------
# The unit acts on a Modbus request only while its "by BMS" enable is on
# (PH02 on/off, PH28 dehumidify, PH27 integration; handbook 6.1). The enables
# are the user's: the integration never writes them by itself. With one off,
# Home Assistant refuses that operation and only observes it.
MODBUS_ENABLE_FOR: Dict[str, str] = {
    C_UNIT_ON_OFF: C_ENABLE_ONOFF_BMS,
    C_DEHUMIDIFY: C_ENABLE_DEHUM_BMS,
    C_INTEGRATION_REQUEST: C_ENABLE_INT_BMS,
}
BMS_ENABLE_KEYS = tuple(MODBUS_ENABLE_FOR.values())
MODBUS_DISABLED_MESSAGES: Dict[str, str] = {
    C_UNIT_ON_OFF: (
        "Switching the unit on or off over Modbus is disabled on the unit "
        "(PH02). Turn on 'Enable on/off via Modbus (PH02)' on the setup device "
        "to switch it from Home Assistant."
    ),
    C_DEHUMIDIFY: (
        "The dehumidify request over Modbus is disabled on the unit (PH28). "
        "Turn on 'Enable dehumidify (DEU) via Modbus (PH28)' on the setup "
        "device to request it from Home Assistant."
    ),
    C_INTEGRATION_REQUEST: (
        "The integration request (cool in summer, heat in winter) over Modbus "
        "is disabled on the unit (PH27). Turn on 'Enable integration (INT) via "
        "Modbus (PH27)' on the setup device to request it from Home Assistant."
    ),
}
# Requests that make the unit do something. They are refused until the user
# turns on "Allow operational requests"; switching things OFF and all
# configuration writes always go through.
OPERATIONAL_KEYS = (C_UNIT_ON_OFF, C_DEHUMIDIFY, C_INTEGRATION_REQUEST)
# Unit status while something other than the Modbus OFF holds the unit off.
OFF_BY_OTHER_SOURCE = (
    "off_by_display",
    "off_by_di",
    "off_by_scheduler",
    "off_by_rtc",
)
# The request switches among them mean "what was commanded". The unit mirrors a
# request into its register late (seen: OFF read back as ON for several polls),
# so after a write the hub shows the command until the read-back agrees, and
# re-reads just that register at these offsets (seconds after the write). The
# last one is the cap: a request still unconfirmed then shows the unit's value.
# The Modbus enables are here too: what may be requested follows them at once.
# The fan setpoint is not here: fan and climate report what the unit does.
PENDING_KEYS = (C_UNIT_ON_OFF, C_DEHUMIDIFY, C_INTEGRATION_REQUEST, *BMS_ENABLE_KEYS)
PENDING_RECHECK_SECONDS = (3, 6, 12, 25)

# ------------------------------------------------------------------
# Running without a display (ADR-0010)
# ------------------------------------------------------------------
# Settings that must hold when no CNU2 display is fitted: {key: (decoded, raw)}.
# Without them the unit sits OFF-by-display and expects room T/H from a display
# that is not there (handbook section 5.1). Re-asserted by the hub.
HEADLESS_SETTINGS: Dict[str, tuple[str, int]] = {
    C_ENABLE_ONOFF_DISPLAY: ("off", 0),
    C_PROBE_SOURCE: ("none_or_external", 0),
}
# A required setting the unit does not keep is written this many polls in a
# row, then left alone (the setup check keeps reporting it). The unit's
# parameters live in EEPROM, which wears with every write.
REQUIRED_SETTING_MAX_WRITES = 3

# ------------------------------------------------------------------
# Setpoints that need a room probe (ADR-0011)
# ------------------------------------------------------------------
# Shown on the main device only when a room probe can make them act: without
# one the unit ignores its setpoints, and Home Assistant must do the control.
TEMPERATURE_TARGET_KEYS = frozenset(
    {
        C_SUMMER_SETPOINT,
        C_WINTER_SETPOINT,
        C_SUMMER_SETPOINT_MIN,
        C_SUMMER_SETPOINT_MAX,
        C_WINTER_SETPOINT_MIN,
        C_WINTER_SETPOINT_MAX,
    }
)
HUMIDITY_TARGET_KEYS = frozenset({C_HUMIDITY_SETPOINT, C_DEHUM_DIFFERENTIAL})
# HA02 / HA03 options that put a room probe on AI2 / AI3.
ROOM_TEMP_PROBE_CODES = frozenset(v for k, v in ROOM_TEMP_PROBE_INPUT.items() if k)
ROOM_HUMIDITY_PROBE_CODES = frozenset(
    v for k, v in ROOM_HUMIDITY_PROBE_INPUT.items() if k
)

# ------------------------------------------------------------------
# Limits of the brine guard and the checks (ADR-0013, ADR-0014)
# ------------------------------------------------------------------
BRINE_GUARD_MAX_AGE_HOURS = 24
# A winter setpoint (SEtH) minus dead band (PF12) below this never makes the
# unit heat in a lived-in room: the lowest winter setpoint the integration
# offers. The setup check then stops reporting the unit's own heating.
AUTO_HEATING_NEGLIGIBLE_BELOW = 5.0
# Water check "evaporator_above_target", from the handbook's commissioning check
# (8.2): after 10 minutes of compressor operation while dehumidifying the
# evaporator should settle at 5 to 7 degC. Only judged while PU11 is in
# EVAPORATOR_DEHUMIDIFY_RANGE.
EVAPORATOR_CHECK_MAX = 7.0  # degC; PU11 + PU12 when that is higher
EVAPORATOR_CHECK_RUN_SECONDS = 600
# Our choice, not the handbook's: how long it must read too warm without a
# break, so that one reading (e.g. taken across a compressor stop) is not enough.
EVAPORATOR_CHECK_WARM_SECONDS = 120

# ------------------------------------------------------------------
# Setup check
# ------------------------------------------------------------------
# What to do about each setup issue slug (Setup check `issues`), shown as the
# `to_fix` attribute: {slug: (English, German)}.
SETUP_ISSUE_TEXTS: Dict[str, tuple[str, str]] = {
    "headless_settings_pending": (
        "Settings for running without a display not set yet (PH01, HA00): written on the next poll",
        "Einstellungen für Betrieb ohne Display noch nicht gesetzt (PH01, HA00): werden bei der nächsten Abfrage geschrieben",
    ),
    "unit_off_by_digital_input": (
        "Unit held off by the remote on/off contact: close it or set HB03",
        "Gerät durch den Fern-Ein/Aus-Kontakt ausgeschaltet: Kontakt schließen oder HB03 anpassen",
    ),
    "unit_waiting_for_first_on": (
        "The unit still shows 'off by display' although no display is used: it "
        "keeps that stored OFF until the first Modbus ON. Turn on 'Enable on/off "
        "via Modbus (PH02)' and 'Allow operational requests', then switch on "
        "'Unit on/off request' once on the main device",
        "Das Gerät zeigt noch 'Aus durch Display', obwohl kein Display genutzt "
        "wird: es behält dieses gespeicherte AUS bis zum ersten Modbus-EIN. "
        "'Ein/Aus über Modbus freigeben (PH02)' und 'Betriebsanforderungen "
        "erlauben' einschalten, dann auf dem Hauptgerät einmal 'Gerät "
        "Ein/Aus-Anforderung' einschalten",
    ),
    "unit_off_by_scheduler": (
        "Unit held off by a time program: turn off 'Time programs enabled' (PH03)",
        "Gerät durch ein Zeitprogramm ausgeschaltet: 'Zeitprogramme' (PH03) ausschalten",
    ),
    "unit_off_by_clock": (
        "Unit held off by the internal clock: turn off 'Time programs enabled' (PH03)",
        "Gerät durch die interne Uhr ausgeschaltet: 'Zeitprogramme' (PH03) ausschalten",
    ),
    "unit_off_by_display": (
        "Unit switched off by the display: switch it on at the display",
        "Gerät am Display ausgeschaltet: am Display einschalten",
    ),
    "room_temperature_probe_missing": (
        "Room temperature probe expected but not wired: set 'T/H probe temperature input' (HA02) to Unused, or wire the probe",
        "Raumtemperaturfühler erwartet, aber nicht angeschlossen: HA02 auf 'Nicht verwendet' setzen oder Fühler anschließen",
    ),
    "room_humidity_probe_missing": (
        "Room humidity probe expected but not wired: set 'T/H probe humidity input' (HA03) to Unused, or wire the probe",
        "Raumfeuchtefühler erwartet, aber nicht angeschlossen: HA03 auf 'Nicht verwendet' setzen oder Fühler anschließen",
    ),
    "probe_input_unrecognised": (
        "A probe input (HA02/HA03) holds an unknown code: pick an option or check the wiring",
        "Ein Fühlereingang (HA02/HA03) hat einen unbekannten Code: Option wählen oder Verdrahtung prüfen",
    ),
    "time_programs_enabled": (
        "Time programs may switch the unit off: turn off 'Time programs enabled' (PH03) for Modbus-only control",
        "Zeitprogramme können das Gerät ausschalten: für reine Modbus-Steuerung 'Zeitprogramme' (PH03) ausschalten",
    ),
    "temperature_unit_fahrenheit": (
        "The unit is set to Fahrenheit: set 'Temperature unit' (PH05) to Celsius",
        "Das Gerät steht auf Fahrenheit: 'Temperatureinheit' (PH05) auf Celsius stellen",
    ),
    "water_pump_output_not_configured": (
        "Relay K5 (water valve / pump) is not configured: check HD05 and the wiring",
        "Relais K5 (Wasserventil/Pumpe) ist nicht konfiguriert: HD05 und Verdrahtung prüfen",
    ),
    "winter_dehumidify_on_brine": (
        "Brine circuit without a temperature guard allows winter dehumidifying (coil can freeze): set 'Winter dehumidification' (PU02) to Disabled or configure a brine guard",
        "Solekreis ohne Temperaturwächter erlaubt Winter-Entfeuchtung (Register kann einfrieren): 'Winter-Entfeuchtung' (PU02) deaktivieren oder Soleüberwachung einrichten",
    ),
    "unit_heats_on_its_own": (
        "In winter the unit heats on its own when the room falls below its winter setpoint minus PF12 (see 'Unit heats on its own'), whatever 'Allow winter heating' says. Accept it by turning that option on, or stop it: lower 'Winter setpoint minimum' and then the winter setpoint to 5 °C, or switch the unit off in winter",
        "Im Winter heizt das Gerät selbständig, sobald der Raum unter den Winter-Sollwert minus PF12 fällt (siehe 'Gerät heizt selbständig'), unabhängig von 'Heizen im Winter erlauben'. Akzeptieren: diese Option einschalten. Verhindern: 'Winter-Sollwert Minimum' und danach den Winter-Sollwert auf 5 °C senken, oder das Gerät im Winter ausschalten",
    ),
    "unit_heats_on_its_own_on_brine": (
        "On a brine circuit the unit cannot heat, yet in winter its room-temperature logic still raises an integration request and pumps cold brine through the register when the room falls below its winter setpoint minus PF12: lower 'Winter setpoint minimum' and then the winter setpoint to 5 °C, or switch the unit off in winter",
        "Am Solekreis kann das Gerät nicht heizen, stellt aber im Winter trotzdem eine Integrationsanforderung und pumpt kalte Sole durch das Register, sobald der Raum unter den Winter-Sollwert minus PF12 fällt: 'Winter-Sollwert Minimum' und danach den Winter-Sollwert auf 5 °C senken, oder das Gerät im Winter ausschalten",
    ),
    "winter_heating_without_integration": (
        "'Allow winter heating' is on, but the unit has no integration function (PG02 = 0) and cannot heat: turn the option off",
        "'Heizen im Winter erlauben' ist an, aber das Gerät hat keine Integrationsfunktion (PG02 = 0) und kann nicht heizen: Option ausschalten",
    ),
}
