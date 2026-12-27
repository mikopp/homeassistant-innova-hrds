"""Installer-menu parameters, exposed on the "installer" child device.

Address, scale, range and unit of each are in registers.py, the names in
translations/*.json (`inst_<code>`). The rows follow the sections of
doc/references/MODBUS_REGISTERS.md §6 to §8 (tests/wiring_check.py).

Where the vendor gives a tighter safe limit than the controller, VENDOR_LIMITS
has it: PU11 from 5 to 12 °C (the controller accepts 0 to 68); PE07 and PE22 from
46 to 69.5 % (0 to 100), just above the start speed up to the design limit; PE06
and PE21 from 20 to 40 % (0 to 100).

Parameters that already have an entity of their own (setup or configuration)
are not repeated here. Registers above 1900 (PT05-PT11 test relays, display
backlight/LED/icon PH31-PH35, external damper PA61/PA62) are not polled: none
of them is used on the HRDS+ and their readability is unverified, and one bad
address would push a whole block onto the slow per-register fallback. Deliberately left out altogether: passwords (PSd*),
PH15 "restore factory defaults" and PH18 "clear alarm history".

Each row: (code, kind, enabled by default).

kind: "n" writable number, "s" writable 0/1 switch, "r" read-only sensor.
Read-only rows are things that must not be changed from Home Assistant: the
serial/CAN link settings (changing them cuts the connection), refrigerant and
pressure-probe calibration, the compressor safety-time bypass and test mode,
and PE27/PE28, fixed values matched to the compressor (the vendor asks to allow
no changes).
Rows the HRDS+ does not use (greyed out in the handbook: return fan, air
quality, heat-recovery defrost, external damper, rotary exchanger, expansion
I/O) or that the vendor says it does not use (PE16, PE31) are created but
disabled by default.
"""

from __future__ import annotations

INSTALLER_PREFIX = "inst_"

# Limits the vendor gives that are tighter than the controller's own range.
VENDOR_LIMITS: dict[str, tuple[float, float]] = {
    "PE06": (20, 40),
    "PE07": (46, 69.5),
    "PE21": (20, 40),
    "PE22": (46, 69.5),
    "PU11": (5, 12),
}

