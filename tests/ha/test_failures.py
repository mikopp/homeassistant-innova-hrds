"""Device and transport failures: what the user sees in Home Assistant."""

from __future__ import annotations

import time
from datetime import timedelta
from types import SimpleNamespace

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.exceptions import HomeAssistantError

from tests.sim import registers as R

from .conftest import CLIMATE, add_entry, allow_operation, set_hvac_mode


async def test_offline_goes_unavailable_and_recovers(setup, clock):
    s = setup
    await s.sim.stop()
    await clock.poll()
    for platform, key in (
        ("sensor", "unit_status"),
        ("sensor", "water_temperature"),
        ("climate", CLIMATE),
        ("binary_sensor", "supply_fan_running"),
        ("sensor", "supply_fan_airflow"),
    ):
        assert s.state(platform, key).state == STATE_UNAVAILABLE, key
    await s.sim.start()
    await clock.poll()
    assert s.state("sensor", "unit_status").state == "off_by_bms"
    assert s.state("climate", CLIMATE).state == "off"


async def test_unanswered_requests_time_out(setup, clock):
    """A gateway that accepts the connection but answers too late.

    pymodbus hands a late answer to the *next* request; the hub must not decode
    one block's registers as another's (that showed e.g. off_by_display for a
    running unit). Unavailable is right, a wrong value is not.
    """
    s = setup
    s.sim.delay = 3.5  # past the client's 3 s timeout
    started = time.monotonic()
    await clock.poll()
    assert s.state("sensor", "unit_status").state == STATE_UNAVAILABLE
    assert time.monotonic() - started < 60, "a dead link must fail fast"
    s.sim.delay = 0
    await clock.poll()
    assert s.state("sensor", "unit_status").state == "off_by_bms"


async def test_one_bad_address_does_not_blank_the_block(setup, clock):
    s = setup
    s.sim.illegal_addresses = {R.ROOM_HUMIDITY}  # inside the 499+13 block
    s.device.set_water_temperature(21.4)
    await clock.poll()
    assert float(s.state("sensor", "water_temperature").state) == 21.4
    assert s.state("sensor", "unit_status").state == "off_by_bms"


async def test_a_register_that_stops_answering_goes_unavailable(setup, clock):
    """No stale reading: the entity must not keep its last value forever."""
    s = setup
    s.device.set_water_temperature(21.4)
    await clock.poll()
    assert float(s.state("sensor", "water_temperature").state) == 21.4

    s.sim.illegal_addresses = {R.WATER_TEMP}
    s.device.set_water_temperature(30.0)  # would show if the old value were kept
    await clock.poll()
    assert s.state("sensor", "water_temperature").state == STATE_UNAVAILABLE
    assert s.state("sensor", "unit_status").state == "off_by_bms", "rest is intact"

    s.sim.illegal_addresses = set()
    await clock.poll()
    assert float(s.state("sensor", "water_temperature").state) == 30.0


async def test_rejected_write_raises(setup, clock):
    s = setup
    await allow_operation(s)
    s.sim.reject_writes = {R.DEU_REQUEST}
    with pytest.raises(HomeAssistantError, match="Modbus write to dehumidify"):
        await s.service("climate", "set_hvac_mode", CLIMATE, hvac_mode="dry")
    assert s.device.holding[R.BMS_ON] == 0, "unit must not start after a failed request"


async def test_off_switches_the_unit_off_when_a_request_cannot_be_cleared(setup, clock):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    s.sim.reject_writes = {R.DEU_REQUEST}
    with pytest.raises(HomeAssistantError, match="Modbus write to dehumidify"):
        await s.service("climate", "set_hvac_mode", CLIMATE, hvac_mode="off")
    # The request is still latched: only switching the unit off stops it.
    assert s.device.holding[R.DEU_REQUEST] == 1
    assert s.device.holding[R.BMS_ON] == 0


async def test_off_reports_the_request_failure_when_the_unit_off_fails_too(
    setup, clock
):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    s.sim.reject_writes = {R.DEU_REQUEST, R.BMS_ON}
    with pytest.raises(HomeAssistantError, match="Modbus write to dehumidify"):
        await s.service("climate", "set_hvac_mode", CLIMATE, hvac_mode="off")


