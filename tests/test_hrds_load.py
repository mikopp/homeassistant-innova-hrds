"""scripts/hrds_load.py: the real program and client against the simulator.

It writes to a real unit, so the expectations come from ADR-0041 and the
vendor's table, not from the program.
"""

from __future__ import annotations

import io
import json
import re
import sys

import pytest

from tests.test_hrds_parameters import (  # noqa: F401  (unit, a fixture)
    VENDOR,
    Run,
    Terminal,
    address,
    by_address,
    raws,
    unit,
)

import hrds_load as program  # isort: skip
import hrds_parameters as restore_program  # isort: skip

# hej.luft's table of 2026-02-25, HRDS+30, firmware 9.2: register (counted from
# 0 here, from 1 there) and raw value.
TABLE = {
    1638: 10,
    1640: 0,
    1666: 120,
    1669: 5500,
    1683: 30,
    1684: 60,
    1698: 20,
    1727: 3,
    1732: 600,
    1791: 16,
    1850: 99,
    1871: 5500,
    1874: 10,
    1887: 255,
}
# As the reference unit was shipped (UNIT_BEHAVIOUR.md §15); Pb01 fits already.
SHIPPED = {
    1638: 60,
    1640: 30,
    1666: 180,
    1669: 5000,
    1684: 360,
    1698: 90,
    1727: 5,
    1732: 900,
    1791: 15,
    1850: 60,
    1871: 5000,
    1874: 15,
    1887: 90,
}
FAN, VALVE = "kyPF01_MinTimeOnFan", "kyPb01_DelayOff_WaterValve"


@pytest.fixture
def box(unit, tmp_path, monkeypatch):  # noqa: F811
    """The simulated unit as shipped, and an empty current folder."""
    monkeypatch.chdir(tmp_path)
    unit.set({**TABLE, **SHIPPED})
    unit.device.clear_write_log()
    return unit


def load(box, *argv: object) -> Run:
    box.log.clear()
    box.device.clear_write_log()
    code = program.main(["127.0.0.1", "--port", str(box.sim.port), *map(str, argv)])
    out, err = box.capsys.readouterr()
    return Run(code, out, err)


@pytest.fixture
def file(tmp_path):
    def write(values: dict[str, int], firmware: str | None = "9.2", **more):
        content = {
            "format": "hrds-parameters",
            "version": 1,
            "device": {"firmware": firmware},
            "parameters": {
                key: {"register": address(key), "raw": raw}
                for key, raw in values.items()
            },
        }
        path = tmp_path / "values.json"
        path.write_text(json.dumps(content | more), encoding="utf-8")
        return path

    return write


def undo_files(tmp_path) -> list:
    return sorted(tmp_path.glob("HRDS_undo_*.json"))


def test_the_vendors_table_equals_the_parameter_file():
    held = by_address(raws(VENDOR["HRDS+30_noDisplay_FW9.2"].read_bytes()))
    assert {at: held[at] for at in TABLE} == TABLE


@pytest.fixture
def values(tmp_path):
    """The vendor's table as a file, outside the current folder."""
    keys = {
        address(key): key
        for key in raws(VENDOR["HRDS+30_noDisplay_FW9.2"].read_bytes())
    }
    content = {
        "format": "hrds-parameters",
        "version": 1,
        "comment": "A list by hej.luft",
        "device": {"model": "HRDS+ 30", "firmware": "9.2"},
        "parameters": {
            keys[at]: {"register": at, "raw": raw} for at, raw in TABLE.items()
        },
    }
    path = tmp_path.parent / f"{tmp_path.name}_values.json"
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


PLAIN = {
    "kyFSC_SupplyFan_Comfort": 5500,
    "kyFRN_ReturnFan_Night": 3500,
    "kyPM82_Calibration_WaterProbe": -5,
    "kyPM03_Limit_CmpHours": 15000,
    "kyPH30_MaxValue_SetpointHumidity": 70,
    "kyLNG_Language": 1,
}


