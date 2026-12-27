"""Register addresses the simulator models (direct PDU addresses).

Looked up by parameter code or register name in
``doc/references/MODBUS_REGISTERS.md`` (ADR-0039), not taken from the
integration's ``const.py`` (see the package docstring for why).
"""

from ..register_doc import RegisterMap

_REG = RegisterMap()
_reg = _REG.address

# --- input registers (FC 04) -------------------------------------------------
REMOTE_CONTACT = _reg(
    "Packed_logicDI1"
)  # packed: bits 0-1 on/off, 4-5 DEU, 6-7 INT contact
ROOM_TEMP = _reg("AI_TreturnRoom")  # x0.1 degC, INT16
OUTDOOR_TEMP = _reg("AI_Toutdoor")
WATER_TEMP = _reg("AI_Twater")
EXHAUST_TEMP = _reg("AI_Texhaust")
SUPPLY_TEMP = _reg("AI_Tdischarge")
EVAPORATOR_TEMP = _reg("AI_Tevaporation")  # x0.1 degC, INT16
ROOM_HUMIDITY = _reg("AI_HretRoom")  # %RH
AIR_QUALITY = _reg("AI_AirQuality")
FAN_OUTPUT = _reg("outAO_SupplyFan")  # x0.01 %
COMPRESSOR_OUTPUT = _reg("outAO_Cmp")  # x0.01 %
ALARMS_1 = _reg("PackedAlarm_1")  # bit n = AL(n+1)
ALARMS_2 = _reg("PackedAlarm_2")  # bit n = AL(n+17)
ALARMS_3 = _reg("PackedAlarm_3")  # bit n = AL(n+33)
ANY_ALARM = _reg("OR_Alarms")
UNIT_STATUS = _reg("sm_UnitStatus")
MODE_STATUS = _reg("ModeStatus")
ACTUAL_SETPOINT = _reg("Actual_Setpoint")
FAN_INTEGRATION_REQUEST = _reg(
    "FanIntegration_Request"
)  # INT fan request, x0.01 %; 0 through DEU (T16, T18)
FAN_MANUAL_REQUEST = _reg("SupplyFan_ManualRequest")  # mirror of PM20, x0.01 %
FAN_RPM = _reg("actRPMsupplyFan")  # 0 unless an input is allocated to the tachometer
FAN_STATUS = _reg("SupplyFan_Status")
DEHUM_REQUEST = _reg("DehumRequest")
COMPRESSOR_STATUS = _reg("CmpStatus")
CONDENSER_VALVE = _reg("outDO_WaterCond")
WATER_VALVE_PUMP = _reg("outDO_WaterFlow")
DAMPER = _reg("outDO_RecircDamper")
SEASON_READBACK = _reg("Mode_OperatingMode")  # 0 summer, 1 winter, 2 auto