@pytest.mark.parametrize(
    ("alarm", "key"),
    [
        ("AL11", "alarm_compressor_lowpressure"),
        ("AL12", "alarm_compressor_highpressure"),
    ],
)
async def test_compressor_alarms(setup, clock, alarm, key):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    assert s.state("climate", CLIMATE).attributes["hvac_action"] == "drying"
    s.device.raise_alarm(alarm)
    await clock.poll()
    assert s.state("binary_sensor", key).state == "on"
    assert s.state("binary_sensor", "alarm_active").state == "on"
    assert s.state("sensor", "compressor_status").state == "alarm"
    # The request is still latched, so the unit reports drying without the
    # compressor; the alarm is visible on its own entities.
    assert s.state("climate", CLIMATE).attributes["hvac_action"] == "drying"
    s.device.clear_alarm(alarm)
    await clock.poll()
    assert s.state("binary_sensor", key).state == "off"
    assert s.state("sensor", "compressor_status").state == "on"


async def test_dirty_filter_alarm(setup, clock):
    s = setup
    s.device.raise_alarm("AL22")
    await clock.poll()
    assert s.state("binary_sensor", "alarm_dirty_filter").state == "on"


async def test_invalid_season_config_raises_al25(setup, clock):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    s.device.set_holding(R.HB04_SEASON, 7)  # someone mis-set HB04 on the unit
    await clock.poll()
    assert s.state("binary_sensor", "alarm_active").state == "on"
    assert s.state("sensor", "compressor_status").state == "off"
    assert s.state("select", "season").state == STATE_UNKNOWN


@pytest.mark.parametrize(
    ("alarm", "attr"), [("AL28", "current_temperature"), ("AL34", "current_humidity")]
)
@pytest.mark.parametrize("sim_options", [{"overlays": ("display_with_probes",)}])
@pytest.mark.parametrize("entry_options", [{"has_display": True}])
async def test_probe_alarm_blanks_climate_reading(setup, clock, alarm, attr):
    s = setup
    assert s.state("climate", CLIMATE).attributes[attr] is not None
    s.device.raise_alarm(alarm)
    await clock.poll()
    # HA drops current_humidity from the attributes when it is None.
    assert s.state("climate", CLIMATE).attributes.get(attr) is None


@pytest.mark.parametrize("sim_options", [{"overlays": ("display_with_probes",)}])
@pytest.mark.parametrize("entry_options", [{"has_display": True}])
async def test_unplugged_probe_is_unknown_not_stale(setup, clock):
    s = setup
    assert float(s.state("sensor", "room_temperature").state) == 22.5
    s.device.unplug_probe(R.ROOM_TEMP)
    await clock.poll()
    assert s.state("sensor", "room_temperature").state == STATE_UNKNOWN
    assert s.state("climate", CLIMATE).attributes["current_temperature"] is None
    assert s.state("binary_sensor", "temp_probe_ok").state == "off"  # AL28 raised


async def test_water_circuit_problems(setup, clock):
    s = setup
    await allow_operation(s)
    await set_hvac_mode(s, clock, "dry")
    assert s.state("sensor", "water_check").state == "ok"

    s.device.set_pump_fault(True)
    await clock.poll()
    issues = s.state("sensor", "water_check").attributes["issues"]
    assert issues == ["pump_off_while_compressor_runs"]
    s.device.set_pump_fault(False)

    for celsius, expected in (
        (30.0, []),  # PC07 itself
        (30.1, ["water_too_warm"]),
        (10.0, []),  # PU08 itself
        (9.9, ["water_below_compressor_limit"]),
    ):
        s.device.set_water_temperature(celsius)
        await clock.poll()
        state = s.state("sensor", "water_check")
        assert state.attributes.get("issues", []) == expected, celsius
    s.device.set_water_temperature(18.0)

    for alarm, issue in (
        ("AL03", "high_water_temperature_alarm"),
        ("AL04", "low_water_temperature_alarm"),
        ("AL16", "antifreeze_alarm"),
    ):
        s.device.raise_alarm(alarm)
        await clock.poll()
        assert issue in s.state("sensor", "water_check").attributes["issues"]
        s.device.clear_alarm(alarm)
    await clock.poll()
    assert s.state("sensor", "water_check").state == "ok"


