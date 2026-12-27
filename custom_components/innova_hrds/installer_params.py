"""Installer-menu parameters, exposed on the "installer" child device.

Addresses, scales and ranges are those of doc/references/MODBUS_REGISTERS.md
§6 to §8, in its order and under its section headings; the names are in
translations/*.json (`inst_<code>`). tests/wiring_check.py compares all three.
Scaling was checked against a real unit's raw read-back: temperatures,
pressures and rps are x0.1, fan/compressor/damper percentages x0.01, times and
codes x1 (PE16 counts 0.1 s). Where the vendor gives a tighter safe limit
than the controller, the row uses it: PU11 from 5 to 12 °C (the controller
accepts 0 to 68); PE07 and PE22 from 46 to 69.5 % (0 to 100), just above the
start speed up to the design limit; PE06 and PE21 from 20 to 40 % (0 to 100).

Parameters that already have an entity of their own (setup or configuration)
are not repeated here. Registers above 1900 (PT05-PT11 test relays, display
backlight/LED/icon PH31-PH35, external damper PA61/PA62) are not polled: none
of them is used on the HRDS+ and their readability is unverified, and one bad
address would push a whole block onto the slow per-register fallback. Deliberately left out altogether: passwords (PSd*),
PH15 "restore factory defaults" and PH18 "clear alarm history".

Each row: (code, register, kind, factor, min, max, unit, enabled by default).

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

T = 0.1  # temperature, pressure, rps, PE16
P = 0.01  # fan / compressor / damper percentage

INSTALLER_PREFIX = "inst_"

# fmt: off
INSTALLER_PARAMS: list[tuple] = [
    # --- §6 Maintenance menu (level 2) ---
    ("PM00", 1602, "n", 1, 0, 65535, "h", True),
    ("PM01", 1604, "n", 1, 0, 65535, "h", True),
    ("PM02", 1606, "r", 1, 0, 65535, "h", False),
    ("PM03", 1608, "n", 1, 0, 65535, "h", True),
    ("PM04", 1610, "r", 1, 0, 65535, "h", True),
    ("PM21", 1615, "r", 1, 0, 1, None, True),
    ("PM80", 1616, "n", T, -10, 10, "°C", True),
    ("PM81", 1617, "n", T, -10, 10, "°C", True),
    ("PM82", 1618, "n", T, -10, 10, "°C", True),
    ("PM83", 1619, "n", T, -10, 10, "°C", False),
    ("PM84", 1620, "n", T, -10, 10, "°C", True),
    ("PM85", 1621, "n", T, -10, 10, "°C", False),
    ("PM86", 1622, "n", 1, -10, 10, "%", True),
    ("PM87", 1623, "n", 1, -100, 100, "ppm", False),
    ("PM88", 1624, "n", 1, -10, 10, "%", False),
    ("PM89", 1625, "r", T, -20, 20, "bar", False),
    ("PM22", 1858, "n", P, 0, 100, "%", False),
    ("PM91", 1864, "n", T, -10, 10, "°C", False),
    ("PM92", 1865, "n", T, -10, 10, "°C", True),
    # --- §7.1 Control (PC) ---
    ("PC01", 1627, "s", 1, 0, 1, None, False),
    ("PC02", 1628, "n", 1, 0, 999, "min", False),
    ("PC03", 1629, "n", 1, 1, 30, "min", False),
    ("PC04", 1630, "s", 1, 0, 1, None, False),
    ("PC05", 1631, "n", 1, 0, 2, None, True),
    ("PC06", 1632, "n", 1, 0, 1, None, True),
    ("PC07", 1633, "n", T, 0, 70, "°C", True),
    ("PC08", 1634, "n", T, 0, 70, "°C", True),
    ("PC09", 1635, "n", T, 0, 70, "°C", True),
    ("PC10", 1636, "n", T, 0, 70, "°C", True),
    # --- §7.2 Fans (PF) ---
    ("PF02", 1639, "n", 1, 0, 999, "s", False),
    ("PF04", 1641, "s", 1, 0, 1, None, False),
    ("PF05", 1642, "n", P, 0, 100, "%", False),
    ("PF08", 1645, "n", P, 0, 100, "%", True),
    ("PF11", 1648, "n", 1, 1, 100, "%", True),
    ("PF12", 1649, "n", T, 0, 20, "°C", True),
    ("PF13", 1650, "n", 1, 1, 100, "s", True),
    ("PF15", 1652, "n", 1, 1, 9999, "ppm", False),
    ("PF16", 1653, "n", 1, 1, 9999, "ppm", False),
    ("PF17", 1654, "n", 1, 1, 9999, "ppm", False),
    ("PF18", 1655, "n", 1, 0, 1000, "ppm", False),
    ("PF19", 1656, "n", 1, 1, 100, "s", False),
    ("PF20", 1657, "n", P, 0, 100, "%", False),
    ("PF21", 1658, "n", 1, 1, 100, "s", False),
    ("PF23", 1660, "n", P, 0, 100, "%", True),
    ("PF26", 1637, "n", P, 0, 100, "%", True),
    ("PF29", 1854, "n", P, 0, 100, "%", False),
    ("PF30", 1855, "n", P, 0, 100, "%", False),
    ("PF31", 1856, "n", 1, 0, 2, None, True),
    ("PF32", 1857, "n", P, 0, 100, "%", False),
    ("PF33", 1862, "n", P, 0, 100, "%", False),
    ("PF34", 1863, "n", P, 0, 100, "%", False),
    # --- §7.3 Compressor (PE) ---
    ("PE01", 1663, "n", 1, 0, 999, "s", True),
    ("PE02", 1664, "n", 1, 0, 999, "s", True),
    ("PE03", 1665, "n", 1, 0, 999, "s", True),
    ("PE04", 1666, "n", 1, 0, 999, "s", True),
    ("PE05", 1667, "r", 1, 0, 1, None, True),
    ("PE06", 1668, "n", P, 20, 40, "%", True),
    ("PE07", 1669, "n", P, 46, 69.5, "%", True),
    ("PE08", 1670, "n", P, 1, 100, "%", True),
    ("PE09", 1671, "n", 1, 1, 100, "s", True),
    ("PE10", 1672, "n", 1, 1, 99, "h", False),
    ("PE11", 1673, "n", T, -15, 70, "°C", False),
    ("PE12", 1674, "n", 1, 1, 99, "min", False),
    ("PE13", 1675, "n", 1, 0, 15, "min", False),
    ("PE14", 1676, "n", 1, 0, 2, None, False),
    ("PE15", 1677, "n", T, -15, 70, "°C", False),
    ("PE16", 1678, "n", T, 0, 99.9, "s", False),
    ("PE17", 1679, "n", T, 16, 42, "bar", True),
    ("PE18", 1680, "n", T, 0.1, 10, "bar", True),
    ("PE19", 1681, "n", P, 0, 100, "%", True),
    ("PE20", 1682, "n", 1, 1, 999, "s", True),
    ("PE21", 1851, "n", P, 20, 40, "%", True),
    ("PE22", 1871, "n", P, 46, 69.5, "%", True),
    ("PE24", 1879, "n", T, 0, 20, "rps", True),
    ("PE25", 1880, "n", T, 0, 20, "rps", True),
    ("PE26", 1881, "n", T, 0, 20, "rps", True),
    ("PE27", 1882, "r", 1, 0, 200, "rps", True),
    ("PE28", 1883, "r", 1, 0, 200, "rps", True),
    ("PE30", 1885, "n", 1, 0, 255, "s", True),
    ("PE31", 1886, "n", 1, 0, 255, "s", False),
    ("PE32", 1887, "n", 1, 0, 255, "min", True),
    ("PE33", 1888, "s", 1, 0, 1, None, True),
    # --- §7.4 Water valves (Pb) ---
    ("Pb01", 1683, "n", 1, 0, 999, "s", True),
    ("Pb02", 1684, "n", 1, 1, 999, "s", True),
    ("Pb03", 1685, "n", 1, 1, 99, "min", True),
    ("Pb04", 1686, "n", T, 0, 30, "°C", False),
    ("Pb05", 1687, "n", T, 0.1, 20, "°C", False),
    ("Pb06", 1688, "n", 1, 0, 60, "min", False),
    ("Pb07", 1849, "n", 1, 1, 999, "s", True),
    ("Pb08", 1850, "n", 1, 1, 99, "min", True),
    # --- §7.5 Dehumidification (PU) ---
    ("PU03", 1690, "s", 1, 0, 1, None, True),
    ("PU04", 1691, "s", 1, 0, 1, None, True),
    ("PU08", 1695, "n", T, 0, 30, "°C", True),
    ("PU09", 1696, "s", 1, 0, 1, None, True),
    ("PU10", 1697, "n", 1, 0, 240, "min", True),
    ("PU11", 1873, "n", T, 5, 12, "°C", True),
    ("PU12", 1874, "n", T, 0.1, 18, "°C", True),
    # --- §7.6 Dampers (PS) ---
    ("PS02", 1699, "n", 1, 0, 9999, "s", False),
    ("PS04", 1701, "n", P, 0, 100, "%", False),
    ("PS05", 1702, "n", P, 0, 100, "%", False),
    ("PS06", 1703, "n", T, 0, 20, "°C", False),
    ("PS07", 1704, "n", T, 0, 20, "°C", False),
    ("PS08", 1705, "n", P, 1, 100, "%", False),
    ("PS09", 1706, "n", 1, 1, 100, "s", False),
    # --- §7.7 Heat recovery (Pr); not used on the HRDS+ ---
    ("Pr01", 1707, "n", T, 0, 20, "°C", False),
    ("Pr02", 1708, "n", T, 0, 20, "°C", False),
    ("Pr03", 1709, "n", T, -15, 70, "°C", False),
    ("Pr04", 1710, "n", T, 0, 20, "°C", False),
    ("Pr05", 1711, "n", 1, 1, 99, "min", False),
    ("Pr06", 1712, "n", T, -15, 70, "°C", False),
    ("Pr07", 1713, "n", T, 0, 20, "°C", False),
    ("Pr08", 1714, "n", P, 0, 100, "%", False),
    ("Pr09", 1715, "n", 1, 1, 100, "s", False),
    ("Pr10", 1716, "n", 1, 1, 2000, "Hz", False),
    # --- §7.8 Protection and alarm settings (PA) ---
    ("PA01", 1717, "s", 1, 0, 1, None, True),
    ("PA02", 1718, "s", 1, 0, 1, None, True),
    ("PA03", 1719, "n", 1, 0, 2, None, True),
    ("PA04", 1720, "n", 1, 0, 240, "s", True),
    ("PA05", 1721, "n", 1, 0, 2, None, True),
    ("PA06", 1722, "n", 1, 0, 999, "s", True),
    ("PA07", 1723, "n", 1, 0, 999, "s", True),
    ("PA08", 1724, "n", 1, 0, 2, None, True),
    ("PA09", 1725, "n", 1, 0, 999, "s", True),
    ("PA10", 1726, "n", 1, 0, 999, "s", True),
    ("PA11", 1727, "n", 1, 0, 5, None, True),
    ("PA12", 1728, "n", 1, 0, 2, None, True),
    ("PA13", 1729, "n", 1, 0, 999, "s", True),
    ("PA14", 1730, "n", 1, 0, 2, None, True),
    ("PA15", 1731, "n", 1, 0, 2, None, True),
    ("PA16", 1732, "n", 1, 1, 999, "s", True),
    ("PA17", 1733, "n", T, 0.1, 10, "°C", True),
    ("PA18", 1734, "n", 1, 0, 2, None, True),
    ("PA19", 1735, "n", 1, 0, 100, "%", True),
    ("PA21", 1737, "n", 1, 0, 60, "min", True),
    ("PA22", 1738, "n", 1, 0, 99, None, True),
    ("PA23", 1739, "n", 1, 0, 999, "s", True),
    ("PA24", 1740, "n", 1, 0, 999, "s", True),
    ("PA25", 1741, "n", 1, 0, 9999, "rpm", True),
    ("PA26", 1742, "n", 1, 0, 2, None, True),
    ("PA27", 1743, "n", 1, 0, 999, "s", True),
    ("PA28", 1744, "n", 1, 0, 2, None, True),
    ("PA29", 1745, "n", 1, 0, 2, None, True),
    ("PA30", 1746, "n", 1, 0, 999, "s", True),
    ("PA31", 1747, "n", 1, 0, 999, "s", True),
    ("PA32", 1748, "n", 1, 0, 5, None, True),
    ("PA33", 1749, "n", T, 16, 45, "bar", True),
    ("PA34", 1750, "n", T, 0.1, 10, "bar", True),
    ("PA35", 1751, "n", 1, 0, 5, None, True),
    ("PA36", 1752, "n", 1, 0, 2, None, True),
    ("PA37", 1753, "n", 1, 0, 999, "s", True),
    ("PA38", 1754, "n", T, 70, 140, "°C", True),
    ("PA39", 1755, "n", T, 10, 30, "°C", True),
    ("PA40", 1756, "n", 1, 0, 5, None, True),
    ("PA41", 1757, "n", 1, 0, 2, None, True),
    ("PA42", 1758, "n", 1, 0, 999, "s", True),
    ("PA43", 1759, "n", T, 0, 20, "°C", True),
    ("PA44", 1760, "n", T, 0.1, 10, "°C", True),
    ("PA45", 1761, "n", 1, 0, 2, None, True),
    ("PA46", 1762, "n", 1, 0, 1, None, False),
    ("PA47", 1763, "n", 1, 0, 2, None, False),
    ("PA48", 1764, "n", 1, 0, 999, "s", True),
    ("PA49", 1765, "n", 1, 0, 2, None, True),
    ("PA50", 1766, "n", 1, 0, 999, "s", True),
    ("PA51", 1767, "n", 1, 0, 2, None, True),
    ("PA52", 1768, "s", 1, 0, 1, None, True),
    ("PA53", 1769, "n", 1, 0, 2, None, True),
    ("PA55", 1771, "n", 1, 0, 2, None, False),
    ("PA56", 1772, "n", 1, 0, 2, None, False),
    ("PA57", 1876, "n", 1, 0, 1, None, True),
    ("PA58", 1877, "n", 1, 0, 999, "min", True),
    ("PA59", 1891, "n", 1, 0, 1, None, True),
    ("PA60", 1896, "n", 1, 0, 9999, "s", True),
    # --- §7.9 Other: Modbus link, enables, limits and display (PH) ---
    ("PH04", 1780, "n", 1, 0, 1, None, True),
    ("PH06", 1782, "r", 1, 0, 1, None, True),
    ("PH07", 1783, "n", T, -15, 70, "°C", True),
    ("PH08", 1784, "n", T, -15, 70, "°C", True),
    ("PH09", 1785, "n", T, -15, 70, "°C", True),
    ("PH10", 1786, "n", T, -15, 70, "°C", True),
    ("PH11", 1773, "r", 1, 1, 247, None, True),
    ("PH12", 1774, "r", 1, 0, 7, None, True),
    ("PH13", 1775, "r", 1, 0, 2, None, True),
    ("PH14", 1776, "r", 1, 0, 1, None, True),
    ("PH16", 1788, "r", 1, 1, 4, None, False),
    ("PH17", 1789, "r", 1, 1, 127, None, False),
    ("PH19", 1791, "r", 1, 0, 9999, None, False),
    ("PH20", 1792, "r", 1, 0, 9999, None, False),
    ("PH21", 1793, "r", T, 0, 87, "bar", False),
    ("PH22", 1794, "r", T, 0, 87, "bar", False),
    ("PH23", 1795, "s", 1, 0, 1, None, False),
    ("PH24", 1866, "r", T, 0, 87, "bar", False),
    ("PH25", 1867, "r", T, 0, 87, "bar", False),
    ("PH26", 1868, "r", 1, 0, 19, None, True),
    # --- §7.10 Test mode (PT); read-only: the unit's own outputs are not overridden ---
    ("PT01", 1897, "r", 1, 0, 1, None, False),
    ("PT02", 1898, "r", P, 0, 100, "%", False),
    ("PT03", 1899, "r", P, 0, 100, "%", False),
    ("PT04", 1900, "r", P, 0, 100, "%", False),
    # --- §8.1 Configuration (PG) ---
    ("PG04", 1800, "r", 1, 0, 2, None, False),
    ("PG05", 1801, "r", 1, 0, 1, None, False),
    # --- §8.2 Analog inputs (HA); I/O allocation is read-only ---
    ("HA01", 1804, "r", 1, 0, 60, None, True),
    ("HA04", 1807, "r", 1, 0, 52, None, True),
    ("HA05", 1808, "r", 1, 0, 52, None, True),
    ("HA06", 1809, "r", 1, 0, 52, None, True),
    ("HA07", 1810, "r", 1, 0, 52, None, True),
    ("HA08", 1811, "r", 1, 0, 52, None, False),
    ("HA09", 1812, "r", 1, 0, 52, None, False),
    ("HA10", 1813, "r", 1, 0, 60, None, False),
    ("HA11", 1814, "r", 1, 0, 60, None, False),
    ("HA12", 1815, "r", 1, 0, 52, None, False),
    ("HA13", 1816, "r", 1, 0, 52, None, False),
    ("HA14", 1817, "r", 1, 0, 52, None, False),
    ("HA15", 1818, "r", 1, 0, 52, None, False),
    ("HA16", 1819, "r", 1, 0, 52, None, False),
    ("HA17", 1820, "r", 1, 0, 52, None, False),
    ("HA18", 1821, "r", 1, 0, 52, None, False),
    # --- §8.3 Digital inputs (HB) ---
    ("HB01", 1822, "r", 1, 0, 46, None, True),
    ("HB02", 1823, "r", 1, 0, 46, None, True),
    ("HB05", 1826, "r", 1, 0, 46, None, False),
    ("HB06", 1827, "r", 1, 0, 46, None, False),
    ("HB07", 1828, "r", 1, 0, 46, None, False),
    # --- §8.4 Analog outputs (HC) ---
    ("HC01", 1829, "r", 1, 0, 7, None, True),
    ("HC02", 1830, "r", 1, 0, 7, None, True),
    ("HC03", 1831, "r", 1, 0, 7, None, True),
    ("HC05", 1833, "r", 1, 0, 7, None, False),
    ("HC06", 1834, "r", 1, 0, 7, None, False),
    ("HCF1", 1835, "r", 1, 10, 2000, "Hz", False),
    ("HCF2", 1836, "r", 1, 10, 2000, "Hz", False),
    ("HCF3", 1837, "r", 1, 10, 2000, "Hz", False),
    # --- §8.5 Digital outputs (HD) ---
    ("HD02", 1839, "r", 1, 0, 30, None, True),
    ("HD03", 1840, "r", 1, 0, 30, None, True),
    ("HD04", 1841, "r", 1, 0, 30, None, True),
    ("HD05", 1842, "r", 1, 0, 30, None, True),
    ("HD06", 1843, "r", 1, 0, 30, None, True),
    ("HD07", 1844, "r", 1, 0, 30, None, False),
    ("HD08", 1845, "r", 1, 0, 30, None, False),
    ("HD09", 1846, "r", 1, 0, 30, None, False),
    ("HD10", 1847, "r", 1, 0, 30, None, False),
    ("HD11", 1848, "r", 1, 0, 30, None, False),
]
# fmt: on


def installer_key(code: str) -> str:
    return INSTALLER_PREFIX + code.lower()
