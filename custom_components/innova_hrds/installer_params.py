"""Installer-menu parameters, exposed on the "installer" child device.

Address, scale, range and unit of each are in registers.py, the names in
translations/*.json (`inst_<code>`). The rows follow the sections of
doc/references/MODBUS_REGISTERS.md §6 to §8 (tests/wiring_check.py).

Where the vendor gives a tighter safe limit than the controller, VENDOR_LIMITS
has it: PU11 from 5 to 12 °C (the controller accepts 0 to 68); PE07 and PE22 from
46 to 69.5 % (0 to 100), just above the start speed up to the design limit; PE06
and PE21 from 20 to 40 % (0 to 100).

Parameters that already have an entity of their own (setup or configuration)
are not repeated here. Parameters the HRDS+ does not use have no row (ADR-0042);
they are in doc/references/MODBUS_REGISTERS_UNUSED.md. Registers above 1900 (PT05-PT11
test relays, display backlight/LED/icon PH31-PH35) are left out: none of them is
needed on the HRDS+ (ADR-0017). Deliberately left out altogether: passwords (PSd*),
PH15 "restore factory defaults" and PH18 "clear alarm history".

Each row: (code, kind, enabled by default).

kind: "n" writable number, "s" writable 0/1 switch, "r" read-only sensor.
Read-only rows are things that must not be changed from Home Assistant: the
serial/CAN link settings (changing them cuts the connection), the refrigerant, the compressor safety-time bypass and test mode,
and PE27/PE28, fixed values matched to the compressor (the vendor asks to allow
no changes).
Disabled by default: rows greyed out in the handbook that a used function or an
optional probe or contact still depends on, and rows that need extra wiring.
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
    ("PM04", "r", True),
    ("PM21", "r", False),
    ("PM80", "n", True),
    ("PM81", "n", False),
    ("PM82", "n", True),
    ("PM83", "n", False),
    ("PM84", "n", False),
    ("PM86", "n", True),
    ("PM88", "n", False),
    ("PM92", "n", True),
    # --- §7.1 Control (PC) ---
    ("PC05", "n", True),
    ("PC06", "n", False),
    ("PC07", "n", True),
    ("PC08", "n", True),
    ("PC09", "n", False),
    ("PC10", "n", False),
    # --- §7.2 Fans (PF) ---
    ("PF08", "n", False),
    ("PF11", "n", True),
    ("PF12", "n", True),
    ("PF13", "n", False),
    ("PF23", "n", False),
    ("PF26", "n", True),
    ("PF31", "n", True),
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
    ("PE21", "n", True),
    ("PE22", "n", True),
    ("PE24", "n", True),
    ("PE25", "n", True),
    ("PE26", "n", True),
    ("PE27", "r", True),
    ("PE28", "r", True),
    ("PE30", "n", True),
    ("PE32", "n", True),
    ("PE33", "s", True),
    # --- §7.4 Water valves (Pb) ---
    ("Pb01", "n", True),
    ("Pb02", "n", True),
    ("Pb03", "n", True),
    ("Pb07", "n", True),
    ("Pb08", "n", True),
    # --- §7.5 Dehumidification (PU) ---
    ("PU03", "s", True),
    ("PU08", "n", True),
    ("PU09", "s", True),
    ("PU10", "n", True),
    ("PU11", "n", True),
    ("PU12", "n", True),
    # --- §7.8 Protection and alarm settings (PA) ---
    ("PA01", "s", True),
    ("PA03", "n", True),
    ("PA04", "n", False),
    ("PA05", "n", False),
    ("PA16", "n", True),
    ("PA17", "n", True),
    ("PA18", "n", True),
    ("PA19", "n", True),
    ("PA21", "n", True),
    ("PA30", "n", True),
    ("PA31", "n", True),
    ("PA32", "n", True),
    ("PA35", "n", True),
    ("PA36", "n", True),
    ("PA42", "n", True),
    ("PA43", "n", True),
    ("PA44", "n", True),
    ("PA45", "n", True),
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
    ("PH26", "r", True),
    # --- §7.10 Test mode (PT); read-only: the unit's own outputs are not overridden ---
    ("PT01", "r", False),
    ("PT02", "r", False),
    ("PT03", "r", False),
    ("PT04", "r", False),
    # --- §8.2 Analog inputs (HA); I/O allocation is read-only ---
    ("HA01", "r", True),
    ("HA04", "r", True),
    ("HA05", "r", True),
    ("HA06", "r", True),
    ("HA07", "r", True),
    # --- §8.3 Digital inputs (HB) ---
    ("HB01", "r", True),
    ("HB02", "r", True),
    # --- §8.4 Analog outputs (HC) ---
    ("HC01", "r", True),
    ("HC02", "r", True),
    ("HC03", "r", True),
    # --- §8.5 Digital outputs (HD) ---
    ("HD02", "r", True),
    ("HD03", "r", True),
    ("HD04", "r", True),
    ("HD05", "r", True),
    ("HD06", "r", True),
]


def installer_key(code: str) -> str:
    return INSTALLER_PREFIX + code.lower()
