"""scripts/hrds_registers.py: register rows, key mapping and ``.map`` files.

Pure Python on the repository's reference page and parameter files; no Home
Assistant. The check of every stored file is in ``wiring_check.py``.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from tests import wiring_check

hr = wiring_check.hrds_registers
ROWS = hr.read_registers()
DOC = hr.REGISTER_DOC.read_text(encoding="utf-8")
DATA = {p.name: p.read_bytes() for p in hr.PARAMETER_FILES.rglob("*.map")}
FILES = {name: hr.parse_map(data) for name, data in DATA.items()}
SEEN = hr.enum_texts(FILES.values())
VENDOR = "HRDS+30_CNU2_FW9.3.map"
ITEMS = {item.key: item for item in FILES[VENDOR].items}


def with_raw(key: str, raw: int) -> hr.Item:
    return hr.set_raw(ITEMS[key], hr.resolve_key(key, ROWS), raw, SEEN)


@pytest.mark.parametrize(
    ("key", "address"),
    [
        ("kyHoliday_Days", 1497),  # the row's name
        ("kyMOdE_OperatingMode", 1583),  # other letter case
        ("kyPU13_DisableDehum_MinTempSetpoint", 1889),  # parameter code
        ("kyHCF1", 1835),
        ("kyPH04_HolidayType_custom", 1780),  # alias
        ("kyStartHoliday_custom", 1107),
        ("kyF1_Monday_h1", 1500),  # the low word, not the high one
    ],
)
def test_key_resolves(key, address):
    assert hr.resolve_key(key, ROWS).address == address


@pytest.mark.parametrize(
    "key", ["kyHoliday_Dayz", "kyPX99_Nothing", "Holiday_Days", "ky", "kyNo_custom"]
)
def test_unknown_key_is_refused(key):
    with pytest.raises(hr.ParameterError, match="names no register"):
        hr.resolve_key(key, ROWS)


def test_ambiguous_key_is_refused():
    rows = ROWS | {1498: replace(ROWS[1498], names=("Holiday_Days",))}
    with pytest.raises(hr.ParameterError, match="several registers: 1497, 1498"):
        hr.resolve_key("kyHoliday_Days", rows)


def test_groups_follow_the_register_not_the_spelling():
    groups = hr.key_groups(ROWS)
    assert list(groups.values()).count("command") == 14
    assert list(groups.values()).count("password") == 5
    assert list(groups.values()).count("serial") == 4
    assert groups[hr.resolve_key("kyPH15_OtherName", ROWS).address] == "command"


def test_rows():
    evaporator = ROWS[1873]
    assert (evaporator.scale, evaporator.low, evaporator.high) == (0.1, 0, 680)
    assert (evaporator.unit, evaporator.access, evaporator.words) == ("°C", "R/W", 1)
    assert ROWS[1590].signed and ROWS[499].signed and not ROWS[1497].signed
    # Limits that are other settings (PH09…PH10), a scale in the range cell
    assert (ROWS[1585].low, ROWS[1585].high) == (-150, 700)
    assert (ROWS[1595].scale, ROWS[1595].high) == (0.01, 10000)
    # Enum values in the row, in §1, in the §8.2 table and in the §5.7 text
    assert ROWS[1689].values == {0: "No", 1: "With water", 2: "Without water"}
    assert ROWS[1774].values[3] == "9600"
    assert set(ROWS[1803].values) == set(range(7))
    assert ROWS[1499].values[4] == "Night"


def test_broken_page_is_refused():
    with pytest.raises(hr.ParameterError, match="not the same address"):
        hr.read_registers(DOC.replace("`0x05D9` | 1497", "`0x05D9` | 1496"))
    with pytest.raises(hr.ParameterError, match="no anchor"):
        hr.read_registers(DOC.replace('id="reg-1497"', 'id="reg-1496"'))


@pytest.mark.parametrize(
    ("address", "raw", "ok"),
    [
        (1873, 680, True),
        (1873, 681, False),
        (1590, -360, True),
        (1590, -361, False),
        (1500, 86399, True),
        (1500, 86400, False),
        (1825, 4, True),  # "Only 3 or 4 are valid"
        (1825, 0, False),
        (1805, 46, True),  # the row names only some allocations
        (1777, 65536, False),  # no range on the page: the register's width
    ],
)
def test_check_raw(address, raw, ok):
    if ok:
        hr.check_raw(ROWS[address], raw)
    else:
        with pytest.raises(hr.ParameterError):
            hr.check_raw(ROWS[address], raw)


def test_a_refused_password_is_not_printed():
    with pytest.raises(hr.ParameterError) as err:
        hr.check_raw(ROWS[1601], 12345)
    assert "12345" not in str(err.value)
    item = replace(ITEMS["kyPSd1_UserPassword"], usr="s3cret")
    with pytest.raises(hr.ParameterError) as err:
        hr.item_raw(item)
    assert "s3cret" not in str(err.value)


@pytest.mark.parametrize(
    ("address", "raw", "words"),
    [(1509, 75600, [0x2750, 1]), (1590, -10, [0xFFF6]), (1497, 7, [7])],
)
def test_words(address, raw, words):
    assert hr.to_words(ROWS[address], raw) == words
    assert hr.from_words(ROWS[address], words) == raw


@pytest.mark.parametrize("template", FILES)
@pytest.mark.parametrize("source", FILES)
def test_values_of_one_file_on_another_give_the_same_bytes(source, template):
    """Every USR text, number format and line break comes out as the vendor's."""
    items = tuple(
        hr.set_raw(old, hr.resolve_key(new.key, ROWS), hr.item_raw(new), SEEN)
        for old, new in zip(FILES[template].items, FILES[source].items, strict=True)
    )
    assert hr.render_map(replace(FILES[source], items=items)) == DATA[source]


