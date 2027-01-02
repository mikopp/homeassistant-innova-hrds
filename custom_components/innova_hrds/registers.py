"""Every Modbus register of the HRDS+, shared by all Python code (ADR-0040).

The integration (``const.py``) and the service scripts (``scripts/``) take address,
access, scale, range and the names of raw values from here; what the integration makes of a
register (entity, options, tighter limits) is in ``const.py`` and
``installer_params.py``. Plain Python without Home Assistant, so a script can use
it on its own.

The order and the section comments are those of
``doc/references/MODBUS_REGISTERS.md``, which also explains each register; at the
end of a section are those the HRDS+ does not use, explained in
``MODBUS_REGISTERS_UNUSED.md`` (kept for backups and dumps, never an entity);
``tests/wiring_check.py`` fails if the two differ. Most registers are not entities:
being listed here does not make one readable or safe to write.
"""

from __future__ import annotations

import re
from typing import NamedTuple


class Register(NamedTuple):
    """One register."""

    address: int  # decimal PDU address, no offset
    name: str  # as in the Modbus manual
    access: str  # "r": input register (FC 04), "rw": holding register (FC 03/06/16)
    factor: float  # value = raw * factor
    signed: bool  # INT16, otherwise UINT16
    # Range the controller accepts, already scaled; None if it is not a number range.
    # Not a safe range for the HRDS+: tighter limits are in VENDOR_LIMITS.
    low: float | None
    high: float | None
    unit: str | None

    @property
    def writable(self) -> bool:
        return self.access == "rw"

    @property
    def base_name(self) -> str:
        """The name without the word of a 32-bit value."""
        return self.name.removesuffix(" (Low)").removesuffix(" (High)")

    @property
    def high_word(self) -> bool:
        """Second word of a 32-bit value; the register before has the rest."""
        return self.name.endswith(" (High)")

    @property
    def words(self) -> int:
        """Registers the value takes: 2 for the low word of a 32-bit value."""
        return 2 if self.name.endswith(" (Low)") else 1

    @property
    def time(self) -> bool:
        """A time of day in seconds."""
        return self.high == 24 * 3600 - 1

    @property
    def raw_limits(self) -> tuple[int, int] | None:
        """The range as the register holds it."""
        if self.low is None or self.high is None:
            return None
        return round(self.low / self.factor), round(self.high / self.factor)

    @property
    def values(self) -> dict[int, str]:
        """The meaning of the raw values of an enum, empty for a number."""
        if _BAND.fullmatch(self.name):
            return BAND_VALUES
        return VALUES.get(self.code or self.name, {})

    @property
    def closed(self) -> bool:
        """``values`` lists every value the register may hold."""
        return bool(self.values) and self.code not in INCOMPLETE_VALUES

    @property
    def code(self) -> str | None:
        """The parameter code (``PF28``), if the register has one."""
        if self.high_word:  # high word: the low word has the code
            return None
        match = _CODE.match(self.name) or _CODE_IN_BRACKETS.search(self.name)
        return match.group(1) if match else None


_CODE = re.compile(
    r"(P[A-Z]\d\d|P[br]\d\d|H[A-D]\d\d|HCF\d|PSd[\dM]"
    # codes of the user menu
    r"|(?:SEt[CH]|S[CD][CH]|O[EN][CH]|F[SR][CEN]|BK[MUT]|LNG)(?=_))"
)
_CODE_IN_BRACKETS = re.compile(r"\((H[A-D]\d\d)\)$")

_BAND = re.compile(r"F\d_\w+_p\d")