@pytest.mark.parametrize("entry_options", [{"allow_winter_heating": True}])
@pytest.mark.parametrize("celsius", [35.0, 9.0])
async def test_summer_water_limits_are_not_judged_in_winter(setup, clock, celsius):
    """PC07 and PU08 are summer limits; heating water is 25-35 °C (HB 10)."""
    s = setup
    await allow_operation(s)
    await s.service("select", "select_option", "season", option="winter")
    await clock.settle()
    s.device.set_water_temperature(celsius)
    await set_hvac_mode(s, clock, "heat")
    assert s.state("sensor", "water_valve_pump").state == "on"
    assert s.state("sensor", "water_check").attributes.get("issues", []) == []


# ---- evaporator_above_target (water check) --------------------------------


@pytest.fixture
def poll_minutes(clock, monkeypatch):
    """Poll once a minute, with the hub's clock moving along.

    Only the integration's own ``time`` is shifted; pymodbus and the event loop
    keep the real one.
    """
    monkeypatch.setattr(
        "custom_components.innova_hrds.time",
        SimpleNamespace(
            monotonic=lambda: time.monotonic() + clock.offset.total_seconds()
        ),
    )

    async def _poll(minutes: int) -> None:
        for _ in range(minutes):
            await clock.advance(60)

    return _poll


def set_evaporator(s, celsius: float) -> None:
    s.device.set_input(R.EVAPORATOR_TEMP, round(celsius * 10))


def evaporator_issue(s) -> bool:
    state = s.state("sensor", "water_check")
    found = "evaporator_above_target" in state.attributes.get("issues", [])
    if found:
        assert state.state == "attention"
    return found


async def start_dehumidifying(s, clock, evaporator: float = 12.0) -> None:
    """Compressor on, first seen by the refresh this call ends with."""
    await allow_operation(s)
    set_evaporator(s, evaporator)
    await set_hvac_mode(s, clock, "dry")
    assert s.state("sensor", "compressor_status").state == "on"


async def test_evaporator_normal_run_is_no_problem(setup, clock, poll_minutes):
    """The start and settled values recorded on the reference unit (T12, T18)."""
    s = setup
    await start_dehumidifying(s, clock, 18.2)
    for celsius in (6.2, -9.6, -6.7, 1.2, 4.7, 6.5, *(6.3, 6.7) * 6):
        set_evaporator(s, celsius)
        await poll_minutes(1)
        assert not evaporator_issue(s)
    assert s.state("sensor", "water_check").state == "ok"


async def test_evaporator_too_warm_after_ten_minutes(setup, clock, poll_minutes):
    s = setup
    await start_dehumidifying(s, clock)
    s.device.clear_write_log()
    await poll_minutes(9)
    assert not evaporator_issue(s), "still settling"
    await poll_minutes(1)
    assert evaporator_issue(s)

    set_evaporator(s, 6.5)
    await poll_minutes(1)
    assert not evaporator_issue(s), "cooled down"

    # Late in the run it has to stay warm: one reading is not enough.
    set_evaporator(s, 12.0)
    await poll_minutes(2)
    assert not evaporator_issue(s)
    await poll_minutes(1)
    assert evaporator_issue(s)
    assert s.device.write_log == [], "report only"

    await set_hvac_mode(s, clock, "off")
    assert not evaporator_issue(s), "compressor stopped"


@pytest.mark.parametrize("break_by", ["stop", "unknown", "offline"])
async def test_evaporator_time_starts_over_after_a_break(
    setup, clock, poll_minutes, break_by
):
    s = setup
    await start_dehumidifying(s, clock)
    await poll_minutes(8)
    if break_by == "stop":
        s.device.force_input(R.COMPRESSOR_STATUS, 3)  # Wait ON
    elif break_by == "unknown":
        s.device.force_input(R.COMPRESSOR_STATUS, 99)
    else:
        await s.sim.stop()
    await poll_minutes(1)
    s.device.force_input(R.COMPRESSOR_STATUS, None)
    if break_by == "offline":
        await s.sim.start()
    await poll_minutes(10)  # the first of them sees it on again
    assert not evaporator_issue(s)
    await poll_minutes(1)
    assert evaporator_issue(s)