def test_plain_settings_outside_the_table_are_written(box, file):
    run = load(box, file(PLAIN), "--apply", "--yes")
    assert run.code == 0, run.out + run.err
    assert {key: box.raw(address(key)) for key in PLAIN} == PLAIN


@pytest.mark.parametrize("options", [(), ("--yes",)])
def test_dry_run_by_default(box, tmp_path, options, values):
    run = load(box, values, *options)
    assert (run.code, box.touched("write")) == (0, set())
    assert "13 of 14 writable registers differ" in run.out
    assert "HRDS+ 30, firmware 9.2" in run.out and "A list by hej.luft" in run.out
    assert not list(tmp_path.iterdir())


def test_apply_writes_only_what_differs(box, values):
    run = load(box, values, "--apply", "--yes")
    assert run.code == 0 and "13 of 13 parameters written and read back" in run.out
    assert dict(box.written) == {at: TABLE[at] for at in SHIPPED}
    assert len(box.written) == len(SHIPPED)
    assert {at: box.raw(at) for at in TABLE} == TABLE
    again = load(box, values, "--apply", "--yes")
    assert (again.code, box.written) == (0, []) and "Nothing to write" in again.out


@pytest.mark.parametrize("answer", ["n\n", "\n", None])
def test_no_yes_writes_nothing(box, tmp_path, monkeypatch, answer, values):
    if answer is not None:
        monkeypatch.setattr(sys, "stdin", Terminal(answer))
    run = load(box, values, "--apply")
    assert (run.code, box.touched("write")) == (1, set())
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "key",
    [
        "kyPH15_RestoreDefault",
        "kyPH18_HistoryReset",
        "kyStartHoliday_custom",
        "kyPT01_Enable_TestMode",
        "kyPSd1_UserPassword",
        "kyPH11_Modbus_Address",
        "kyMOdE_OperatingMode",
        "kySEtC_SummerSetpoint",
        "kyPU01_Humidity_Setpoint",
        "kyOEC_Economy_OffsetCold",
        "kyF1_Monday_h1",
        "kyHoliday_Days",
        "kyPH01_Enable_OnOffByKey",
        "kyPH02_Enable_OnOffByBMS",
        "kyPH03_Enable_Scheduler",
        "kyPH27_Enable_IntegByBMS",
        "kyPH28_Enable_DehumByBMS",
        "kyPC05_ChangeMode_Type",
        "kyHB04",
        "kyHC04",
        "kyHD01",
        "kyPG01_MachineType",
        "kyPE28_Frequency_Level1",
        "kypE28_other_spelling",
        "kyPC12_EnableOnOff_ThermoDehDI",
        "kyPH17_CAN_1st_MyNode",
        "kyPH26_RefrigerationType",
    ],
)
def test_one_forbidden_entry_refuses_the_file(box, file, key):
    # The unit's own value, so that nothing but the key can be the reason.
    run = load(box, file({FAN: 10, key: box.raw(address(key))}), "--apply", "--yes")
    assert (run.code, box.log) == (1, [])
    assert f"{key} (register {address(key)}) may not be loaded" in run.err


@pytest.mark.parametrize(
    ("key", "raw"),
    [
        ("kyPE07_CmpMod_MaxPerc", 4500),
        ("kyPE22_MaxPerc_CmpIntegration", 7000),
        ("kyPU11_Evaporation_Setpoint", 130),
    ],
)
def test_value_outside_the_vendor_limits_is_refused(box, file, key, raw):
    run = load(box, file({FAN: 10, key: raw}), "--apply", "--yes")
    assert (run.code, box.log) == (1, []) and "vendor's limits" in run.err


def test_register_counted_from_1_is_refused(box, file):
    """As hej.luft's table has it: 1639 for PF01, our PF02."""
    path = file({}, parameters={FAN: {"register": 1639, "raw": 10}})
    run = load(box, path, "--apply", "--yes")
    assert (run.code, box.log) == (1, []) and "it is 1638" in run.err