# fmt: off
REGISTERS: tuple[Register, ...] = tuple(Register(*row) for row in [
    # address, name, access, factor, signed, low, high, unit
    # --- §5.1 Unit status, on and off, season and requests ---
    (1104, "sm_UnitStatus", "r", 1, False, None, None, None),
    (1105, "Status_OnOff_byBMS", "rw", 1, False, None, None, None),
    (1583, "Mode_OperatingMode", "r", 1, False, None, None, None),
    (1110, "ModeStatus", "r", 1, False, None, None, None),
    (1121, "DehumRequest", "r", 1, False, None, None, None),
    (1139, "Status_Integ_byBMS", "rw", 1, False, None, None, None),
    (1140, "Status_Dehum_byBMS", "rw", 1, False, None, None, None),
    # --- §5.2 Setpoints ---
    (1584, "SEtC_SummerSetpoint", "rw", 0.1, True, -15, 70, "°C"),
    (1585, "SEtH_WinterSetpoint", "rw", 0.1, True, -15, 70, "°C"),
    (1586, "PU01_Humidity_Setpoint", "rw", 1, False, 0, 100, "%"),
    (1111, "Actual_Setpoint", "r", 0.1, True, None, None, "°C"),
    (1587, "SCC_Comfort_SetpointCold", "rw", 0.1, True, -15, 70, "°C"),
    (1588, "SCH_Comfort_SetpointHot", "rw", 0.1, True, -15, 70, "°C"),
    (1589, "OEC_Economy_OffsetCold", "rw", 0.1, True, -20, 20, "K"),
    (1590, "OEH_Economy_OffsetHot", "rw", 0.1, True, -20, 20, "K"),
    (1591, "ONC_Night_OffsetCold", "rw", 0.1, True, -20, 20, "K"),
    (1592, "ONH_Night_OffsetHot", "rw", 0.1, True, -20, 20, "K"),
    (1595, "FSC_SupplyFan_Comfort", "rw", 0.01, False, 0, 100, "%"),
    (1596, "FSE_SupplyFan_Economy", "rw", 0.01, False, 0, 100, "%"),
    (1597, "FSN_SupplyFan_Night", "rw", 0.01, False, 0, 100, "%"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1593, "SDC_SetpointCold_DI", "rw", 0.1, True, -15, 70, "°C"),
    (1594, "SDH_SetpointHot_DI", "rw", 0.1, True, -15, 70, "°C"),
    (1859, "FRC_ReturnFan_Comfort", "rw", 0.01, False, 0, 100, "%"),
    (1860, "FRE_ReturnFan_Economy", "rw", 0.01, False, 0, 100, "%"),
    (1861, "FRN_ReturnFan_Night", "rw", 0.01, False, 0, 100, "%"),
    # --- §5.3 Fan, compressor, dampers and valves ---
    (639, "outAO_SupplyFan", "r", 0.01, False, 0, 100, "%"),
    (1119, "SupplyFan_Status", "r", 1, False, None, None, None),
    (1117, "actRPMsupplyFan", "r", 1, False, 0, 65535, "rpm"),
    (1112, "FanIntegration_Request", "r", 0.01, False, 0, 100, "%"),
    (1114, "SupplyFan_ManualRequest", "r", 0.01, False, 0, 100, "%"),
    (1115, "Supply_TimeBandsRequest", "r", 0.01, False, 0, 100, "%"),
    (1116, "SupplyFan_RemoteRequest", "r", 0.01, False, 0, 100, "%"),
    (641, "outAO_Cmp", "r", 0.01, False, 0, 100, "%"),
    (1122, "CmpStatus", "r", 1, False, None, None, None),
    (1134, "outDO_RecircDamper", "r", 1, False, None, None, None),
    (1124, "outDO_WaterCond", "r", 1, False, None, None, None),
    (1126, "outDO_WaterFlow", "r", 1, False, None, None, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1113, "Supply_AirQualityRequest", "r", 0.01, False, 0, 100, "%"),
    (1118, "actRPMreturnFan", "r", 1, False, 0, 65535, "rpm"),
    (1120, "ReturnFan_Status", "r", 1, False, None, None, None),
    (640, "outAO_ReturnFan", "r", 0.01, False, 0, 100, "%"),
    (1135, "Return_AirQualityRequest", "r", 0.01, False, 0, 100, "%"),
    (1136, "Return_ManualRequest", "r", 0.01, False, 0, 100, "%"),
    (1137, "Return_TimeBandsRequest", "r", 0.01, False, 0, 100, "%"),
    (1138, "Return_RemoteRequest", "r", 0.01, False, 0, 100, "%"),
    (1123, "DefrostStatus", "r", 1, False, None, None, None),
    (642, "outAO_ExternalDamper", "r", 0.01, False, 0, 100, "%"),
    (1127, "ExtDamperModulating", "r", 0.01, False, 0, 100, "%"),
    (1128, "ExtDamper_Status", "r", 1, False, None, None, None),
    (1125, "outDO_AirCond", "r", 1, False, None, None, None),
    (1129, "Status_HeatExchanger", "r", 1, False, None, None, None),
    (1130, "tempRecover", "r", 0.1, True, None, None, "°C"),
    (1131, "Efficiency_HeatExchanger", "r", 0.01, True, None, None, None),
    (1132, "Request_FreeCoolingHeating", "r", 1, False, None, None, None),
    (1133, "Preheating", "r", 1, False, None, None, None),
    # --- §5.4 Sensors and probes ---
    (499, "AI_TreturnRoom", "r", 0.1, True, None, None, "°C"),
    (501, "AI_Twater", "r", 0.1, True, None, None, "°C"),
    (505, "AI_HretRoom", "r", 1, True, None, None, "%"),
    (507, "AI_RemoteSupply", "r", 0.01, True, None, None, None),
    (511, "AI_Tevaporation", "r", 0.1, True, None, None, "°C"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (500, "AI_Toutdoor", "r", 0.1, True, None, None, "°C"),
    (502, "AI_Texhaust", "r", 0.1, True, None, None, "°C"),
    (503, "AI_Tdischarge", "r", 0.1, True, None, None, "°C"),
    (504, "AI_TcmpDefrost", "r", 0.1, True, None, None, "°C"),
    (506, "AI_AirQuality", "r", 1, True, None, None, "ppm"),
    (508, "AI_HighPressure", "r", 0.1, True, None, None, None),
    (509, "AI_RemoteReturn", "r", 0.01, True, None, None, None),
    (510, "AI_TfreeCooling", "r", 0.1, True, None, None, "°C"),
    (512, "AI_EvaporationPressure", "r", 0.1, True, None, None, None),
    # --- §5.5 Digital and analog I/O status ---
    (256, "Packed_DI", "r", 1, False, None, None, None),
    (257, "Packed_logicDI1", "r", 1, False, None, None, None),
    (258, "Packed_logicDI2", "r", 1, False, None, None, None),
    (259, "Packed_logicDI3", "r", 1, False, None, None, None),
    (384, "Packed_DO1", "r", 1, False, None, None, None),
    (385, "Packed_DO2", "r", 1, False, None, None, None),
    # --- §5.6 Alarms ---
    (1103, "OR_Alarms", "r", 1, False, None, None, None),
    (768, "PackedAlarm_1", "r", 1, False, None, None, None),
    (769, "PackedAlarm_2", "r", 1, False, None, None, None),
    (770, "PackedAlarm_3", "r", 1, False, None, None, None),
    (779, "BMS_AL01", "rw", 1, False, None, None, None),
    (780, "BMS_AL02", "rw", 1, False, None, None, None),
    (781, "BMS_AL07", "rw", 1, False, None, None, None),
    (782, "BMS_AL08", "rw", 1, False, None, None, None),
    (783, "BMS_AL09", "rw", 1, False, None, None, None),
    (784, "BMS_AL10", "rw", 1, False, None, None, None),
    (785, "BMS_AL11", "rw", 1, False, None, None, None),
    (786, "BMS_AL12", "rw", 1, False, None, None, None),
    (787, "BMS_AL13", "rw", 1, False, None, None, None),
    (788, "BMS_AL14", "rw", 1, False, None, None, None),
    (789, "BMS_AL15", "rw", 1, False, None, None, None),
    (790, "BMS_AL17", "rw", 1, False, None, None, None),
    (791, "BMS_AL18", "rw", 1, False, None, None, None),
    (792, "BMS_AL19", "rw", 1, False, None, None, None),
    (793, "BMS_AL21", "rw", 1, False, None, None, None),
    (794, "BMS_AL26", "rw", 1, False, None, None, None),
    # --- §5.7 Time programs, clock and holiday ---
    (1101, "CLOCK_RTC (Low)", "rw", 1, False, None, None, None),
    (1102, "CLOCK_RTC (High)", "rw", 1, False, None, None, None),
    (1106, "ActualBand_TB", "r", 1, False, None, None, None),
    (1107, "StartHoliday_BMS", "rw", 1, False, 0, 1, None),
    (1108, "Holiday_end (Low)", "r", 1, False, None, None, None),
    (1109, "Holiday_end (High)", "r", 1, False, None, None, None),
    (1497, "Holiday_Days", "rw", 1, False, 0, 255, None),
    (1498, "Holiday_Hours", "rw", 1, False, 0, 23, None),
    (1499, "F1_Monday_p1", "rw", 1, False, 0, 4, None),
    (1500, "F1_Monday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1501, "F1_Monday_h1 (High)", "rw", 1, False, None, None, None),
    (1502, "F2_Monday_p2", "rw", 1, False, 0, 4, None),
    (1503, "F2_Monday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1504, "F2_Monday_h2 (High)", "rw", 1, False, None, None, None),
    (1505, "F3_Monday_p3", "rw", 1, False, 0, 4, None),
    (1506, "F3_Monday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1507, "F3_Monday_h3 (High)", "rw", 1, False, None, None, None),
    (1508, "F4_Monday_p4", "rw", 1, False, 0, 4, None),
    (1509, "F4_Monday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1510, "F4_Monday_h4 (High)", "rw", 1, False, None, None, None),
    (1511, "F1_Tuesday_p1", "rw", 1, False, 0, 4, None),
    (1512, "F1_Tuesday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1513, "F1_Tuesday_h1 (High)", "rw", 1, False, None, None, None),
    (1514, "F2_Tuesday_p2", "rw", 1, False, 0, 4, None),
    (1515, "F2_Tuesday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1516, "F2_Tuesday_h2 (High)", "rw", 1, False, None, None, None),
    (1517, "F3_Tuesday_p3", "rw", 1, False, 0, 4, None),
    (1518, "F3_Tuesday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1519, "F3_Tuesday_h3 (High)", "rw", 1, False, None, None, None),
    (1520, "F4_Tuesday_p4", "rw", 1, False, 0, 4, None),
    (1521, "F4_Tuesday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1522, "F4_Tuesday_h4 (High)", "rw", 1, False, None, None, None),
    (1523, "F1_Wednesday_p1", "rw", 1, False, 0, 4, None),
    (1524, "F1_Wednesday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1525, "F1_Wednesday_h1 (High)", "rw", 1, False, None, None, None),
    (1526, "F2_Wednesday_p2", "rw", 1, False, 0, 4, None),
    (1527, "F2_Wednesday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1528, "F2_Wednesday_h2 (High)", "rw", 1, False, None, None, None),
    (1529, "F3_Wednesday_p3", "rw", 1, False, 0, 4, None),
    (1530, "F3_Wednesday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1531, "F3_Wednesday_h3 (High)", "rw", 1, False, None, None, None),
    (1532, "F4_Wednesday_p4", "rw", 1, False, 0, 4, None),
    (1533, "F4_Wednesday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1534, "F4_Wednesday_h4 (High)", "rw", 1, False, None, None, None),
    (1535, "F1_Thursday_p1", "rw", 1, False, 0, 4, None),
    (1536, "F1_Thursday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1537, "F1_Thursday_h1 (High)", "rw", 1, False, None, None, None),
    (1538, "F2_Thursday_p2", "rw", 1, False, 0, 4, None),
    (1539, "F2_Thursday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1540, "F2_Thursday_h2 (High)", "rw", 1, False, None, None, None),
    (1541, "F3_Thursday_p3", "rw", 1, False, 0, 4, None),
    (1542, "F3_Thursday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1543, "F3_Thursday_h3 (High)", "rw", 1, False, None, None, None),
    (1544, "F4_Thursday_p4", "rw", 1, False, 0, 4, None),
    (1545, "F4_Thursday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1546, "F4_Thursday_h4 (High)", "rw", 1, False, None, None, None),
    (1547, "F1_Friday_p1", "rw", 1, False, 0, 4, None),
    (1548, "F1_Friday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1549, "F1_Friday_h1 (High)", "rw", 1, False, None, None, None),
    (1550, "F2_Friday_p2", "rw", 1, False, 0, 4, None),
    (1551, "F2_Friday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1552, "F2_Friday_h2 (High)", "rw", 1, False, None, None, None),
    (1553, "F3_Friday_p3", "rw", 1, False, 0, 4, None),
    (1554, "F3_Friday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1555, "F3_Friday_h3 (High)", "rw", 1, False, None, None, None),
    (1556, "F4_Friday_p4", "rw", 1, False, 0, 4, None),
    (1557, "F4_Friday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1558, "F4_Friday_h4 (High)", "rw", 1, False, None, None, None),
    (1559, "F1_Saturday_p1", "rw", 1, False, 0, 4, None),
    (1560, "F1_Saturday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1561, "F1_Saturday_h1 (High)", "rw", 1, False, None, None, None),
    (1562, "F2_Saturday_p2", "rw", 1, False, 0, 4, None),
    (1563, "F2_Saturday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1564, "F2_Saturday_h2 (High)", "rw", 1, False, None, None, None),
    (1565, "F3_Saturday_p3", "rw", 1, False, 0, 4, None),
    (1566, "F3_Saturday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1567, "F3_Saturday_h3 (High)", "rw", 1, False, None, None, None),
    (1568, "F4_Saturday_p4", "rw", 1, False, 0, 4, None),
    (1569, "F4_Saturday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1570, "F4_Saturday_h4 (High)", "rw", 1, False, None, None, None),
    (1571, "F1_Sunday_p1", "rw", 1, False, 0, 4, None),
    (1572, "F1_Sunday_h1 (Low)", "rw", 1, False, 0, 86399, None),
    (1573, "F1_Sunday_h1 (High)", "rw", 1, False, None, None, None),
    (1574, "F2_Sunday_p2", "rw", 1, False, 0, 4, None),
    (1575, "F2_Sunday_h2 (Low)", "rw", 1, False, 0, 86399, None),
    (1576, "F2_Sunday_h2 (High)", "rw", 1, False, None, None, None),
    (1577, "F3_Sunday_p3", "rw", 1, False, 0, 4, None),
    (1578, "F3_Sunday_h3 (Low)", "rw", 1, False, 0, 86399, None),
    (1579, "F3_Sunday_h3 (High)", "rw", 1, False, None, None, None),
    (1580, "F4_Sunday_p4", "rw", 1, False, 0, 4, None),
    (1581, "F4_Sunday_h4 (Low)", "rw", 1, False, 0, 86399, None),
    (1582, "F4_Sunday_h4 (High)", "rw", 1, False, None, None, None),
    # --- §5.8 Display, language and user password ---
    (1598, "BKM_EvjBacklightMode", "rw", 1, False, 0, 3, None),
    (1599, "BKU_EvjBacklightPerc", "rw", 1, False, 0, 100, "%"),
    (1600, "BKT_EvjBacklightTimeout", "rw", 1, False, 0, 241, None),
    (1895, "LNG_Language", "rw", 1, False, 0, 2, None),
    (1601, "PSd1_UserPassword", "rw", 1, True, -999, 9999, None),
    # --- §6 Maintenance menu (level 2) ---
    (1602, "PM00_Limit_FansHours (Low)", "rw", 1, False, 0, 99990, "h"),
    (1603, "PM00_Limit_FansHours (High)", "rw", 1, False, None, None, None),
    (1604, "PM01_SupplyFan_Hours (Low)", "rw", 1, False, 0, 99990, "h"),
    (1605, "PM01_SupplyFan_Hours (High)", "rw", 1, False, None, None, None),
    (1610, "PM04_Cmp_Hours (Low)", "rw", 1, False, 0, 99990, "h"),
    (1611, "PM04_Cmp_Hours (High)", "rw", 1, False, None, None, None),
    (1612, "PM90_LastMaintainDate (Low)", "rw", 1, False, None, None, None),
    (1613, "PM90_LastMaintainDate (High)", "rw", 1, False, None, None, None),
    (1614, "PM20_SupplyFan_Manual", "rw", 0.01, False, 0, 100, "%"),
    (1615, "PM21_Enable_CmpManual", "rw", 1, False, 0, 1, None),
    (1616, "PM80_Calibration_ReturnRoomProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1618, "PM82_Calibration_WaterProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1622, "PM86_Calibration_HreturnRoomProbe", "rw", 1, True, -10, 10, "%"),
    (1624, "PM88_Calibration_RemoteFansProbe", "rw", 0.01, True, -10, 10, "%"),
    (1626, "PSd2_MaintainPassword", "rw", 1, True, -999, 9999, None),
    (1865, "PM92_Calibration_EvaporationProbe", "rw", 0.1, True, -10, 10, "°C"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1606, "PM02_ReturnFan_Hours (Low)", "rw", 1, False, 0, 99990, "h"),
    (1607, "PM02_ReturnFan_Hours (High)", "rw", 1, False, None, None, None),
    (1608, "PM03_Limit_CmpHours (Low)", "rw", 1, False, 0, 99990, "h"),
    (1609, "PM03_Limit_CmpHours (High)", "rw", 1, False, None, None, None),
    (1617, "PM81_Calibration_OutdoorProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1619, "PM83_Calibration_ExhaustProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1620, "PM84_Calibration_DischargeProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1621, "PM85_Calibration_CmpDefrostProbe", "rw", 0.1, True, -10, 10, "°C"),
    (1623, "PM87_Calibration_AirQualityProbe", "rw", 1, True, -100, 100, "ppm"),
    (1625, "PM89_Calibration_HighPressureProbe", "rw", 0.1, True, -20, 20, "bar"),
    (1858, "PM22_ReturnFan_Manual", "rw", 0.01, False, 0, 100, "%"),
    (1864, "PM91_Calibration_FreeCoolingProbe", "rw", 0.1, True, -10, 10, "°C"),
    # --- §7.1 Control (PC) ---
    (1631, "PC05_ChangeMode_Type", "rw", 1, False, 0, 2, None),
    (1632, "PC06_ChangeoverProbe", "rw", 1, False, 0, 1, None),
    (1633, "PC07_SummerCommutationWater", "rw", 0.1, True, 0, 70, "°C"),
    (1634, "PC08_WinterCommutationWater", "rw", 0.1, True, 0, 70, "°C"),
    (1635, "PC09_SummerCommutationAir", "rw", 0.1, True, 0, 70, "°C"),
    (1636, "PC10_WinterCommutationAir", "rw", 0.1, True, 0, 70, "°C"),
    (1878, "PC11_PriorityChangeMode_Display", "rw", 1, False, None, None, None),
    (1894, "PC12_Enable_OnOFF_by_INT_DEU", "rw", 1, False, None, None, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1627, "PC01_Enable_SniffingMode", "rw", 1, False, 0, 1, None),
    (1628, "PC02_WaitTime_Sniffing", "rw", 1, False, 1, 99, "min"),
    (1629, "PC03_ActiveTime_Sniffing", "rw", 1, False, 1, 30, "min"),
    (1630, "PC04_EnableBothFans_Sniffing", "rw", 1, False, 0, 1, None),
    # --- §7.2 Fans (PF) ---
    (1638, "PF01_MinTimeOnFan", "rw", 1, False, 0, 999, "s"),
    (1640, "PF03_MinTimePostFan", "rw", 1, False, 0, 999, "s"),
    (1644, "PF07_MinSpeedSupplyFan_VMC", "rw", 0.01, False, 0, 100, "%"),
    (1645, "PF08_MaxSpeedSupplyFan_VMC", "rw", 0.01, False, 0, 100, "%"),
    (1646, "PF09_MaxSpeedFan_Integ", "rw", 0.01, False, 0, 100, "%"),
    (1647, "PF10_MaxSpeedFan_Dehum", "rw", 0.01, False, 0, 100, "%"),
    (1648, "PF11_IncDecStepFans", "rw", 1, False, 1, 100, "%"),
    (1649, "PF12_DeadZone_Integration", "rw", 0.1, True, 0, 20, "°C"),
    (1650, "PF13_TimeDZ_Integration", "rw", 1, False, 1, 100, "s"),
    (1660, "PF23_SupplyFan_ForcedByDI", "rw", 0.01, False, 0, 100, "%"),
    (1637, "PF26_SupplyFan_PostSpeed", "rw", 0.01, False, 0, 100, "%"),
    (1852, "PF27_MinSpeedFan_Integ", "rw", 0.01, False, 0, 100, "%"),
    (1853, "PF28_MinSpeedFan_Dehum", "rw", 0.01, False, 0, 100, "%"),
    (1856, "PF31_IntegrationType", "rw", 1, False, 0, 2, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1639, "PF02_TonOtherFan", "rw", 1, False, 0, 999, "s"),
    (1641, "PF04_StopSupplyFanOnDefrost", "rw", 1, False, 0, 1, None),
    (1642, "PF05_SupplyFan_ErrorProbe", "rw", 0.01, False, 0, 100, "%"),
    (1652, "PF15_minSetpointAQ", "rw", 1, False, 1, 9999, "ppm"),
    (1653, "PF16_maxSetpointAQ", "rw", 1, False, 1, 9999, "ppm"),
    (1654, "PF17_SetpointAQ", "rw", 1, False, 1, 9999, "ppm"),
    (1655, "PF18_DeadZoneAQ", "rw", 1, False, 0, 1000, "ppm"),
    (1656, "PF19_TimeDZ_AQ", "rw", 1, False, 1, 100, "s"),
    (1657, "PF20_FanSpeed_PercDefrost", "rw", 0.01, False, 0, 100, "%"),
    (1658, "PF21_FanSpeed_TimeDefrost", "rw", 1, False, 1, 100, "s"),
    (1659, "PF22_DeltaReturnFan_Defrost", "rw", 0.01, False, 0, 100, "%"),
    (1854, "PF29_MinSpeedReturnFan", "rw", 0.01, False, 0, 100, "%"),
    (1855, "PF30_MaxSpeedReturnFan", "rw", 0.01, False, 0, 100, "%"),
    (1857, "PF32_ReturnFan_ForcedByDI", "rw", 0.01, False, 0, 100, "%"),
    (1862, "PF33_ReturnFan_ErrorProbe", "rw", 0.01, False, 0, 100, "%"),
    (1863, "PF34_ReturnFan_PostSpeed", "rw", 0.01, False, 0, 100, "%"),
    # --- §7.3 Compressor (PE) ---
    (1663, "PE01_TminOffCmp", "rw", 1, False, 0, 999, "s"),
    (1664, "PE02_TminOnCmp", "rw", 1, False, 0, 999, "s"),
    (1665, "PE03_TonOnCmp", "rw", 1, False, 0, 999, "s"),
    (1666, "PE04_TminFanCmp", "rw", 1, False, 0, 999, "s"),
    (1667, "PE05_Enable_SecuBypass", "rw", 1, False, 0, 1, None),
    (1668, "PE06_CmpMod_MinPerc", "rw", 0.01, False, 0, 100, "%"),
    (1669, "PE07_CmpMod_MaxPerc", "rw", 0.01, False, 0, 100, "%"),
    (1670, "PE08_PercIncDec_CmpMod", "rw", 0.01, False, 1, 100, "%"),
    (1671, "PE09_TimeIncDec_CmpMod", "rw", 1, False, 1, 100, "s"),
    (1851, "PE21_MinPerc_CmpIntegration", "rw", 0.01, False, 0, 100, "%"),
    (1871, "PE22_MaxPerc_CmpIntegration", "rw", 0.01, False, 0, 100, "%"),
    (1879, "PE24_RampSpeed_RPS", "rw", 0.1, False, 0, 20, "rps"),
    (1880, "PE25_RampSpeedAlarmOFF_RPS", "rw", 0.1, False, 0, 20, "rps"),
    (1881, "PE26_RampSpeedMinStep_RPS", "rw", 0.1, False, 0, 20, "rps"),
    (1882, "PE27_MaxRPS_Cmp", "rw", 1, False, 0, 200, "rps"),
    (1883, "PE28_Frequency_Level1", "rw", 1, False, 0, 200, "rps"),
    (1884, "PE29_Frequency_Level2", "rw", 1, False, 0, 200, "rps"),
    (1885, "PE30_Time_Level1", "rw", 1, False, 0, 255, "s"),
    (1887, "PE32_MaxTime_UnderLevel1", "rw", 1, False, 0, 255, "min"),
    (1888, "PE33_EnableRPSControl", "rw", 1, False, 0, 1, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1672, "PE10_DefrostTimeout", "rw", 1, False, 1, 99, "h"),
    (1673, "PE11_Setpoint_EndDefrost", "rw", 0.1, True, 0, 20, "°C"),
    (1674, "PE12_DefrostMaxTime", "rw", 1, False, 1, 99, "min"),
    (1675, "PE13_DrippingTime", "rw", 1, False, 0, 15, "min"),
    (1676, "PE14_DefrostCountingType", "rw", 1, False, 0, 2, None),
    (1677, "PE15_SetpointDefrostCount", "rw", 0.1, True, 0, 20, "°C"),
    (1678, "PE16_SwitchTimeCondValve", "rw", 0.1, False, 0, 99.9, "s"),
    (1679, "PE17_Setpoint_HPprealarm", "rw", 0.1, False, 16, 45, "bar"),
    (1680, "PE18_Diff_HPprealarm", "rw", 0.1, False, 0.1, 10, "bar"),
    (1681, "PE19_IncDecPerc_HPprealarm", "rw", 0.01, False, 0, 100, "%"),
    (1682, "PE20_TimeIncDec_HPprealarm", "rw", 1, False, 1, 999, "s"),
    (1872, "PE23_CmpMod_DiffIntegration", "rw", 0.1, False, 0.1, 36, None),
    (1886, "PE31_Time_Level2", "rw", 1, False, 0, 255, "s"),
    # --- §7.4 Water valves (Pb) ---
    (1683, "Pb01_DelayOff_WaterValve", "rw", 1, False, 0, 999, "s"),
    (1684, "Pb02_ActiveTime_SniffingValve", "rw", 1, False, 1, 999, "s"),
    (1685, "Pb03_WaitTime_SniffingValve", "rw", 1, False, 1, 99, "min"),
    (1849, "Pb07_ActiveTime_SniffingWaterValve", "rw", 1, False, 1, 999, "s"),
    (1850, "Pb08_WaitTime_SniffingWaterValve", "rw", 1, False, 1, 99, "min"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1686, "Pb04_Setpoint_Preheating", "rw", 0.1, True, 0, 30, "°C"),
    (1687, "Pb05_Diff_Preheating", "rw", 0.1, True, 0.1, 20, "°C"),
    (1688, "Pb06_MaxTime_Preheating", "rw", 1, False, 0, 60, "min"),
    # --- §7.5 Dehumidification (PU) ---
    (1689, "PU02_EnableWinterDehum", "rw", 1, False, None, None, None),
    (1690, "PU03_EnableDehumHighTemp", "rw", 1, False, 0, 1, None),
    (1692, "PU05_ForceDehumInCooling", "rw", 1, False, None, None, None),
    (1694, "PU07_Dehumidity_Diff", "rw", 1, False, 0, 100, "%"),
    (1695, "PU08_SetpointOnlyWaterDehum", "rw", 0.1, True, 0, 30, "°C"),
    (1696, "PU09_EnableCmpSecondStep", "rw", 1, False, 0, 1, None),
    (1697, "PU10_DehumOutBandTime", "rw", 1, False, 0, 240, "min"),
    (1873, "PU11_Evaporation_Setpoint", "rw", 0.1, True, 0, 68, "°C"),
    (1874, "PU12_Evaporation_DeadZone", "rw", 0.1, True, 0.1, 10, "°C"),
    (1889, "PU13_MinTRoom_disableDEU", "rw", 0.1, True, 0, 30, "°C"),
    (1890, "PU14_TRoomDIFF_enableDEU", "rw", 0.1, True, 0.1, 20, "°C"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1691, "PU04_EnableDehumNotFlow", "rw", 1, False, 0, 1, None),
    # --- §7.6 Dampers (PS) ---
    (1698, "PS01_PreStartTime_RecircDamper", "rw", 1, False, 0, 9999, "s"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1699, "PS02_PreStartTime_ExtDamper", "rw", 1, False, 0, 9999, "s"),
    (1700, "PS03_DelayOff_ExtDamper", "rw", 1, False, 0, 9999, "s"),
    (1701, "PS04_MinExtDamperMod", "rw", 0.01, False, 0, 100, "%"),
    (1702, "PS05_MaxExtDamperMod", "rw", 0.01, False, 0, 100, "%"),
    (1703, "PS06_SetpointFreeCoolingHeating", "rw", 0.1, True, 0, 20, "°C"),
    (1704, "PS07_DiffFreeCoolingHeating", "rw", 0.1, True, 0, 20, "°C"),
    (1705, "PS08_Perc_ExtDamperHighHum", "rw", 0.01, False, 1, 100, "%"),
    (1706, "PS09_Time_ExtDamperHighHumidity", "rw", 1, False, 1, 100, "s"),
    # --- §7.7 Heat recovery (Pr) ---
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1707, "Pr01_SetpointDiff_Recover", "rw", 0.1, True, 0, 20, "°C"),
    (1708, "Pr02_Diff_Recover", "rw", 0.1, True, 0, 20, "°C"),
    (1709, "Pr03_SetPoint_RecoverDefrost", "rw", 0.1, True, -15, 70, "°C"),
    (1710, "Pr04_DeadZone_DefrostRecover", "rw", 0.1, True, 0, 20, "°C"),
    (1711, "Pr05_TimeByPass_Recover", "rw", 1, False, 1, 99, "min"),
    (1712, "Pr06_Setpoint_RecoverStop", "rw", 0.1, True, -15, 70, "°C"),
    (1713, "Pr07_Diff_RecoverStop", "rw", 0.1, True, 0, 20, "°C"),
    (1714, "Pr08_SpeedDefrost_RotaryHE", "rw", 0.01, False, 0, 100, "%"),
    (1715, "Pr09_TimeDefrost_RotaryHE", "rw", 1, False, 1, 100, "s"),
    (1716, "Pr10_PwmDefrost_RotaryHE", "rw", 1, False, 1, 2000, "Hz"),
    # --- §7.8 Protection and alarm settings (PA) ---
    (1717, "PA01_Enable_FansHoursAlarm", "rw", 1, False, 0, 1, None),
    (1719, "PA03_HoursAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1720, "PA04_Delay_ProbeAlarm", "rw", 1, False, 0, 240, "s"),
    (1721, "PA05_ProbeAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1732, "PA16_Delay_TemperatureAlarm", "rw", 1, False, 1, 999, "s"),
    (1733, "PA17_Diff_TemperatureAlarm", "rw", 0.1, True, 0.1, 10, "°C"),
    (1734, "PA18_TempAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1735, "PA19_Setpoint_HighHumWarning", "rw", 1, False, 0, 100, "%"),
    (1736, "PA20_Diff_HighHumWarning", "rw", 1, False, 0, 100, "%"),
    (1737, "PA21_OutbandTime_HighHumAlarm", "rw", 1, False, 0, 60, "min"),
    (1746, "PA30_BypassTime_LowPressure", "rw", 1, False, 0, 999, "s"),
    (1747, "PA31_Delay_LowPressureAlarm", "rw", 1, False, 0, 999, "s"),
    (1748, "PA32_NumberEvents_LPalarm", "rw", 1, False, 0, 5, None),
    (1751, "PA35_NumberEvents_HPalarm", "rw", 1, False, 0, 5, None),
    (1752, "PA36_PressureAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1758, "PA42_Delay_AntifreezeAlarm", "rw", 1, False, 0, 999, "s"),
    (1759, "PA43_Setpoint_AntiFreezeAlarm", "rw", 0.1, True, 0, 20, "°C"),
    (1760, "PA44_Diff_AntifFreeze", "rw", 0.1, True, 0.1, 10, "°C"),
    (1761, "PA45_AntiFreezeAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1764, "PA48_Delay_GenericWarning", "rw", 1, False, 0, 999, "s"),
    (1765, "PA49_ResetType_GenericWarning", "rw", 1, False, 0, 1, None),
    (1766, "PA50_Delay_GenericAlarm", "rw", 1, False, 0, 999, "s"),
    (1767, "PA51_ResetType_GenericAlarm", "rw", 1, False, 0, 1, None),
    (1768, "PA52_Enable_RTCalarm", "rw", 1, False, 0, 1, None),
    (1769, "PA53_ResetType_RTCalarm", "rw", 1, False, 0, 1, None),
    (1770, "PA54_RTCalarm_SignalType", "rw", 1, False, 0, 2, None),
    (1771, "PA55_PhasesSequence_SignalType", "rw", 1, False, 0, 2, None),
    (1772, "PA56_ExpansionAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1876, "PA57_Type_HighHumidityAlarm", "rw", 1, False, 0, 1, None),
    (1877, "PA58_MaxTime_DehumByDI", "rw", 1, False, 0, 999, "min"),
    (1891, "PA59_AlarmRelaySigMode", "rw", 1, False, 0, 1, None),
    (1896, "PA60_AutoReset_Delay_HighHumidity", "rw", 1, False, 0, 9999, "s"),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1718, "PA02_Enable_CmpHoursAlarm", "rw", 1, False, 0, 1, None),
    (1722, "PA06_StartupDelay_AirFlowAlarm", "rw", 1, False, 0, 999, "s"),
    (1723, "PA07_Delay_AirFlowAlarm", "rw", 1, False, 0, 999, "s"),
    (1724, "PA08_AirFlowAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1725, "PA09_StartupDelay_WaterFlowAlarm", "rw", 1, False, 0, 999, "s"),
    (1726, "PA10_Delay_WaterFlowAlarm", "rw", 1, False, 0, 999, "s"),
    (1727, "PA11_NumberEvents_WaterFlow", "rw", 1, False, 0, 5, None),
    (1728, "PA12_WaterFlowAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1729, "PA13_Delay_AirFilterAlarm", "rw", 1, False, 0, 999, "s"),
    (1730, "PA14_ResetType_AirFilterAlarm", "rw", 1, False, 0, 1, None),
    (1731, "PA15_AirFilterAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1738, "PA22_NumberEvents_HighHum", "rw", 1, False, 0, 5, None),
    (1739, "PA23_StartupDelay_TachoFan", "rw", 1, False, 0, 999, "s"),
    (1740, "PA24_Delay_TachoFan", "rw", 1, False, 0, 999, "s"),
    (1741, "PA25_MaxRPM_TachoFan", "rw", 1, False, 0, 9999, "rpm"),
    (1742, "PA26_FansAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1743, "PA27_Delay_ThermalCmpAlarm", "rw", 1, False, 0, 999, "s"),
    (1744, "PA28_ResetType_ThermalCmpAlarm", "rw", 1, False, 0, 1, None),
    (1745, "PA29_ThermalCmpAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1749, "PA33_Setpoint_HPalarm", "rw", 0.1, False, 16, 45, "bar"),
    (1750, "PA34_Diff_HPalarm", "rw", 0.1, False, 0.1, 10, "bar"),
    (1753, "PA37_Delay_DischargeHighTemp", "rw", 1, False, 0, 999, "s"),
    (1754, "PA38_Setpoint_DischargeHighTemp", "rw", 0.1, True, 70, 140, "°C"),
    (1755, "PA39_Diff_DischargeHighTemp", "rw", 0.1, True, 10, 30, "°C"),
    (1756, "PA40_NumberEvents_DischargeHighTemp", "rw", 1, False, 0, 5, None),
    (1757, "PA41_DischHighTemp_SignalType", "rw", 1, False, 0, 2, None),
    (1762, "PA46_Type_FireAlarm", "rw", 1, False, 0, 1, None),
    (1763, "PA47_FireSmokeAlarm_SignalType", "rw", 1, False, 0, 2, None),
    (1910, "PA61_ExtDamperLimit_Diff", "rw", 1, False, 0, 20, None),
    (1911, "PA62_MaxTime_DEU_ExtDampLimit", "rw", 1, False, 0, 999, None),
    # --- §7.9 Other: Modbus link, enables, limits and display (PH) ---
    (1777, "PH01_Enable_OnOffByKey", "rw", 1, False, None, None, None),
    (1778, "PH02_Enable_OnOffByBMS", "rw", 1, False, None, None, None),
    (1779, "PH03_Enable_Scheduler", "rw", 1, False, None, None, None),
    (1780, "PH04_HolidayType", "rw", 1, False, 0, 1, None),
    (1781, "PH05_TemperatureUM", "rw", 1, False, None, None, None),
    (1782, "PH06_PressureUM", "rw", 1, False, 0, 1, None),
    (1783, "PH07_MinValue_SetpointCold", "rw", 0.1, True, -15, 70, "°C"),
    (1784, "PH08_MaxValue_SetpointCold", "rw", 0.1, True, -15, 70, "°C"),
    (1785, "PH09_MinValue_SetpointHot", "rw", 0.1, True, -15, 70, "°C"),
    (1786, "PH10_MaxValue_SetpointHot", "rw", 0.1, True, -15, 70, "°C"),
    (1773, "PH11_Modbus_Address", "rw", 1, False, 1, 247, None),
    (1774, "PH12_Modbus_Baud", "rw", 1, False, 0, 7, None),
    (1775, "PH13_Modbus_Parity", "rw", 1, False, 0, 2, None),
    (1776, "PH14_Modbus_StopBit", "rw", 1, False, 0, 1, None),
    (1787, "PH15_RestoreDefault", "rw", 1, False, 0, 1, None),
    (1788, "PH16_CAN_1st_BaudRate", "rw", 1, False, 1, 4, None),
    (1789, "PH17_CAN_1st_MyNode", "rw", 1, False, 1, 127, None),
    (1790, "PH18_HistoryReset", "rw", 1, False, 0, 1, None),
    (1791, "PH19_MinPPM_AirQuality", "rw", 1, False, 0, 9999, None),
    (1868, "PH26_RefrigerationType", "rw", 1, False, 0, 19, None),
    (1869, "PH27_Enable_IntegByBMS", "rw", 1, False, None, None, None),
    (1870, "PH28_Enable_DehumByBMS", "rw", 1, False, None, None, None),
    (1892, "PH29_Min_Humidity_Setpoint", "rw", 1, False, 0, 100, "%"),
    (1893, "PH30_Max_Humidity_Setpoint", "rw", 1, False, 0, 100, "%"),
    (1906, "PH31_EpjGraphBacklightMode", "rw", 1, False, 1, 2, None),
    (1907, "PH32_EpjGraphBacklightTimeout", "rw", 1, False, 0, 240, None),
    (1908, "PH33_Enable_EpjGraph_OnOff_LED", "rw", 1, False, 0, 1, None),
    (1909, "PH34_Enable_EpjGraph_Alarm_LED", "rw", 1, False, 0, 1, None),
    (1914, "PH35_Sun_Icon_Mode", "rw", 1, False, 0, 1, None),
    (1796, "PSd3_InstallerPassword", "rw", 1, True, -999, 9999, None),
    (1875, "PSdM_ImportExportPassword", "rw", 1, True, -999, 9999, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1792, "PH20_MaxPPM_AirQuality", "rw", 1, False, 0, 9999, None),
    (1793, "PH21_MinValHighPressure", "rw", 0.1, False, 5, 60, "bar"),
    (1794, "PH22_MaxValHighPressure", "rw", 0.1, False, 5, 60, "bar"),
    (1795, "PH23_Enable_EvcoLed", "rw", 1, False, 0, 1, None),
    (1866, "PH24_MinValEvapPressure", "rw", 0.1, False, 1, 60, "bar"),
    (1867, "PH25_MaxValEvapPressure", "rw", 0.1, False, 1, 60, "bar"),
    # --- §7.10 Test mode (PT); scale of PT02-PT04, PT11 settled, see the page ---
    (1897, "PT01_Testmode_ability", "rw", 1, False, 0, 1, None),
    (1898, "PT02_Discharge_FanSpeed_Test", "rw", 1, False, 0, 100, "%"),
    (1899, "PT03_Return_FanSpeed_Test", "rw", 1, False, 0, 100, "%"),
    (1900, "PT04_ExtDamperPerc_Test", "rw", 1, False, 0, 100, "%"),
    (1901, "PT05_RecircDamper_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1902, "PT06_SevAlarm_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1903, "PT07_FreeCoolHeat_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1904, "PT08_WaterCond_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1905, "PT09_WaterFlow_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1912, "PT10_Cmp_RelayStatus_Test", "rw", 1, False, 0, 1, None),
    (1913, "PT11_Cmp_Perc_Test", "rw", 1, False, 0, 100, "%"),
    # --- §8.1 Configuration (PG) ---
    (1797, "PG01_MachineType", "rw", 1, False, None, None, None),
    (1798, "PG02_EnableIntegration", "rw", 1, False, None, None, None),
    (1802, "PSd4_CostructorPassword", "rw", 1, True, -999, 9999, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1799, "PG03_EnableFreeCoolingHeating", "rw", 1, False, None, None, None),
    (1800, "PG04_HeatExchangerType", "rw", 1, False, 0, 2, None),
    (1801, "PG05_EnableExpansion", "rw", 1, False, 0, 1, None),
    # --- §8.2 Analog inputs (HA) ---
    (1803, "T/H Probe Source (HA00)", "rw", 1, False, None, None, None),
    (1804, "HA01", "rw", 1, False, 0, 60, None),
    (1805, "HA02_AI2_Allocation", "rw", 1, False, None, None, None),
    (1806, "HA03_AI3_Allocation", "rw", 1, False, None, None, None),
    (1807, "HA04", "rw", 1, False, 0, 52, None),
    (1808, "HA05", "rw", 1, False, 0, 52, None),
    (1809, "HA06", "rw", 1, False, 0, 52, None),
    (1810, "HA07", "rw", 1, False, 0, 52, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1811, "HA08", "rw", 1, False, 0, 52, None),
    (1812, "HA09", "rw", 1, False, 0, 52, None),
    (1813, "HA10", "rw", 1, False, 0, 60, None),
    (1814, "HA11", "rw", 1, False, 0, 60, None),
    (1815, "HA12", "rw", 1, False, 0, 52, None),
    (1816, "HA13", "rw", 1, False, 0, 52, None),
    (1817, "HA14", "rw", 1, False, 0, 52, None),
    (1818, "HA15", "rw", 1, False, 0, 52, None),
    (1819, "HA16", "rw", 1, False, 0, 52, None),
    (1820, "HA17", "rw", 1, False, 0, 52, None),
    (1821, "HA18", "rw", 1, False, 0, 52, None),
    # --- §8.3 Digital inputs (HB) ---
    (1822, "HB01", "rw", 1, False, 0, 46, None),
    (1823, "HB02", "rw", 1, False, 0, 46, None),
    (1824, "DI3_Configuration (HB03)", "rw", 1, False, None, None, None),
    (1825, "DI4_Configuration (HB04)", "rw", 1, False, None, None, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1826, "HB05", "rw", 1, False, 0, 46, None),
    (1827, "HB06", "rw", 1, False, 0, 46, None),
    (1828, "HB07", "rw", 1, False, 0, 46, None),
    # --- §8.4 Analog outputs (HC) ---
    (1829, "HC01", "rw", 1, False, 0, 7, None),
    (1830, "HC02", "rw", 1, False, 0, 7, None),
    (1831, "HC03", "rw", 1, False, 0, 7, None),
    (1832, "HC04", "rw", 1, False, 0, 7, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1833, "HC05", "rw", 1, False, 0, 7, None),
    (1834, "HC06", "rw", 1, False, 0, 7, None),
    (1835, "HCF1", "rw", 1, False, 10, 2000, "Hz"),
    (1836, "HCF2", "rw", 1, False, 10, 2000, "Hz"),
    (1837, "HCF3", "rw", 1, False, 10, 2000, "Hz"),
    # --- §8.5 Digital outputs (HD) ---
    (1838, "HD01", "rw", 1, False, 0, 30, None),
    (1839, "HD02", "rw", 1, False, 0, 30, None),
    (1840, "HD03", "rw", 1, False, 0, 30, None),
    (1841, "HD04", "rw", 1, False, 0, 30, None),
    (1842, "HD05", "rw", 1, False, 0, 30, None),
    (1843, "HD06", "rw", 1, False, 0, 30, None),
    # not used on the HRDS+ (MODBUS_REGISTERS_UNUSED.md)
    (1844, "HD07", "rw", 1, False, 0, 30, None),
    (1845, "HD08", "rw", 1, False, 0, 30, None),
    (1846, "HD09", "rw", 1, False, 0, 30, None),
    (1847, "HD10", "rw", 1, False, 0, 30, None),
    (1848, "HD11", "rw", 1, False, 0, 30, None),
])
# fmt: on

# Meaning of raw values, by parameter code or register name (the entities' own
# slugs are in const.py).
# fmt: off
VALUES: dict[str, dict[int, str]] = {
    "sm_UnitStatus": {0: "OFF by display", 1: "OFF by DI", 2: "OFF by BMS", 3: "OFF by scheduler", 4: "OFF by RTC", 5: "ON"},
    "Status_OnOff_byBMS": {0: "Off", 1: "On"},
    "Mode_OperatingMode": {0: "Summer", 1: "Winter", 2: "Auto"},
    "ModeStatus": {0: "Summer manual", 1: "Winter manual", 2: "Summer auto", 3: "Winter auto", 4: "Summer DI", 5: "Winter DI"},
    "DehumRequest": {0: "No", 1: "Yes"},
    "Status_Integ_byBMS": {0: "No", 1: "Yes"},
    "Status_Dehum_byBMS": {0: "No", 1: "Yes"},
    "SupplyFan_Status": {0: "Disable", 1: "OFF", 2: "Wait ON", 3: "ON", 4: "Wait OFF", 5: "Alarm"},
    "ReturnFan_Status": {0: "Disable", 1: "OFF", 2: "Wait ON", 3: "ON", 4: "Wait OFF", 5: "Alarm"},
    "CmpStatus": {0: "Disable", 1: "Alarm", 2: "Manual", 3: "Wait ON", 4: "ON", 5: "Wait OFF", 6: "OFF"},
    "DefrostStatus": {0: "OFF", 1: "ON", 2: "Dripping"},
    "outDO_RecircDamper": {0: "OFF", 1: "ON", 2: "Disable"},
    "ExtDamper_Status": {0: "Disable", 1: "OFF", 2: "Wait OFF", 3: "ON"},
    "outDO_WaterCond": {0: "OFF", 1: "ON", 2: "Disable"},
    "outDO_AirCond": {0: "OFF", 1: "ON", 2: "Disable"},
    "outDO_WaterFlow": {0: "OFF", 1: "ON", 2: "Disable"},
    "Status_HeatExchanger": {0: "Disable", 1: "OFF", 2: "OFF defrost", 3: "OFF free-cooling/free-heating", 4: "ON"},
    "ActualBand_TB": {0: "Disable", 1: "OFF", 2: "Comfort", 3: "Economy", 4: "Night", 5: "Holiday", 6: "Economy DI"},
    "LNG": {0: "English", 1: "Italiano", 2: "Spanish"},
    "PC05": {0: "manual", 1: "manual+auto", 2: "auto"},
    "PC06": {0: "water", 1: "room"},
    "PC11": {0: "Display", 1: "DI/Digital-IN"},
    "PF31": {0: "temperature", 1: "max of manual/remote", 2: "max of all"},
    "PU02": {0: "No", 1: "With water", 2: "Without water"},
    "PA03": {0: "none", 1: "light", 2: "serious"},
    "PA54": {0: "none", 1: "light", 2: "serious"},
    "PA57": {0: "display", 1: "blocking"},
    "PA59": {0: "always", 1: "summer only"},
    "PH02": {0: "Disabled", 1: "Enabled"},
    "PH03": {0: "No", 1: "Yes"},
    "PH04": {0: "off", 1: "on"},
    "PH05": {0: "°C", 1: "°F"},
    "PH06": {0: "bar", 1: "psi"},
    "PH12": {0: "1200", 1: "2400", 2: "4800", 3: "9600", 4: "19200", 5: "28800", 6: "38400", 7: "57600"},
    "PH13": {0: "None", 1: "Odd", 2: "Even"},
    "PH14": {0: "1 stop bit", 1: "2 stop bits"},
    "PH31": {1: "on", 2: "timed"},
    "PG01": {0: "supply fan only", 1: "supply fan + exhaust fan"},
    "PG03": {0: "No", 1: "Yes"},
    "HA00": {0: "None / external probes", 1: "CNU display (Evj), T only", 2: "CNU display (Evj), T + H", 3: "EPJ display, T only", 4: "EPJ display, T + H", 5: "CNU2 display (Epj Graph), T only", 6: "CNU2 display (Epj Graph), T + H"},
    "HA02": {0: "unused", 45: "room temperature probe"},
    "HA03": {0: "unused", 53: "room humidity probe", 54: "room humidity probe"},
    "HB03": {0: "unused", 1: "normally closed", 2: "normally open"},
    "HB04": {4: "Summer (DI4 N/O)", 3: "Winter (DI4 N/C)"},
}
# fmt: on
# What an input or output can be allocated to (HB 5.3).
INPUT_FUNCTIONS: dict[int, str] = {
    0: "Disabled",
    1: "Remote ON/OFF NC",
    2: "Remote ON/OFF NO",
    3: "Summer/Winter NC",
    4: "Summer/Winter NO",
    5: "Dehumidification request NC",
    6: "Dehumidification request NO",
    7: "Heat regulation request NC",
    8: "Heat regulation request NO",
    9: "Water flow switch NC",
    10: "Water flow switch NO",
    11: "Supply air flow switch NC",
    12: "Supply air flow switch NO",
    13: "Return air flow switch NC",
    14: "Return air flow switch NO",
    15: "Supply filters differential pressure switch NC",
    16: "Supply filters differential pressure switch NO",
    17: "Return filters differential pressure switch NC",
    18: "Return filters differential pressure switch NO",
    19: "Fans forced by DI NC",
    20: "Fans forced by DI NO",
    21: "Supply fan thermal switch NC",
    22: "Supply fan thermal switch NO",
    23: "Return fan thermal switch NC",
    24: "Return fan thermal switch NO",
    25: "Low pressure NC",
    26: "Low pressure NO",
    27: "High pressure NC",
    28: "High pressure NO",
    29: "Compressor thermal switch NC",
    30: "Compressor thermal switch NO",
    31: "Fire/smoke NC",
    32: "Fire/smoke NO",
    33: "Phase sequence NC",
    34: "Phase sequence NO",
    35: "Antifreeze NC",
    36: "Antifreeze NO",
    37: "Generic alarm NC",
    38: "Generic alarm NO",
    39: "Generic warning NC",
    40: "Generic warning NO",
    41: "Economy NC",
    42: "Economy NO",
    43: "Ventilation only NC",
    44: "Ventilation only NO",
    45: "Return/room temperature (AI) or supply fan tachometer (DI)",
    46: "Outside temperature (AI) or return fan tachometer (DI)",
    47: "Water temperature",
    48: "Exhaust temperature",
    49: "Compressor discharge gas temperature",
    50: "Temperature Free-Cooling",
    51: "Compressor defrost temperature",
    52: "Evaporator temperature",
    53: "Room humidity 4-20 mA",
    54: "Room humidity 0-10 V",
    55: "Air quality 4-20 mA",
    56: "Air quality 0-10 V",
    57: "Fan potentiometer 4-20 mA",
    58: "Fan potentiometer 0-10 V",
    59: "High pressure 4-20 mA",
    60: "High pressure 0-5 V",
    61: "Evaporator pressure 4-20 mA",
    62: "Evaporator pressure 0-10 V",
}
ANALOG_OUTPUT_FUNCTIONS: dict[int, str] = {
    0: "Disabled",
    1: "0-10 V supply fan",
    2: "PWM supply fan",
    3: "0-10 V return fan",
    4: "PWM return fan",
    5: "0-10 V compressor",
    6: "PWM compressor",
    7: "0-10 V external air damper",
}
RELAY_FUNCTIONS: dict[int, str] = {
    0: "Disabled",
    1: "Supply fan NC",
    2: "Supply fan NO",
    3: "Return fan NC",
    4: "Return fan NO",
    5: "Compressor NC",
    6: "Compressor NO",
    7: "External air damper NC",
    8: "External air damper NO",
    9: "Recirculation damper NC",
    10: "Recirculation damper NO",
    11: "Water valve NC",
    12: "Water valve NO",
    13: "Water condensation valve NC",
    14: "Water condensation valve NO",
    15: "Air condensation valve NC",
    16: "Air condensation valve NO",
    17: "Heat recovery exchanger NC",
    18: "Heat recovery exchanger NO",
    19: "Bypass Free-Cooling/Free-Heating NC",
    20: "Bypass Free-Cooling/Free-Heating NO",
    21: "ON/OFF NC",
    22: "ON/OFF NO",
    23: "Summer/Winter NC",
    24: "Summer/Winter NO",
    25: "Serious alarm NC",
    26: "Serious alarm NO",
    27: "Minor alarm NC",
    28: "Minor alarm NO",
    29: "High humidity NC",
    30: "High humidity NO",
}
VALUES |= {
    code: INPUT_FUNCTIONS
    for code in ("HA01", "HA04", "HA05", "HA06", "HA07", "HB01", "HB02")
}
VALUES |= {f"HC{n:02}": ANALOG_OUTPUT_FUNCTIONS for n in range(1, 5)}
VALUES |= {f"HD{n:02}": RELAY_FUNCTIONS for n in range(1, 7)}
# Mode of a period of the time programs: F1_Monday_p1 and so on.
BAND_VALUES: dict[int, str] = {
    0: "Disable",
    1: "OFF",
    2: "Comfort",
    3: "Economy",
    4: "Night",
}
# The manual names only some of the values of these.
INCOMPLETE_VALUES = frozenset(["PH31", "HA02", "HA03"])

_BY_NAME = {row.name: row for row in REGISTERS}
_BY_NAME |= {row.code: row for row in REGISTERS if row.code}


def register(name: str) -> Register:
    """The register with this parameter code or name."""
    return _BY_NAME[name]