INSTALLER_PARAMS: list[tuple[str, str, bool]] = [
    # --- §6 Maintenance menu (level 2) ---
    ("PM00", "n", True),
    ("PM01", "n", True),
    ("PM02", "r", False),
    ("PM03", "n", True),
    ("PM04", "r", True),
    ("PM21", "r", True),
    ("PM80", "n", True),
    ("PM81", "n", True),
    ("PM82", "n", True),
    ("PM83", "n", False),
    ("PM84", "n", True),
    ("PM85", "n", False),
    ("PM86", "n", True),
    ("PM87", "n", False),
    ("PM88", "n", False),
    ("PM89", "r", False),
    ("PM22", "n", False),
    ("PM91", "n", False),
    ("PM92", "n", True),
    # --- §7.1 Control (PC) ---
    ("PC01", "s", False),
    ("PC02", "n", False),
    ("PC03", "n", False),
    ("PC04", "s", False),
    ("PC05", "n", True),
    ("PC06", "n", True),
    ("PC07", "n", True),
    ("PC08", "n", True),
    ("PC09", "n", True),
    ("PC10", "n", True),
    # --- §7.2 Fans (PF) ---
    ("PF02", "n", False),
    ("PF04", "s", False),
    ("PF05", "n", False),
    ("PF08", "n", True),
    ("PF11", "n", True),
    ("PF12", "n", True),
    ("PF13", "n", True),
    ("PF15", "n", False),
    ("PF16", "n", False),
    ("PF17", "n", False),
    ("PF18", "n", False),
    ("PF19", "n", False),
    ("PF20", "n", False),
    ("PF21", "n", False),
    ("PF23", "n", True),
    ("PF26", "n", True),
    ("PF29", "n", False),
    ("PF30", "n", False),
    ("PF31", "n", True),
    ("PF32", "n", False),
    ("PF33", "n", False),
    ("PF34", "n", False),
    # --- §7.3 Compressor (PE) ---
    ("PE01", "n", True),
    ("PE02", "n", True),
    ("PE03", "n", True),
    ("PE04", "n", True),
    ("PE05", "r", True),
    ("PE06", "n", True),
    ("PE07", "n", True),
    ("PE08", "n", True),
    ("PE09", "n", True),
    ("PE10", "n", False),
    ("PE11", "n", False),
    ("PE12", "n", False),
    ("PE13", "n", False),
    ("PE14", "n", False),
    ("PE15", "n", False),
    ("PE16", "n", False),
    ("PE17", "n", True),
    ("PE18", "n", True),
    ("PE19", "n", True),
    ("PE20", "n", True),
    ("PE21", "n", True),
    ("PE22", "n", True),
    ("PE24", "n", True),
    ("PE25", "n", True),
    ("PE26", "n", True),
    ("PE27", "r", True),
    ("PE28", "r", True),
    ("PE30", "n", True),
    ("PE31", "n", False),
    ("PE32", "n", True),
    ("PE33", "s", True),
    # --- §7.4 Water valves (Pb) ---
    ("Pb01", "n", True),
    ("Pb02", "n", True),
    ("Pb03", "n", True),
    ("Pb04", "n", False),
    ("Pb05", "n", False),
    ("Pb06", "n", False),
    ("Pb07", "n", True),
    ("Pb08", "n", True),
    # --- §7.5 Dehumidification (PU) ---
    ("PU03", "s", True),
    ("PU04", "s", True),
    ("PU08", "n", True),
    ("PU09", "s", True),
    ("PU10", "n", True),
    ("PU11", "n", True),
    ("PU12", "n", True),
    # --- §7.6 Dampers (PS) ---
    ("PS02", "n", False),
    ("PS04", "n", False),
    ("PS05", "n", False),
    ("PS06", "n", False),
    ("PS07", "n", False),
    ("PS08", "n", False),
    ("PS09", "n", False),
    # --- §7.7 Heat recovery (Pr); not used on the HRDS+ ---
    ("Pr01", "n", False),
    ("Pr02", "n", False),
    ("Pr03", "n", False),
    ("Pr04", "n", False),
    ("Pr05", "n", False),
    ("Pr06", "n", False),
    ("Pr07", "n", False),
    ("Pr08", "n", False),
    ("Pr09", "n", False),
    ("Pr10", "n", False),
    # --- §7.8 Protection and alarm settings (PA) ---
    ("PA01", "s", True),
    ("PA02", "s", True),
    ("PA03", "n", True),
    ("PA04", "n", True),
    ("PA05", "n", True),
    ("PA06", "n", True),
    ("PA07", "n", True),
    ("PA08", "n", True),
    ("PA09", "n", True),
    ("PA10", "n", True),
    ("PA11", "n", True),
    ("PA12", "n", True),
    ("PA13", "n", True),
    ("PA14", "n", True),
    ("PA15", "n", True),
    ("PA16", "n", True),
    ("PA17", "n", True),
    ("PA18", "n", True),
    ("PA19", "n", True),
    ("PA21", "n", True),
    ("PA22", "n", True),
    ("PA23", "n", True),
    ("PA24", "n", True),
    ("PA25", "n", True),
    ("PA26", "n", True),
    ("PA27", "n", True),
    ("PA28", "n", True),
    ("PA29", "n", True),
    ("PA30", "n", True),
    ("PA31", "n", True),
    ("PA32", "n", True),
    ("PA33", "n", True),
    ("PA34", "n", True),
    ("PA35", "n", True),
    ("PA36", "n", True),
    ("PA37", "n", True),
    ("PA38", "n", True),
    ("PA39", "n", True),
    ("PA40", "n", True),
    ("PA41", "n", True),
    ("PA42", "n", True),
    ("PA43", "n", True),
    ("PA44", "n", True),
    ("PA45", "n", True),
    ("PA46", "n", False),
    ("PA47", "n", False),
    ("PA48", "n", True),
    ("PA49", "n", True),
    ("PA50", "n", True),
    ("PA51", "n", True),
    ("PA52", "s", True),
    ("PA53", "n", True),
    ("PA55", "n", False),
    ("PA56", "n", False),
    ("PA57", "n", True),
    ("PA58", "n", True),
    ("PA59", "n", True),
    ("PA60", "n", True),
    # --- §7.9 Other: Modbus link, enables, limits and display (PH) ---
    ("PH04", "n", True),
    ("PH06", "r", True),
    ("PH07", "n", True),
    ("PH08", "n", True),
    ("PH09", "n", True),
    ("PH10", "n", True),
    ("PH11", "r", True),
    ("PH12", "r", True),
    ("PH13", "r", True),
    ("PH14", "r", True),
    ("PH16", "r", False),
    ("PH17", "r", False),
    ("PH19", "r", False),
    ("PH20", "r", False),
    ("PH21", "r", False),
    ("PH22", "r", False),
    ("PH23", "s", False),
    ("PH24", "r", False),
    ("PH25", "r", False),
    ("PH26", "r", True),
    # --- §7.10 Test mode (PT); read-only: the unit's own outputs are not overridden ---
    ("PT01", "r", False),
    ("PT02", "r", False),
    ("PT03", "r", False),
    ("PT04", "r", False),
    # --- §8.1 Configuration (PG) ---
    ("PG04", "r", False),
    ("PG05", "r", False),
    # --- §8.2 Analog inputs (HA); I/O allocation is read-only ---
    ("HA01", "r", True),
    ("HA04", "r", True),
    ("HA05", "r", True),
    ("HA06", "r", True),
    ("HA07", "r", True),
    ("HA08", "r", False),
    ("HA09", "r", False),
    ("HA10", "r", False),
    ("HA11", "r", False),
    ("HA12", "r", False),
    ("HA13", "r", False),
    ("HA14", "r", False),
    ("HA15", "r", False),
    ("HA16", "r", False),
    ("HA17", "r", False),
    ("HA18", "r", False),
    # --- §8.3 Digital inputs (HB) ---
    ("HB01", "r", True),
    ("HB02", "r", True),
    ("HB05", "r", False),
    ("HB06", "r", False),
    ("HB07", "r", False),
    # --- §8.4 Analog outputs (HC) ---
    ("HC01", "r", True),
    ("HC02", "r", True),
    ("HC03", "r", True),
    ("HC05", "r", False),
    ("HC06", "r", False),
    ("HCF1", "r", False),
    ("HCF2", "r", False),
    ("HCF3", "r", False),
    # --- §8.5 Digital outputs (HD) ---
    ("HD02", "r", True),
    ("HD03", "r", True),
    ("HD04", "r", True),
    ("HD05", "r", True),
    ("HD06", "r", True),
    ("HD07", "r", False),
    ("HD08", "r", False),
    ("HD09", "r", False),
    ("HD10", "r", False),
    ("HD11", "r", False),
]


def installer_key(code: str) -> str:
    return INSTALLER_PREFIX + code.lower()
