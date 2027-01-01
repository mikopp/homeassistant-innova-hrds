"""Register addresses the simulator models (direct PDU addresses).

Written out here and not taken from the integration's ``registers.py``, so that a
wrong address there fails a test instead of being copied (ADR-0019). Every address
is followed by its register name; ``tests/wiring_check.py`` compares both with
``doc/references/MODBUS_REGISTERS.md`` (ADR-0040).
"""

# --- input registers (FC 04) -------------------------------------------------
# packed: bits 0-1 on/off, 4-5 DEU, 6-7 INT contact
REMOTE_CONTACT = 257  # Packed_logicDI1
ROOM_TEMP = 499  # AI_TreturnRoom; x0.1 degC, INT16
OUTDOOR_TEMP = 500  # AI_Toutdoor
WATER_TEMP = 501  # AI_Twater
EXHAUST_TEMP = 502  # AI_Texhaust
SUPPLY_TEMP = 503  # AI_Tdischarge
EVAPORATOR_TEMP = 511  # AI_Tevaporation; x0.1 degC, INT16
ROOM_HUMIDITY = 505  # AI_HretRoom; %RH
AIR_QUALITY = 506  # AI_AirQuality
FAN_OUTPUT = 639  # outAO_SupplyFan; x0.01 %
COMPRESSOR_OUTPUT = 641  # outAO_Cmp; x0.01 %
ALARMS_1 = 768  # PackedAlarm_1; bit n = AL(n+1)
ALARMS_2 = 769  # PackedAlarm_2; bit n = AL(n+17)
ALARMS_3 = 770  # PackedAlarm_3; bit n = AL(n+33)
ANY_ALARM = 1103  # OR_Alarms
UNIT_STATUS = 1104  # sm_UnitStatus
MODE_STATUS = 1110  # ModeStatus
ACTUAL_SETPOINT = 1111  # Actual_Setpoint
# INT fan request, x0.01 %; 0 through DEU (T16, T18)
FAN_INTEGRATION_REQUEST = 1112  # FanIntegration_Request
FAN_MANUAL_REQUEST = 1114  # SupplyFan_ManualRequest; mirror of PM20, x0.01 %
FAN_RPM = 1117  # actRPMsupplyFan; 0 unless an input is allocated to the tachometer
FAN_STATUS = 1119  # SupplyFan_Status
DEHUM_REQUEST = 1121  # DehumRequest
COMPRESSOR_STATUS = 1122  # CmpStatus
CONDENSER_VALVE = 1124  # outDO_WaterCond
WATER_VALVE_PUMP = 1126  # outDO_WaterFlow
DAMPER = 1134  # outDO_RecircDamper
SEASON_READBACK = 1583  # Mode_OperatingMode; 0 summer, 1 winter, 2 auto