# --- holding registers (FC 03/06/16) -----------------------------------------
BMS_ON = _reg("Status_OnOff_byBMS")
INT_REQUEST = _reg("Status_Integ_byBMS")  # integration / active cooling
DEU_REQUEST = _reg("Status_Dehum_byBMS")  # dehumidify
SUMMER_SETPOINT = _reg("SEtC_SummerSetpoint")  # x0.1 degC
WINTER_SETPOINT = _reg("SEtH_WinterSetpoint")
HUMIDITY_SETPOINT = _reg("PU01")
FAN_HOURS = _reg("PM01")  # write 0 resets AL22
FAN_MANUAL = _reg("PM20")  # x0.01 %
PC07_MAX_WATER = _reg("PC07")  # x0.1 degC
PF26_FAN_POST_RUN = _reg("PF26")  # x0.01 %, the fan's run-on speed
PU02_WINTER_DEHUM = _reg("PU02")  # 0 = no dehumidifying in winter (factory)
PU05_DEHUM_IN_COOLING = _reg("PU05")
PU07_DEHUM_DIFF = _reg("PU07")  # %RH; auto DEU on above PU01 + PU07, off below PU01
PF07_FAN_MIN_VMC = _reg("PF07")  # x0.01 %
PF12_TEMP_DEAD_BAND = _reg("PF12")  # x0.1 degC; auto INT around SEtC / SEtH
PF09_FAN_MAX_INT = _reg("PF09")
PF10_FAN_MAX_DEU = _reg("PF10")
PS01_DAMPER_PRESTART = _reg("PS01")  # s
PH01_ONOFF_DISPLAY = _reg("PH01")
PH02_ONOFF_BMS = _reg("PH02")
PH09_WINTER_SETPOINT_MIN = _reg("PH09")  # x0.1 degC; SEtH clamp
PH10_WINTER_SETPOINT_MAX = _reg("PH10")
PG02_INTEGRATION = _reg("PG02")
HA00_PROBE_SOURCE = _reg("HA00")
HA02_AI2 = _reg("HA02")
HA03_AI3 = _reg("HA03")
HB04_SEASON = _reg("HB04")
PF27_FAN_MIN_INT = _reg("PF27")
PF28_FAN_MIN_DEU = _reg("PF28")
PH27_INT_BMS = _reg("PH27")
PH28_DEU_BMS = _reg("PH28")
PU11_EVAPORATOR_SETPOINT = _reg("PU11")  # x0.1 degC
PU12_EVAPORATOR_BAND = _reg("PU12")  # x0.1 degC
PU13_MIN_ROOM_TEMP = _reg("PU13")  # x0.1 degC
PH29_HUM_MIN = _reg("PH29")
PH30_HUM_MAX = _reg("PH30")

# Alarm reset registers {address: alarm}: writing 1 to BMS_ALnn resets ALnn. Not
# every alarm has one, so the addresses do not follow the alarm numbers.
ALARM_RESETS = {
    row.address: row.name.removeprefix("BMS_")
    for row in _REG.rows
    if row.name.startswith("BMS_AL")
}

# Writes that only take effect while their "by BMS" enable is set (handbook /
# MODBUS_REGISTERS.md section 4).
ENABLE_FOR = {
    BMS_ON: PH02_ONOFF_BMS,
    DEU_REQUEST: PH28_DEU_BMS,
    INT_REQUEST: PH27_INT_BMS,
}


# Unwired analog input (MODBUS_REGISTERS.md section 5.4).
PROBE_SENTINEL = 0x8004

# Input allocations that can carry the fan tachometer (input function 45 / 46
# on a digital input; MODBUS_REGISTERS.md sections 7 and 8, UNIT_BEHAVIOUR.md 9.1):
# AI2/AI3 (HA02, HA03) are not among them: there 45/46 are the room probes.
TACHOMETER_ALLOCATIONS = tuple(
    _reg(code)
    for code in (
        "HA01",
        *(f"HA{n:02d}" for n in range(4, 19)),
        *("HB01", "HB02", "HB05", "HB06", "HB07"),
    )
)
TACHOMETER_CODES = (45, 46)

ROOM_TEMP_PROBE_CODES = (45,)
ROOM_HUMIDITY_PROBE_CODES = (53, 54)
# HA00 values whose display supplies the room humidity (CNU / EPJ / CNU2, T + H).
DISPLAY_HUMIDITY_SOURCES = (2, 4, 6)
# HA00 values whose display supplies the room temperature (every display).
DISPLAY_TEMP_SOURCES = (1, 2, 3, 4, 5, 6)

SEASON_SUMMER = 4  # HB04 values
SEASON_WINTER = 3


def alarm_bit(code: str) -> tuple[int, int]:
    """(register, bit) of alarm ``ALnn``."""
    n = int(code.upper().removeprefix("AL"))
    if 1 <= n <= 16:
        return ALARMS_1, n - 1
    if 17 <= n <= 32:
        return ALARMS_2, n - 17
    if 33 <= n <= 48:
        return ALARMS_3, n - 33
    raise ValueError(f"unknown alarm {code!r}")
