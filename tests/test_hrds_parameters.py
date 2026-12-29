"""scripts/hrds_parameters.py: the real program and client against the simulator.

The program writes to a real unit, so the expectations come from ADR-0039 and
the vendor's files, not from the program.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass

import pytest

from tests import wiring_check
from tests.sim import HrdsDevice, HrdsSimServer

import hrds_parameters as program  # isort: skip  (wiring_check adds scripts/)

hr = wiring_check.hrds_registers
ROWS = hr.ROWS
VENDOR = {p.stem: p for p in sorted(hr.PARAMETER_FILES.rglob("*.map"))}
CNU2, HEADLESS = "HRDS+30_CNU2_FW9.3", "HRDS+50_noDisplay_FW9.2"

# Written out here: the program's own lists must not lose one unseen.
COMMANDS = {1107, 1787, 1790, *range(1897, 1906), 1912, 1913}
PASSWORDS = {1601: 8317, 1626: 8329, 1796: 8353, 1802: 8363, 1875: -837}
SERIAL = {1773: 7, 1774: 4, 1775: 1, 1776: 1}  # not the factory's values
SEASON = 1583

DAYS, HOURS = "kyHoliday_Days", "kyHoliday_Hours"  # 1497, 1498: plain settings
APPLY = ("--apply", "--yes")
EVERYTHING = (*APPLY, "--include-passwords", "--include-serial")
PASSWORD_TEXT = re.compile(
    "|".join(rf"(?<!pytest-)(?<!\d){abs(v)}(?!\d)" for v in PASSWORDS.values())
)


def raws(data: bytes) -> dict[str, int]:
    return {item.key: hr.item_raw(item) for item in hr.parse_map(data).items}


def address(key: str) -> int:
    return hr.resolve_key(key, ROWS).address


def by_address(values: dict[str, int]) -> dict[int, int]:
    return {address(key): raw for key, raw in values.items()}


@dataclass
class Run:
    code: int
    out: str
    err: str


class Unit:
    """A simulated unit on a server thread, and the program run against it."""

    def __init__(self, capsys, caplog) -> None:
        self.device, self.capsys, self.caplog = HrdsDevice(), capsys, caplog
        self.sim = HrdsSimServer(self.device)
        # Reads and writes in the order they arrived: (kind, address, count).
        self.log = self.sim.read_log
        self.on_write: Callable[[int], None] = lambda address: None
        store = self.device.write

        def write(address: int, value: int) -> int:
            self.log.append(("write", address, 1))
            stored = store(address, value)
            self.on_write(address)
            return stored

        self.device.write = write
        self.lost: asyncio.Task | None = None
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever)

    def __enter__(self) -> Unit:
        self.thread.start()
        asyncio.run_coroutine_threadsafe(self.sim.start(), self.loop).result(10)
        return self

    def stop(self) -> None:
        asyncio.run_coroutine_threadsafe(self.sim.stop(), self.loop).result(10)

    def lose_link(self, address: int) -> None:
        """For ``on_write``: close the connection instead of answering."""
        self.lost = self.loop.create_task(self.sim.stop())

    async def _finish(self) -> None:
        if self.lost:
            await self.lost
        await self.sim.stop()

    def __exit__(self, *exc) -> None:
        asyncio.run_coroutine_threadsafe(self._finish(), self.loop).result(10)
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(10)
        self.loop.close()

    def set(self, values: dict[int, int]) -> None:
        for at, raw in values.items():
            for n, word in enumerate(hr.to_words(ROWS[at], raw)):
                self.device.set_holding(at + n, word)

    def load(self, name: str) -> None:
        values = by_address(raws(VENDOR[name].read_bytes()))
        values.pop(SEASON)  # read-only: the model derives it from HB04
        self.set(values | dict.fromkeys(COMMANDS, 0))
        self.device.clear_write_log()

    def raw(self, at: int) -> int:
        row = ROWS[at]
        table = self.device.input if not row.writable else self.device.holding
        return hr.from_words(row, [table[at + n] for n in range(row.words)])

    @property
    def written(self) -> list[tuple[int, int]]:
        return [(w.address, w.value) for w in self.device.write_log]

    def touched(self, *kinds: str) -> set[int]:
        return {
            at + n
            for kind, at, count in self.log
            if kind in kinds
            for n in range(count)
        }

    def run(self, *argv: object) -> Run:
        """``main``; no output of any run may show a password."""
        self.log.clear()
        self.device.clear_write_log()
        common = ["127.0.0.1", "--port", str(self.sim.port)]
        code = program.main([*common, *map(str, argv)])
        out, err = self.capsys.readouterr()
        # Without a handler, Python prints warnings (pymodbus') to stderr.
        logged = [r.getMessage() for r in self.caplog.records if r.levelname != "DEBUG"]
        assert not PASSWORD_TEXT.search("\n".join([out, err, *logged]))
        return Run(code, out, err)

    def backup(self, path, *options: str) -> dict:
        assert self.run("backup", path, *options).code == 0
        return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def unit(socket_enabled, capsys, caplog, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("y\n"))  # no terminal
    with Unit(capsys, caplog) as unit:
        unit.load(CNU2)
        yield unit


@pytest.fixture
def backup_file(tmp_path):
    """Write a JSON backup with these raw values; ``more`` replaces its members."""

    def write(values: dict[str, int], **more: object):
        content = {
            "format": "hrds-parameters",
            "version": 1,
            "device": {"vendor": "EVCO", "product": "EPB9", "firmware": "9.1"},
            "parameters": {
                key: {"register": address(key), "raw": raw}
                for key, raw in values.items()
            },
        }
        path = tmp_path / "crafted.json"
        path.write_text(json.dumps(content | more), encoding="utf-8")
        return path

    return write


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


# --------------------------------------------------------------------------
# Backup
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", VENDOR)
def test_vendor_file_survives_a_round_trip(unit, tmp_path, name):
    unit.load(name)
    saved = unit.backup(tmp_path / "b.json", "--map", "--include-passwords")
    assert unit.written == []

    # The .map: byte for byte but for DATE and the commands.
    expected, commands = re.subn(
        rb'<ITEM key="ky(?:StartHoliday_custom|PH15_|PH18_|PT\d\d_).*?</ITEM>\r\n',
        b"",
        VENDOR[name].read_bytes(),
        flags=re.S,
    )
    assert commands == 14
    date = re.compile(rb"<DATE>[\d_]+</DATE>")
    data = (tmp_path / "b.map").read_bytes()
    assert date.sub(b"", data) == date.sub(b"", expected) != expected

    values = {key: entry["raw"] for key, entry in saved["parameters"].items()}
    assert values == raws(expected)
    assert list(values) == list(raws(expected))
    assert all(e["register"] == address(k) for k, e in saved["parameters"].items())
    assert (len(values), saved["passwords_included"]) == (358, True)


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such file modes")
def test_only_the_owner_can_read_a_backup_with_passwords(unit, tmp_path):
    umask = os.umask(0o022)
    try:
        unit.backup(tmp_path / "secret.json", "--map", "--include-passwords")
        unit.backup(tmp_path / "plain.json", "--map")
    finally:
        os.umask(umask)
    modes = {p.name: p.stat().st_mode & 0o777 for p in tmp_path.iterdir()}
    assert modes == {
        "secret.json": 0o600,
        "secret.map": 0o600,
        "plain.json": 0o644,
        "plain.map": 0o644,
    }


def test_without_parameters_it_shows_help_with_examples(capsys):
    with pytest.raises(SystemExit) as end:
        program.main([])
    assert end.value.code == 1
    out = capsys.readouterr().out
    assert "restore before_update.json --apply" in out


@pytest.mark.skipif(os.name == "nt", reason="Windows has no such file modes")
@pytest.mark.parametrize(
    "name", ["diagnose_hrds.py", "hrds_load.py", "hrds_parameters.py"]
)
def test_user_scripts_can_be_started_directly(name):
    path = hr.ROOT / "scripts" / name
    assert path.read_bytes().startswith(b"#!/usr/bin/env python3\n")
    assert os.access(path, os.X_OK)


def test_json_content(unit, tmp_path):
    saved = unit.backup(tmp_path / "b.json")
    parameters = saved["parameters"]
    assert (saved["format"], saved["version"]) == ("hrds-parameters", 1)
    assert saved["device"] == {
        "vendor": "EVCO",
        "product": "EPB9ORSINDEU",
        "firmware": "9.2",
    }
    assert (len(parameters), saved["passwords_included"]) == (353, False)
    assert parameters["kyPH04_HolidayType"] == {
        "register": 1780,
        "raw": 1,
        "value": "Unit ON",
    }
    assert parameters["kyPE15_SetpointDefrostCount"]["unit"] == "°C"
    assert SERIAL.keys() < {e["register"] for e in parameters.values()}
    assert "127.0.0.1" not in str(saved) and str(unit.sim.port) not in str(saved)


def test_map_is_written_only_with_map(unit, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    unit.backup(tmp_path / "plain.json")
    assert [p.name for p in tmp_path.iterdir()] == ["plain.json"]
    assert unit.run("backup", "--map").code == 0  # default name
    names = sorted(p.name for p in tmp_path.glob("HRDS*"))
    assert re.fullmatch(r"HRDS_fw9\.2_\d{4}-\d\d-\d\d\.json", names[0])
    assert names[1:] == [names[0].replace(".json", ".map")]


def test_hour_limits_use_both_words(unit, tmp_path):
    """PM00 and PM03 above 65535 h survive a backup and a restore."""
    unit.set({1602: 85536, 1608: 85537})
    assert (unit.device.holding[1603], unit.device.holding[1609]) == (1, 1)
    saved = unit.backup(tmp_path / "b.json")
    found = {e["register"]: e["raw"] for e in saved["parameters"].values()}
    assert (found[1602], found[1608]) == (85536, 85537)
    unit.set({1602: 20000, 1608: 20000})
    assert unit.run("restore", tmp_path / "b.json", *APPLY).code == 0
    assert (unit.raw(1602), unit.raw(1608)) == (85536, 85537)


@pytest.mark.parametrize("existing", ["b.json", "b.map"])
def test_existing_file_is_not_overwritten(unit, tmp_path, existing):
    (tmp_path / existing).write_text("mine")
    assert unit.run("backup", tmp_path / "b.json", "--map").code == 1
    assert [p.name for p in tmp_path.iterdir()] == [existing]
    assert (tmp_path / existing).read_text() == "mine"


def test_unreadable_register_saves_nothing(unit, tmp_path):
    unit.sim.illegal_addresses = {1498}
    run = unit.run("backup", tmp_path / "b.json", "--map")
    assert run.code == 1 and HOURS in run.err and DAYS not in run.err
    assert list(tmp_path.iterdir()) == []


def test_time_with_seconds_keeps_the_json_but_no_map(unit, tmp_path):
    unit.set({1500: 21601})
    run = unit.run("backup", tmp_path / "b.json", "--map")
    assert run.code == 1 and "kyF1_Monday_h1" in run.out + run.err
    assert [p.name for p in tmp_path.iterdir()] == ["b.json"]
    saved = json.loads((tmp_path / "b.json").read_text(encoding="utf-8"))
    assert saved["parameters"]["kyF1_Monday_h1"]["raw"] == 21601


def test_out_of_range_value_is_saved_with_a_warning_and_refused(unit, tmp_path):
    unit.set({1498: 9999})
    path = tmp_path / "b.json"
    run = unit.run("backup", path)
    assert run.code == 0
    assert re.search(r"Warning: .*Holiday_Hours.*9999", run.out + run.err)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["parameters"][HOURS]["raw"] == 9999
    unit.set({1497: 9})
    run = unit.run("restore", path, *APPLY)
    assert run.code == 1 and "Holiday_Hours" in run.err and unit.written == []


# --------------------------------------------------------------------------
# Restore: what stops it
# --------------------------------------------------------------------------
@pytest.mark.parametrize("options", [(), ("--yes",), EVERYTHING[1:]])
def test_restore_is_a_dry_run_by_default(unit, options):
    run = unit.run("restore", VENDOR[HEADLESS], *options)
    assert (run.code, unit.touched("write")) == (0, set())
    assert "kyHA00" in run.out and "kyPH01_Enable_OnOffByKey" in run.out


@pytest.mark.parametrize("answer", ["\n", "n\n", "yep\n", "0\n", "", None])
def test_no_yes_to_the_firmware_question_writes_nothing(
    unit, backup_file, monkeypatch, answer
):
    # None: a "y" that no terminal gave; "": end of input.
    if answer is not None:
        monkeypatch.setattr(sys, "stdin", Terminal(answer))
    run = unit.run("restore", backup_file({DAYS: 9}), "--apply")
    assert (run.code, unit.touched("write")) == (1, set())
    assert re.search(r"firmware 9\.2.*firmware 9\.1", run.out)  # unit, file
    assert unit.raw(1497) == 7


@pytest.mark.parametrize(("answer", "option"), [("", "--yes"), ("y\n", None)])
def test_yes_option_answers_the_firmware_question(
    unit, backup_file, monkeypatch, answer, option
):
    monkeypatch.setattr(sys, "stdin", Terminal(answer))
    options = [option] if option else []
    run = unit.run("restore", backup_file({DAYS: 9}), "--apply", *options)
    assert (run.code, unit.written) == (0, [(1497, 9)])
    assert "fit this firmware?" in run.out


@pytest.mark.parametrize("command", ["backup", "restore"])
@pytest.mark.parametrize("wrong", ["identity", "fingerprint"])
def test_wrong_device_stops_before_any_backup_or_write(unit, tmp_path, command, wrong):
    if wrong == "identity":
        unit.sim.identity_override = {0: "ACME", 1: "Heat pump", 2: "1"}
        unit.sim.apply_identity()
    else:
        unit.sim.fc43 = False
        unit.sim.apply_identity()
        unit.device.force_input(1104, 99)
    argv = {
        "backup": (tmp_path / "b.json", "--map"),
        "restore": (VENDOR[HEADLESS], *EVERYTHING),
    }[command]
    run = unit.run(command, *argv)
    assert run.code == 1 and "not an HRDS+" in run.err
    assert unit.touched("write", "holding") == set() and not list(tmp_path.iterdir())


@pytest.mark.parametrize("command", ["backup", "restore"])
def test_no_communication_exits_2(unit, tmp_path, command):
    unit.stop()
    path = VENDOR[CNU2] if command == "restore" else tmp_path / "b.json"
    assert unit.run(command, path).code == 2
    assert not list(tmp_path.iterdir())


OTHER = {"register": 1498, "raw": 6}


@pytest.mark.parametrize(
    ("more", "named"),
    [
        ({"format": "other"}, "format"),
        ({"version": 2}, "version 2"),
        ({"version": None}, "version"),
        ({"parameters": {}}, "parameters"),
        ({"parameters": [DAYS]}, "parameters"),
        ({"kyHoliday_Dayz": OTHER}, "kyHoliday_Dayz"),
        ({"kyStatus_OnOff_byBMS": {"register": 1105, "raw": 1}}, "byBMS"),  # no setting
        ({HOURS: {"register": 1499, "raw": 6}}, "1499"),
        ({HOURS: {"raw": 6}}, HOURS),
        ({HOURS: {"register": 1498, "value": 6}}, HOURS),
        ({HOURS: {"register": 1498, "raw": "6"}}, HOURS),
        ({HOURS: {"register": 1498, "raw": 6.5}}, HOURS),
        ({HOURS: {"register": 1498, "raw": True}}, HOURS),
        ({HOURS: {"register": 1498, "raw": -1}}, HOURS),
        ({HOURS: {"register": 1498, "raw": 1 << 40}}, HOURS),
        ({"kyPH13_Modbus_Parity": {"register": 1775, "raw": 3}}, "kyPH13"),
        (
            {
                "kyPH04_HolidayType": {"register": 1780, "raw": 0},
                "kyPH04_HolidayType_custom": {"register": 1780, "raw": 1},
            },
            "1780",
        ),
    ],
)
def test_bad_json_is_refused_before_any_write(unit, backup_file, more, named):
    path = backup_file({DAYS: 9})
    content = json.loads(path.read_text())
    if any(key.startswith("ky") for key in more):
        content["parameters"] |= more
    else:
        content |= more
    path.write_text(json.dumps(content))
    run = unit.run("restore", path, *EVERYTHING)
    assert (run.code, unit.touched("write")) == (1, set())
    assert named.removeprefix("ky") in run.err


def test_setting_with_two_keys_is_shown_once_by_its_plain_key(unit, backup_file):
    raw = 1 - unit.raw(1780)
    keys = ("kyPH04_HolidayType_custom", "kyPH04_HolidayType")
    run = unit.run("restore", backup_file(dict.fromkeys(keys, raw)))
    assert "1 of 1 writable registers differ" in run.out
    assert keys[1] in run.out
    assert keys[0] not in run.out


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"HELLO",
        b"{",
        b'{"format": "hrds-parameters", "version": 1, "parameters": {"kyHoliday_Days":',
        b"\xff\xfe{",
        b"<ITEMS></ITEMS>",
    ],
)
def test_broken_file_is_refused(unit, tmp_path, data):
    path = tmp_path / "broken"
    path.write_bytes(data)
    run = unit.run("restore", path, *APPLY)
    assert run.code == 1 and run.err and unit.touched("write") == set()


def test_key_twice_in_a_json_is_refused(unit, backup_file):
    path = backup_file({DAYS: 9, HOURS: 6})
    path.write_text(path.read_text().replace(HOURS, DAYS).replace("1498", "1497"))
    run = unit.run("restore", path, *APPLY)
    assert run.code == 1 and DAYS in run.err and unit.touched("write") == set()


@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        (b"drv970AA09", b"drv971AA01", "drv971AA01"),
        (b"kyHoliday_Hours", b"kyHoliday_Hourz", "kyHoliday_Hourz"),
        (b"<USR>7</USR>", b"<USR>256</USR>", "Holiday_Days"),
        (b"<USR>7</USR>", b"<USR>seven</USR>", DAYS),
        (b"kyHoliday_Hours", DAYS.encode(), DAYS),
        (b"</ITEMS>", b"", "ITEMS"),
    ],
)
def test_bad_map_is_refused_before_any_write(unit, tmp_path, old, new, named):
    data = VENDOR[HEADLESS].read_bytes()
    path = tmp_path / "bad.map"
    path.write_bytes(data.replace(old, new, 1))
    assert path.read_bytes() != data
    run = unit.run("restore", path, *APPLY)
    assert (run.code, unit.touched("write")) == (1, set())
    assert named in run.err


# --------------------------------------------------------------------------
# Restore: what it writes
# --------------------------------------------------------------------------
def test_apply_writes_only_differing_registers_and_reads_them_back(unit, tmp_path):
    path = tmp_path / "b.json"
    unit.backup(path)
    # Two plain settings, a negative one and one enum
    want = {at: unit.raw(at) for at in (1497, 1584, 1590, 1806)}
    unit.set({1497: 1, 1584: 200, 1590: -10 if want[1590] != -10 else -20, 1806: 1})
    run = unit.run("restore", path, *APPLY)
    assert run.code == 0 and DAYS in run.out and HOURS not in run.out  # the table
    assert dict(unit.written) == {at: raw & 0xFFFF for at, raw in want.items()}
    assert len(unit.written) == 4
    for at in want:
        after = unit.log[unit.log.index(("write", at, 1)) :]
        assert any(k == "holding" and a <= at < a + n for k, a, n in after)

    run = unit.run("restore", path, *APPLY)
    assert (run.code, unit.written) == (0, [])


def test_json_and_map_of_one_backup_restore_the_same(unit, tmp_path):
    """The .map lacks the commands (and here the passwords), and is accepted."""
    unit.backup(tmp_path / "b.json", "--map")
    want = by_address(raws((tmp_path / "b.map").read_bytes()))
    logs = []
    for name in ("b.json", "b.map"):
        unit.load(HEADLESS)
        assert unit.run("restore", tmp_path / name, *APPLY).code == 0
        assert {at: unit.raw(at) for at in want} == want
        logs.append(unit.written)
    assert logs[0] == logs[1] != []


def test_probe_source_display_and_enables_are_written(unit, backup_file):
    values = {
        "kyHA00": 0,
        "kyPH01_Enable_OnOffByKey": 0,
        "kyPH02_Enable_OnOffByBMS": 1,
        "kyPH27_Enable_IntegByBMS": 0,
        "kyPH28_Enable_DehumByBMS": 0,
    }
    assert unit.run("restore", backup_file(values), *APPLY).code == 0
    assert sorted(unit.written) == [
        (1777, 0),
        (1778, 1),
        (1803, 0),
        (1869, 0),
        (1870, 0),
    ]


def test_season_is_saved_and_reported_but_never_written(unit, tmp_path):
    unit.set({1825: 3})  # winter
    saved = unit.backup(tmp_path / "b.json")
    assert saved["parameters"]["kyMOdE_OperatingMode"]["raw"] == 1
    assert ("input", SEASON, 1) in unit.log
    # Without HB04 the season cannot follow the file.
    del saved["parameters"]["kyHB04"]
    (tmp_path / "b.json").write_text(json.dumps(saved))
    unit.set({1825: 4, 1497: 9})
    run = unit.run("restore", tmp_path / "b.json", *EVERYTHING)
    assert (run.code, unit.written) == (0, [(1497, 7)])
    assert "kyMOdE_OperatingMode" in run.out


@pytest.mark.parametrize("suffix", ["json", "map"])
def test_command_registers_are_never_read_or_written(unit, tmp_path, suffix):
    saved = unit.backup(tmp_path / "b.json", "--map", "--include-passwords")
    assert not COMMANDS & unit.touched("holding", "input", "write")
    assert not COMMANDS & {e["register"] for e in saved["parameters"].values()}

    file = hr.parse_map(VENDOR[HEADLESS].read_bytes())
    commands = {i.key for i in file.items if address(i.key) in COMMANDS}
    assert len(commands) == 14
    path = tmp_path / f"crafted.{suffix}"
    if suffix == "map":
        data = VENDOR[HEADLESS].read_bytes()
        for key in commands:  # its USR, INTERNAL and VALBLOB
            start = data.index(key.encode())
            end = data.index(b"</ITEM>", start)
            item = re.sub(
                rb"<(USR|INTERNAL|VALBLOB)>[^<]*<", rb"<\1>1<", data[start:end]
            )
            data = data[:start] + item + data[end:]
        path.write_bytes(data)
        assert all(raws(data)[key] == 1 for key in commands)
    else:
        for key in (*commands, "kyPH15_OtherSpelling", "kyStartHoliday_BMS"):
            saved["parameters"][key] = {"register": address(key), "raw": 1}
        path.write_text(json.dumps(saved))
        unit.load(HEADLESS)
    run = unit.run("restore", path, *EVERYTHING)
    assert run.code == 0 and unit.written
    assert not COMMANDS & unit.touched("holding", "input", "write")
    assert all(unit.raw(at) == 0 for at in COMMANDS)
    assert "PH15" in run.out and "PT11" in run.out  # listed as skipped


def test_passwords_only_with_include_passwords_and_never_printed(
    unit, tmp_path, backup_file
):
    unit.set(PASSWORDS)
    without, path = tmp_path / "without.json", tmp_path / "with.json"
    saved = unit.backup(without, "--map")
    assert not PASSWORDS.keys() & {e["register"] for e in saved["parameters"].values()}
    assert saved["passwords_included"] is False
    assert b"PSd" not in without.read_bytes() + (tmp_path / "without.map").read_bytes()

    saved = unit.backup(path, "--map", "--include-passwords")
    kept = {e["register"]: e["raw"] for e in saved["parameters"].values()}
    assert {at: kept[at] for at in PASSWORDS} == PASSWORDS

    factory = {1601: 0, 1626: 1, 1796: 2, 1802: 10, 1875: -10}
    for file in (path, path.with_suffix(".map")):
        unit.set(factory)
        run = unit.run("restore", file, *APPLY)
        assert (run.code, unit.written) == (0, []) and "PSdM" in run.out
        run = unit.run("restore", file, *APPLY, "--include-passwords")
        assert run.code == 0 and "PSd1" in run.out
        assert {at: unit.raw(at) for at in PASSWORDS} == PASSWORDS
        assert len(unit.written) == 5
    # The unit's own passwords are not shown either.
    crafted = backup_file({key: 1 for key in saved["parameters"] if "PSd" in key})
    assert unit.run("restore", crafted, "--include-passwords").code == 0


PSD1 = "kyPSd1_UserPassword"


@pytest.mark.parametrize(
    "problem", ["refused", "ignored", "lost", "two", "word", "text"]
)
def test_failing_password_is_not_printed(unit, backup_file, problem):
    """``Unit.run`` looks for the values in everything printed."""
    code, values = 1, {PSD1: 8317}
    if problem == "refused":
        unit.sim.reject_writes = {1601}
    elif problem == "ignored":
        unit.set({1601: 8329})
        unit.device.ignore_writes = {1601}
    elif problem == "lost":
        code = 2
        unit.on_write = unit.lose_link
    elif problem == "two":
        values["kyPSd1_OtherSpelling"] = 8329
    path = backup_file(values)
    if problem == "word":
        path.write_text(path.read_text().replace("8317", '"8317"'))
    elif problem == "text":
        path.write_text(path.read_text().replace("8317", "8317 8329"))
    run = unit.run("restore", path, *APPLY, "--include-passwords")
    assert run.code == code and ("PSd1" in run.out + run.err or problem == "text")


def test_out_of_range_password_is_not_printed(unit, tmp_path):
    path = tmp_path / "b.json"
    unit.set({1601: 18317})
    run = unit.run("backup", path, "--include-passwords")
    assert run.code == 0 and "PSd1" in run.out and "18317" not in run.out + run.err
    run = unit.run("restore", path, "--include-passwords")
    assert run.code == 1 and "PSd1" in run.err and "18317" not in run.out + run.err


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("<USR>0</USR>", "<USR>8317x</USR>"),
        ("<USR>0</USR>", "<USER>8317</USER>"),
        ("<USR>0</USR>", "<USR>8317"),
        ("<USR>0</USR>", "<USR>0</USR></VALUE></ITEM> 8317 "),
        ('R_map="RW"', 'P="8317"'),
    ],
)
def test_password_of_a_damaged_map_is_not_printed(unit, tmp_path, old, new):
    head, key, rest = VENDOR[CNU2].read_bytes().decode("latin-1").partition(PSD1)
    assert old in rest.partition("</ITEM>")[0]
    path = tmp_path / "damaged.map"
    path.write_bytes((head + key + rest.replace(old, new, 1)).encode("latin-1"))
    run = unit.run("restore", path, *APPLY, "--include-passwords")
    assert (run.code, unit.touched("write")) == (1, set())


def test_serial_settings_only_with_include_serial_and_last(unit, tmp_path):
    unit.set(SERIAL)
    unit.backup(tmp_path / "b.json", "--map")
    for name in ("b.json", "b.map"):
        unit.load(HEADLESS)
        run = unit.run("restore", tmp_path / name, *APPLY)
        assert run.code == 0 and unit.written and "PH11" in run.out
        assert not SERIAL.keys() & unit.touched("write")

        unit.set({1497: 1, 1910: 0, 1893: 90})  # around the serial registers
        run = unit.run("restore", tmp_path / name, *APPLY, "--include-serial")
        assert run.code == 0
        assert dict(unit.written[-4:]) == SERIAL
        assert 1497 in dict(unit.written[:-4])
        assert not SERIAL.keys() & dict(unit.written[:-4]).keys()


@pytest.mark.parametrize(
    ("before", "after"),
    [(61200, 75600), (75600, 61200), (65536, 65535), (72000, 86399), (61200, 0)],
)
def test_time_over_the_word_boundary(unit, tmp_path, before, after):
    """17h is $EF10 (no sign), 21h needs both words."""
    unit.set({1500: after})
    unit.backup(tmp_path / "b.json")
    unit.set({1500: before})
    mixes = []
    unit.on_write = lambda at: mixes.append(unit.raw(1500))
    assert unit.run("restore", tmp_path / "b.json", *APPLY).code == 0
    assert unit.raw(1500) == mixes[-1] == after
    assert max(mixes) < 24 * 3600  # never a time the unit could refuse
    old, new = (hr.to_words(ROWS[1500], raw) for raw in (before, after))
    differ = {1500 + n for n in range(2) if old[n] != new[n]}
    assert unit.touched("write") == differ


def test_value_written_before_its_new_limit(unit, backup_file):
    """The unit clamps PU01 to PH29…PH30, and PU01 comes first."""
    unit.set({1893: 60, 1586: 55})
    values = {"kyPU01_Humidity_Setpoint": 80, "kyPH30_Max_HumiditySetpoint": 90}
    assert unit.run("restore", backup_file(values), *APPLY).code == 0
    assert (unit.raw(1586), unit.raw(1893)) == (80, 90)


@pytest.mark.parametrize("how", ["reject_writes", "ignore_writes"])
def test_failed_write_continues_and_exits_1(unit, backup_file, how):
    setattr(unit.sim if how == "reject_writes" else unit.device, how, {1497})
    run = unit.run("restore", backup_file({DAYS: 9, HOURS: 6}), *APPLY)
    assert (run.code, unit.raw(1497), unit.raw(1498)) == (1, 7, 6)
    report = run.out.partition("yes (--yes)")[2]
    assert DAYS in report and HOURS not in report


def test_lost_connection_names_what_was_written(unit, backup_file):
    """HA00 is written and read back; the link goes with the second write."""

    def lose(at: int) -> None:
        if at == 1498:
            unit.lose_link(at)

    unit.on_write = lose
    values = {DAYS: 9, HOURS: 6, "kyHA00": 0}
    run = unit.run("restore", backup_file(values), *APPLY)
    assert run.code == 2 and unit.touched("write") == {1497, 1498}
    report = run.out.partition("yes (--yes)")[2].splitlines()
    assert [line for line in report if DAYS in line] == [f"Written: {DAYS}"]
    assert any("not written" in line.lower() and "kyHA00" in line for line in report)
    assert HOURS in "".join(report)