async def test_evaporator_not_judged_with_an_integration_request(
    setup, clock, poll_minutes
):
    s = setup
    await start_dehumidifying(s, clock)
    s.device.set_holding(R.INT_REQUEST, 1)
    await poll_minutes(15)
    assert s.state("binary_sensor", "dehumidify_request").state == "on"
    assert not evaporator_issue(s)
    # The ten minutes count dehumidifying only.
    s.device.set_holding(R.INT_REQUEST, 0)
    await poll_minutes(10)
    assert not evaporator_issue(s)
    await poll_minutes(1)
    assert evaporator_issue(s)


@pytest.mark.parametrize("sim_options", [{"overlays": ("display_with_probes",)}])
@pytest.mark.parametrize("entry_options", [{"has_display": True}])
@pytest.mark.parametrize(("room", "judged"), [(300, False), (180, True)])
async def test_evaporator_not_judged_while_the_unit_may_cool_by_itself(
    setup, clock, poll_minutes, room, judged
):
    """The unit's own INT is not readable, only the room temperature is."""
    s = setup
    s.device.set_input(R.ROOM_TEMP, room)
    await start_dehumidifying(s, clock)
    await poll_minutes(11)
    assert evaporator_issue(s) is judged


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_evaporator_not_judged_with_another_setpoint(setup, clock, poll_minutes):
    s = setup
    await start_dehumidifying(s, clock)
    await poll_minutes(10)
    assert evaporator_issue(s)
    # Changed from Home Assistant: seen at once, no refresh of the menu needed.
    await s.service("number", "set_value", "inst_pu11", value=11)
    assert not evaporator_issue(s)
    await poll_minutes(12)
    assert not evaporator_issue(s)
    # Back at the default the evaporator gets its ten minutes to settle again.
    await s.service("number", "set_value", "inst_pu11", value=6)
    await poll_minutes(9)
    assert not evaporator_issue(s)
    await poll_minutes(1)
    assert evaporator_issue(s)


@pytest.mark.parametrize("entry_options", [{"installer_device": True}])
async def test_evaporator_gets_ten_minutes_after_a_new_setpoint(
    setup, clock, poll_minutes
):
    """A change inside the judged range, seen long after the last poll."""
    s = setup
    await start_dehumidifying(s, clock)
    await poll_minutes(10)
    assert evaporator_issue(s)
    clock.offset += timedelta(seconds=50)
    await s.service("number", "set_value", "inst_pu11", value=8)
    assert not evaporator_issue(s)
    await poll_minutes(9)
    assert not evaporator_issue(s)
    await poll_minutes(2)
    assert evaporator_issue(s)


@pytest.mark.parametrize(
    ("setpoint", "expected"), [(50, True), (100, True), (101, False), (110, False)]
)
async def test_evaporator_judged_across_the_dehumidify_range(
    hass, sim, clock, poll_minutes, setpoint, expected
):
    sim.device.set_holding(R.PU11_EVAPORATOR_SETPOINT, setpoint)
    s = await add_entry(hass, sim)
    await start_dehumidifying(s, clock)
    await poll_minutes(11)
    assert evaporator_issue(s) is expected
    await hass.config_entries.async_unload(s.entry.entry_id)


@pytest.mark.parametrize("setting", [5.0, 10.0])
async def test_evaporator_judged_at_the_setpoint_a_request_wrote(
    setup, clock, poll_minutes, setting
):
    """PU11 is read back after each write, or a cooling setpoint passes as 6 °C."""
    s = setup
    await allow_operation(s)
    await s.service("switch", "turn_on", "evaporator_setpoint_per_request")
    await s.service(
        "number", "set_value", "evaporator_setpoint_dehumidify", value=setting
    )
    await start_dehumidifying(s, clock)
    assert s.device.holding[R.PU11_EVAPORATOR_SETPOINT] == setting * 10
    await poll_minutes(11)
    assert evaporator_issue(s)
    # Cooling, then the integration request off by itself: PU11 stays at 11 °C.
    await set_hvac_mode(s, clock, "cool")
    await s.service("switch", "turn_off", "integration_request")
    await poll_minutes(15)
    assert s.state("binary_sensor", "dehumidify_request").state == "on"
    assert s.state("sensor", "compressor_status").state == "on"
    assert s.device.holding[R.PU11_EVAPORATOR_SETPOINT] == 110
    assert not evaporator_issue(s)