def test_unknown_key_is_refused(box, file):
    path = file({}, parameters={"kyPF99_Nothing": {"register": 1638, "raw": 10}})
    run = load(box, path, "--apply", "--yes")
    assert (run.code, box.log) == (1, []) and "kyPF99_Nothing" in run.err


def test_map_file_is_refused(box):
    run = load(box, VENDOR["HRDS+30_noDisplay_FW9.2"], "--apply", "--yes")
    assert (run.code, box.log) == (1, []) and "hrds_parameters.py" in run.err


@pytest.mark.parametrize("firmware", ["9.3", None, ""])
def test_other_or_missing_firmware_is_refused(box, file, firmware):
    run = load(box, file({VALVE: 250}, firmware), "--apply", "--yes")
    assert (run.code, box.touched("write")) == (1, set())
    assert "firmware" in run.err


def test_unknown_unit_firmware_leaves_it_to_the_question(box, file, monkeypatch):
    box.sim.fc43 = False
    box.sim.apply_identity()
    monkeypatch.setattr(sys, "stdin", Terminal("n\n"))
    run = load(box, file({FAN: 10}), "--apply")
    assert (run.code, box.written) == (1, []) and "firmware is unknown" in run.out
    assert load(box, file({FAN: 10}), "--apply", "--yes").code == 0
    assert box.written == [(1638, 10)]


def test_wrong_device_is_refused(box, values):
    box.sim.identity_override = {0: "ACME", 1: "Heat pump", 2: "1"}
    box.sim.apply_identity()
    run = load(box, values, "--apply", "--yes")
    assert (run.code, box.touched("write")) == (1, set())
    assert "not an HRDS+" in run.err


def test_undo_file_is_saved_first_and_restores(box, tmp_path, values):
    seen = []
    box.on_write = lambda at: seen.append(len(undo_files(tmp_path)))
    run = load(box, values, "--apply", "--yes")
    assert run.code == 0 and seen and set(seen) == {1}
    (undo,) = undo_files(tmp_path)
    # The printed command is complete: it is a valid command line as it stands.
    hint = re.search(r"python3 scripts/hrds_parameters\.py (.*)", run.out)[1]
    args = restore_program.parse_args(hint.split())
    assert (args.port, args.file, args.apply) == (box.sim.port, undo.name, True)
    saved = json.loads(undo.read_text(encoding="utf-8"))["parameters"].values()
    assert {e["register"]: e["raw"] for e in saved} == SHIPPED
    # Both programs take it back. Renamed: two undo files of one second collide.
    undo = undo.rename(tmp_path / "old.json")
    assert load(box, undo, "--apply", "--yes").code == 0
    assert {at: box.raw(at) for at in SHIPPED} == SHIPPED
    assert load(box, values).out.count("13 of 14") == 1
    assert box.run("restore", undo).code == 0


def test_no_undo_file_no_write(box, monkeypatch, values):
    def full(*args):
        raise restore_program.Stop("Cannot write: disk full")

    monkeypatch.setattr(restore_program, "write_new", full)
    run = load(box, values, "--apply", "--yes")
    assert (run.code, box.touched("write")) == (1, set()) and "disk full" in run.err


def test_failed_write_exits_1_and_names_it(box, values):
    box.on_write = lambda at: box.device.set_holding(1638, 60) if at == 1638 else None
    run = load(box, values, "--apply", "--yes")
    assert run.code == 1 and re.search(r"Not taken over.*PF01", run.out, re.S)
    assert box.raw(1887) == 255


def test_comment_cannot_send_control_characters(box, file):
    run = load(box, file({FAN: 10}, comment="a\x1b[2Jb\nc"))
    assert "a[2Jb c" in run.out and "\x1b" not in run.out


def test_options_of_restore_do_not_exist(box, monkeypatch, values):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    for option in ("--include-passwords", "--include-serial"):
        with pytest.raises(SystemExit) as end:
            load(box, values, option)
        assert end.value.code == 1


def test_without_parameters_it_shows_help_with_examples(capsys, values):
    with pytest.raises(SystemExit) as end:
        program.main([])
    assert end.value.code == 1
    assert "values.json --apply" in capsys.readouterr().out