# --- holding registers (FC 03/06/16) -----------------------------------------
BMS_ON = 1105  # Status_OnOff_byBMS
INT_REQUEST = 1139  # Status_Integ_byBMS; integration / active cooling
DEU_REQUEST = 1140  # Status_Dehum_byBMS; dehumidify
SUMMER_SETPOINT = 1584  # SEtC_SummerSetpoint; x0.1 degC
WINTER_SETPOINT = 1585  # SEtH_WinterSetpoint
HUMIDITY_SETPOINT = 1586  # PU01_Humidity_Setpoint
FAN_HOURS = 1604  # PM01_SupplyFan_Hours (Low); write 0 resets AL22
FAN_MANUAL = 1614  # PM20_SupplyFan_Manual; x0.01 %
PC07_MAX_WATER = 1633  # PC07_SummerCommutationWater; x0.1 degC
PF26_FAN_POST_RUN = 1637  # PF26_SupplyFan_PostSpeed; x0.01 %, the fan's run-on speed
# 0 = no dehumidifying in winter (factory)
PU02_WINTER_DEHUM = 1689  # PU02_EnableWinterDehum
# 1 = AL03 does not block DEU
PU03_DEHUM_IN_AL03 = 1690  # PU03_EnableDehumHighTemp
PU05_DEHUM_IN_COOLING = 1692  # PU05_ForceDehumInCooling
# x0.1 degC; summer water below it: no compressor, unless PU09's second step
PU08_COLD_WATER = 1695  # PU08_SetpointOnlyWaterDehum
PU09_SECOND_STEP = 1696  # PU09_EnableCmpSecondStep
# %RH; auto DEU on above PU01 + PU07, off below PU01
PU07_DEHUM_DIFF = 1694  # PU07_Dehumidity_Diff
PF07_FAN_MIN_VMC = 1644  # PF07_MinSpeedSupplyFan_VMC; x0.01 %
# x0.1 degC; auto INT around SEtC / SEtH
PF12_TEMP_DEAD_BAND = 1649  # PF12_DeadZone_Integration
PF09_FAN_MAX_INT = 1646  # PF09_MaxSpeedFan_Integ
PF10_FAN_MAX_DEU = 1647  # PF10_MaxSpeedFan_Dehum
PS01_DAMPER_PRESTART = 1698  # PS01_PreStartTime_RecircDamper; s
PH01_ONOFF_DISPLAY = 1777  # PH01_Enable_OnOffByKey
PH02_ONOFF_BMS = 1778  # PH02_Enable_OnOffByBMS
PH07_SUMMER_SETPOINT_MIN = 1783  # PH07_MinValue_SetpointCold; x0.1 degC; SEtC clamp
PH09_WINTER_SETPOINT_MIN = 1785  # PH09_MinValue_SetpointHot; x0.1 degC; SEtH clamp
PH10_WINTER_SETPOINT_MAX = 1786  # PH10_MaxValue_SetpointHot
PG02_INTEGRATION = 1798  # PG02_EnableIntegration
HA00_PROBE_SOURCE = 1803  # T/H Probe Source (HA00)
HA02_AI2 = 1805  # HA02_AI2_Allocation
HA03_AI3 = 1806  # HA03_AI3_Allocation
HB04_SEASON = 1825  # DI4_Configuration (HB04)
PF27_FAN_MIN_INT = 1852  # PF27_MinSpeedFan_Integ
PF28_FAN_MIN_DEU = 1853  # PF28_MinSpeedFan_Dehum
PH27_INT_BMS = 1869  # PH27_Enable_IntegByBMS
PH28_DEU_BMS = 1870  # PH28_Enable_DehumByBMS
PU11_EVAPORATOR_SETPOINT = 1873  # PU11_Evaporation_Setpoint; x0.1 degC
PU12_EVAPORATOR_BAND = 1874  # PU12_Evaporation_DeadZone; x0.1 degC
PU13_MIN_ROOM_TEMP = 1889  # PU13_MinTRoom_disableDEU; x0.1 degC
PE27_FULL = 1882  # PE27_MaxRPS_Cmp; rps at 100 %
PE28_START = 1883  # PE28_Frequency_Level1; rps
PH29_HUM_MIN = 1892  # PH29_Min_Humidity_Setpoint
PH30_HUM_MAX = 1893  # PH30_Max_Humidity_Setpoint

# Alarm reset registers {address: alarm}: writing 1 to BMS_ALnn resets ALnn. Not
# every alarm has one, so the addresses do not follow the alarm numbers.
ALARM_RESETS = {
    779: "AL01",  # BMS_AL01
    780: "AL02",  # BMS_AL02
    781: "AL07",  # BMS_AL07
    782: "AL08",  # BMS_AL08
    783: "AL09",  # BMS_AL09
    784: "AL10",  # BMS_AL10
    785: "AL11",  # BMS_AL11
    786: "AL12",  # BMS_AL12
    787: "AL13",  # BMS_AL13
    788: "AL14",  # BMS_AL14
    789: "AL15",  # BMS_AL15
    790: "AL17",  # BMS_AL17
    791: "AL18",  # BMS_AL18
    792: "AL19",  # BMS_AL19
    793: "AL21",  # BMS_AL21
    794: "AL26",  # BMS_AL26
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
# on a digital input; MODBUS_REGISTERS.md sections 7 and 8, UNIT_BEHAVIOUR.md 6.1):
# AI2/AI3 (HA02, HA03) are not among them: there 45/46 are the room probes.
TACHOMETER_ALLOCATIONS = (
    1804,  # HA01
    1807,  # HA04
    1808,  # HA05
    1809,  # HA06
    1810,  # HA07
    1822,  # HB01
    1823,  # HB02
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