@pytest.mark.parametrize(
    ("band", "evaporator", "expected"),
    [
        (15, 7.5, False),  # PU11 + PU12 = 7.5, the reference unit
        (15, 7.6, True),
        (5, 7.0, False),  # never below the handbook's 7.0
        (5, 7.1, True),
        (30, 8.9, False),
        (30, 9.1, True),
    ],
)
async def test_evaporator_limit_follows_the_dead_band(
    hass, sim, clock, poll_minutes, band, evaporator, expected
):
    sim.device.set_holding(R.PU12_EVAPORATOR_BAND, band)
    s = await add_entry(hass, sim)
    await start_dehumidifying(s, clock, evaporator)
    await poll_minutes(11)
    assert evaporator_issue(s) is expected
    await hass.config_entries.async_unload(s.entry.entry_id)


@pytest.mark.parametrize(
    "missing",
    [
        R.PU11_EVAPORATOR_SETPOINT,
        R.PU12_EVAPORATOR_BAND,
        R.EVAPORATOR_TEMP,
        R.DEHUM_REQUEST,
        R.INT_REQUEST,
    ],
)
async def test_evaporator_not_judged_on_unknown_values(
    hass, sim, clock, poll_minutes, missing
):
    s = await add_entry(hass, sim)
    await start_dehumidifying(s, clock)
    if missing == R.EVAPORATOR_TEMP:
        sim.device.unplug_probe(missing)
    else:
        sim.illegal_addresses = {missing}
    await hass.config_entries.async_reload(s.entry.entry_id)
    await hass.async_block_till_done()
    await poll_minutes(12)
    assert s.state("sensor", "compressor_status").state == "on"
    assert not evaporator_issue(s)
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_evaporator_time_starts_over_after_a_restart(setup, clock, poll_minutes):
    s = setup
    await start_dehumidifying(s, clock)
    await poll_minutes(10)
    assert evaporator_issue(s)
    await s.hass.config_entries.async_reload(s.entry.entry_id)
    await s.hass.async_block_till_done()
    await poll_minutes(9)
    assert not evaporator_issue(s)
    await poll_minutes(1)
    assert evaporator_issue(s)


async def test_gateway_that_drops_large_reads(hass, sim, clock, caplog):
    """A unit/gateway that never answers reads above a few registers.

    This is what a real HRDS+ behind an RS-485 gateway did with 120-register
    reads: no reply at all, so the entry never loaded. The hub must find a
    size that works, keep it, and not pay the timeout on every poll.
    """
    sim.max_count = 4
    s = await add_entry(hass, sim)
    assert s.entry.state is ConfigEntryState.LOADED
    assert s.state("sensor", "unit_status").state == "off_by_bms"
    assert "reading at most" in caplog.text

    sim.oversized_reads = 0
    sim.read_log.clear()
    started = time.monotonic()
    await clock.poll()
    assert sim.oversized_reads == 0, "the smaller block size is kept"
    assert max(count for _kind, _addr, count in sim.read_log) <= 4
    assert time.monotonic() - started < 3, "no timeout on later polls"
    assert s.state("sensor", "unit_status").state == "off_by_bms"
    await hass.config_entries.async_unload(s.entry.entry_id)


async def test_dead_link_is_not_mistaken_for_a_size_limit(setup, clock):
    """No answer at all: fail the poll fast instead of shrinking the blocks."""
    s = setup
    s.sim.read_log.clear()
    await clock.poll()
    healthy = list(s.sim.read_log)
    s.sim.delay = 3.5
    await clock.poll()
    assert s.state("sensor", "unit_status").state == STATE_UNAVAILABLE
    s.sim.delay = 0
    await clock.poll()
    assert s.state("sensor", "unit_status").state != STATE_UNAVAILABLE
    s.sim.read_log.clear()
    await clock.poll()
    assert s.sim.read_log == healthy  # as many registers per read as before