@pytest.mark.parametrize(
    ("key", "raw", "usr", "valblob"),
    [
        ("kyF2_Monday_h2", 27000, "7h30'", "27000"),
        ("kyF3_Monday_h3", 61200, "17h", "$EF10"),
        ("kySEtC_SummerSetpoint", 245, "24.5", "245"),
        ("kyOEH_Economy_OffsetHot", -5, "-0.5", "$FFFFFFFB"),
        ("kyPM86_Calibration_HreturnRoomProbe", -3, "-3", "$FFFFFFFD"),
        ("kyPSdM_ImportExportPassword", 12, "12", None),
        ("kyPE24_RampSpeed_RPS", 3, "3", None),  # USR is the raw value: 0.3 rps
    ],
)
def test_number_and_time_texts(key, raw, usr, valblob):
    item = with_raw(key, raw)
    assert (item.usr, item.valblob, item.internal) == (usr, valblob, None)
    assert hr.item_raw(item) == raw


@pytest.mark.parametrize(
    ("key", "raw", "usr", "untranslated"),
    [
        ("kyPH01_Enable_OnOffByKey", 0, "Disabled", "LIDDisabled"),
        ("kyHA00", 0, "None", "LIDNone"),  # as in the files without a display
        ("kyPC01_Enable_SniffingMode", 1, "Enabled", "LIDEnabled"),  # the pair
        ("kyPU02_EnableWinterDehum", 1, "With water", None),  # the page
        ("kyPH26_RefrigerationType", 3, "3", None),  # known nowhere
    ],
)
def test_enum_texts(key, raw, usr, untranslated):
    item = with_raw(key, raw)
    assert (item.usr, item.untranslated, item.internal) == (usr, untranslated, str(raw))


def test_time_with_seconds_has_no_known_text():
    with pytest.raises(hr.ParameterError, match="seconds"):
        with_raw("kyF1_Monday_h1", 21601)


def test_bare_less_than_is_kept():
    item = ITEMS["kyPE14_DefrostCountingType"]
    assert (item.usr, item.internal) == ("T.defrost < set", "2")
    assert b"<USR>T.defrost < set</USR>" in hr.render_map(FILES[VENDOR])


def test_unreadable_files_are_refused():
    data = DATA[VENDOR]
    for old, new, message in (
        (b"<ITEMS>", b"<THINGS>", "no <ITEMS>"),
        (b"</VALUE> </ITEM>", b"</VALUE>", "unexpected item content"),
        (b"<USR>7</USR>", b"<USER>7</USER>", "unexpected item content"),
        (b"kyHoliday_Hours", b"kyHoliday_Days", "listed twice"),
    ):
        with pytest.raises(hr.ParameterError, match=message):
            hr.parse_map(data.replace(old, new, 1))
    for blob in ("$XYZ", "$1FFFFFFFF", "24.0"):
        with pytest.raises(hr.ParameterError):
            hr.item_raw(replace(ITEMS["kySEtC_SummerSetpoint"], valblob=blob))


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        (b"kyHoliday_Days", b"kyHoliday_Dayz", "names no register"),
        (b"<USR>7</USR>", b"<USR>256</USR>", "outside 0 to 255"),
        (b"kyPT01_Enable_TestMode", b"kyPT01_Renamed", "differ from COMMAND_KEYS"),
        (b"kyPSd1_UserPassword", b"kyPSd1_Renamed", "not in PASSWORD_KEYS"),
        (b"kyPF01_MinTimeOnFan", b"kyPF02_Other", "name register 1639"),
        (b"\r\n<VALUE>", b" <VALUE>", "same bytes"),
    ],
)
def test_wiring_check_reports_a_bad_file(old, new, problem):
    data = DATA[VENDOR].replace(old, new, 1)
    assert data != DATA[VENDOR]
    assert problem in str(wiring_check.parameter_file_problems(data, ROWS))


def test_wiring_check_reports_a_renamed_row():
    rows = hr.read_registers(DOC.replace("`Holiday_Days`", "`Holiday_Length`"))
    problems = wiring_check.parameter_file_problems(DATA[VENDOR], rows)
    assert problems == [
        "kyHoliday_Days names no register of MODBUS_REGISTERS.md",
    ]


def test_wiring_check_reports_a_set_command():
    items = tuple(
        replace(item, internal="1") if item.key == "kyPH15_RestoreDefault" else item
        for item in FILES[VENDOR].items
    )
    data = hr.render_map(replace(FILES[VENDOR], items=items))
    problems = wiring_check.parameter_file_problems(data, ROWS)
    assert problems == ["command kyPH15_RestoreDefault is 1, not 0"]
