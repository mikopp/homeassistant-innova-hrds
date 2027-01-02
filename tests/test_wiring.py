"""Run tests/wiring_check.py as part of the pytest suite.

It runs in a subprocess: the script replaces ``homeassistant`` in
``sys.modules`` with stubs, which would break the real-HA tests in this process.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

from tests import register_doc, wiring_check


def test_wiring_check():
    script = Path(__file__).with_name("wiring_check.py")
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stdout + result.stderr


REGISTERS_PY = wiring_check.COMP / "registers.py"
PAGE = register_doc.REGISTER_DOC.read_text(encoding="utf-8")
UNUSED = register_doc.UNUSED_DOC.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("| 1853 |", "| 1854 |", "0x073D is 1853"),
        ('<a id="pf28">', '<a id="pf38">', "code anchor is pf38"),
        ("PM00_Limit_FansHours (Low)", "PM00_Limit_FansHours", "1602 is not PM00"),
        ("### 7.2 Fans (PF)", "### 7.2 Fans (PE)", "does not belong in §7.2"),
        ("| 1637–1660 |", "| 1637–1661 |", "§9 lists ('1637–1661'"),
        ("PE24](#pe24)", "PE24](#pe26)", "[PE24] links to #pe26"),
        ("PH02_Enable_OnOffByBMS](#ph02)", "Pr01](#pr01)", "is on MODBUS_REGISTERS_U"),
        ("`HA01_AI1_Allocation`", "HA01", "HA01 is no full name"),
        ("`HA01_AI1_Allocation`", "`HA04_AI4_Allocation`", "is no full name"),
        ("0…999 s [²](#range-controller)", "0…999 s", "range footnote is None"),
        ("[¹](#range-hrds)", "[²](#range-controller)", "range footnote is ²"),
        ("(1852/1853)", f"(1852/1853), PH02 ({1779})", "PH02 is 1778, not 1779"),
    ],
)
def test_register_page_problems_are_found(old, new, problem):
    assert old in PAGE
    text = PAGE.replace(old, new, 1)
    rows = register_doc.parse_registers(text, UNUSED)
    problems = [
        *register_doc.table_problems(rows),
        *register_doc.address_map_problems(text, rows),
        *register_doc.citation_problems(text, rows, register_doc.REGISTER_DOC.name),
    ]
    assert any(problem in found for found in problems), problems


def test_register_ranges_are_not_read_as_pairs():
    rows = register_doc.parse_registers(PAGE, UNUSED)
    text = "PF27/PF28 (1852/1853), PF09 to PF10, `PH02` (1778), HA00 (reg 1803)"
    assert register_doc.citation_problems(text, rows) == []


def shared_registers():
    spec = importlib.util.spec_from_file_location("shared", REGISTERS_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("name", "change", "problem"),
    [
        ("PH02_Enable_OnOffByBMS", {"address": 1779}, "address is 1779"),
        ("SEtC_SummerSetpoint", {"factor": 0.01}, "factor is 0.01"),
        ("AI_Twater", {"access": "rw"}, "access is rw"),
        ("AI_Twater", {"signed": False}, "signed is False"),
        ("PU11_Evaporation_Setpoint", {"high": 12}, "high is 12"),
        ("PU02_EnableWinterDehum", {"name": "PU03_Other"}, "name is PU03_Other"),
    ],
)
def test_a_register_that_differs_from_the_page_is_found(name, change, problem):
    rows = register_doc.parse_registers(PAGE, UNUSED)
    source = REGISTERS_PY.read_text(encoding="utf-8")
    module = shared_registers()
    assert wiring_check.register_table_problems(source, module, rows) == []
    module.REGISTERS = tuple(
        row._replace(**change) if row.name == name else row for row in module.REGISTERS
    )
    problems = wiring_check.register_table_problems(source, module, rows)
    assert any(problem in found for found in problems), problems


def test_every_declared_platform_is_found():
    source = (
        "FIRST_PLATFORMS = [Platform.NUMBER]\n"
        "PLATFORMS = [\n    *FIRST_PLATFORMS,\n    Platform.SENSOR,\n"
        "    Platform.SWITCH,\n]\n"
    )
    assert wiring_check.declared_platforms(source) == ["NUMBER", "SENSOR", "SWITCH"]


CODE_MAP = """
## Code map

| File | Role |
|---|---|
| `hub.py` | `Hub`, `LIMIT`; see `hub_*.py` and `read()` |
| `switch.py`, `select.py` | Platforms |

## Next
| `gone.py` | not in the map |
"""
MODULES = {
    "hub.py": "LIMIT: int = 1\nclass Hub:\n    def read(self): ...\n",
    "switch.py": "",
    "select.py": "",
}


def test_code_map_that_matches_has_no_problem():
    assert wiring_check.code_map_problems(CODE_MAP, MODULES) == []


@pytest.mark.parametrize(
    ("modules", "problem"),
    [
        ({"hub_new.py": ""}, "hub_new.py is not listed"),
        # Still called there, but moved to another module.
        (
            {"hub.py": "LIMIT = 1\nclass Hub:\n    x = read()\n"},
            "read is not defined in hub.py",
        ),
        ({"select.py": None}, "select.py does not exist"),
    ],
)
def test_code_map_problems_are_found(modules, problem):
    changed = {k: v for k, v in (MODULES | modules).items() if v is not None}
    assert wiring_check.code_map_problems(CODE_MAP, changed) == [problem]


def test_unit_page_problems_are_found():
    """A cited test needs a row, and a row names a tested unit (ADR-0043)."""
    evidence = (
        "| **U1** | HRDS+ 30 |\n"
        '| <a id="t1"></a>T1 | 2026-10 | U1 | seen | dump |\n'
        '| <a id="t2"></a>T2 | 2026-10 | U9 | seen | dump |\n'
    )
    assert wiring_check.unit_page_problems("runs [T1]", evidence) == [
        "T2 names no tested unit"
    ]
    assert "T3 has no row in UNIT_EVIDENCE.md §2" in wiring_check.unit_page_problems(
        "stops [T3]", evidence
    )


ENTITIES = ["Enable on/off via Modbus (PH02)", "Setup check"]
LINK = "](MODBUS_REGISTERS.md#"


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (f"set [PH02{LINK}ph02) to 1", "[PH02] is not [PH02_Enable_OnOffByBMS]"),
        (f"the request [1105{LINK}reg-1105)", "[1105] is not [Status_OnOff_byBMS]"),
        (f"[HA01{LINK}ha01)", "[HA01] is not [HA01_AI1_Allocation]"),
        (f"[PH02_Enable_OnOff{LINK}ph02)", "is not [PH02_Enable_OnOffByBMS]"),
        (f"[PH02_Enable_OnOffByBMS{LINK}reg-1778)", "not #ph02"),
        ("switch `Status_OnOff_byBMS` on", "Status_OnOff_byBMS is not a link"),
        ("with PH02 on", "PH02 is not a link"),
        # The code alone only after the full name, and not in the next paragraph.
        (
            f"[PH02_Enable_OnOffByBMS{LINK}ph02)\n\n[PH02{LINK}ph02)",
            "[PH02] is not [PH02_Enable_OnOffByBMS]",
        ),
        (
            f"* [PH02_Enable_OnOffByBMS{LINK}ph02)\n* [PH02{LINK}ph02)",
            "[PH02] is not [PH02_Enable_OnOffByBMS]",
        ),
        (
            f"[Status_OnOff_byBMS{LINK}reg-1105) was 1, then 1105 = 0",
            "1105 is the address of a register named here",
        ),
        (
            f"| Name | Parameter |\n|---|---|\n| [1778{LINK}reg-1778) | Enable |",
            "[1778] is not [PH02_Enable_OnOffByBMS]",
        ),
        (
            "| Address | Parameter |\n|---|---|\n"
            f"| [1778{LINK}reg-1778) | Enable, see PH27 |",
            "PH27 is not a link",
        ),
        (f"[PH27_Enable_IntegByBMS{LINK}ph27)/PH28", "PH28 is not a link"),
        ("the clock (register 1101)", "1101 names a register by its address"),
        (
            f"[PF28_MinSpeedFan_Dehum{LINK}pf28)..[PF10_MaxSpeedFan_Dehum{LINK}pf10)",
            "the range has [PF28_MinSpeedFan_Dehum], not the code",
        ),
        (
            f"[PF28{LINK}pf28) – [PF10{LINK}pf10), and [PF28{LINK}pf28) is 50 %",
            "[PF28] is not [PF28_MinSpeedFan_Dehum]",
        ),
        ("write 0 to `0x0644`", "0x0644 names a register by its address"),
        ("![limits PU08 and PC07](a.svg)", "PU08 is in the text of a link"),
        (
            f"[PH02_Enable_OnOffByBMS{LINK}ph02) ([PH02{LINK}ph02))",
            "PH02_Enable_OnOffByBMS is named twice in a row",
        ),
    ],
)
def test_naming_problems_are_found(text, problem):
    rows = register_doc.parse_registers(PAGE, UNUSED)
    problems = register_doc.naming_problems(text, rows, ENTITIES)
    assert any(problem in found for found in problems), problems


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("[sm_UnitStatus](#reg-1104) = `0`", "sm_UnitStatus = `0`", "is not a link"),
        ("| Set `0` if no wired", "| **PH01** — set `0` if no wired", "its own name"),
        ("| Set `0` if no wired", "| [PH01](#ph01): `0` if no wired", "its own row"),
        ("| Set `0` if no wired", "| [HA00](#ha00), `0` if no wired", "[HA00] is not"),
        (
            "| Set `0` if no wired",
            "| (1104) Set `0` if no wired",
            "1104 is the address",
        ),
        # the range cell, and the address map of §9
        ("| — | Set `0` if no wired", "| up to PF10 | Set `0`", "PF10 is not a link"),
        ("[PH07](#ph07) – ", "[PH07_MinValue_SetpointCold](#ph07) – ", "not the code"),
        ("[Packed_DI](#reg-256) …", "`Packed_DI` …", "Packed_DI is not a link"),
    ],
)
def test_naming_problems_in_a_register_row_are_found(old, new, problem):
    assert old in PAGE
    rows = register_doc.parse_registers(PAGE, UNUSED)
    name = register_doc.REGISTER_DOC.name
    assert register_doc.naming_problems(PAGE, rows, ENTITIES, name) == []
    text = PAGE.replace(old, new, 1)
    problems = register_doc.naming_problems(text, rows, ENTITIES, name)
    assert any(problem in found for found in problems), problems


def test_naming_that_follows_the_rule_has_no_problem():
    rows = register_doc.parse_registers(PAGE, UNUSED)
    text = (
        f"[PH02_Enable_OnOffByBMS{LINK}ph02) = 1, and [PH02{LINK}ph02) stays;\n"
        f"the request is [Status_OnOff_byBMS{LINK}reg-1105), not\n"
        f"[PF28{LINK}pf28) – [PF10{LINK}pf10) or [PE01{LINK}pe01) to [PE04{LINK}pe04).\n"
        "*Enable on/off via Modbus (PH02)*. Preheating up to 500 m³/h.\n\n"
        "```\nread PH02\n```\n\n"
        "| Address | Parameter |\n|---|---|\n"
        f"| [1778{LINK}reg-1778) | [PH02{LINK}ph02) Enable |\n"
        f"| [1584{LINK}reg-1584) | `SEtC` Summer setpoint |\n"
        f"| [1497{LINK}reg-1497) | Holiday period days |\n"
    )
    assert register_doc.naming_problems(text, rows, ENTITIES) == []


def test_a_shortened_entity_name_is_found():
    names = ["Fan min speed (dehumidify)", "Fan min speed (cooling)", "Season"]
    text = (
        "*Fan min speed*, [*Fan min speed (cooling)*](r.md#fan-min-speed-cooling), "
        "[*speed*](r.md#fan-min-speed-dehumidify), [the fan](r.md#season), *Brine*"
    )
    found = wiring_check.shortened_entities(text, names)
    assert found == ["Fan min speed", "speed"]


def test_an_entity_name_that_is_no_link_is_found():
    pattern = wiring_check.entity_name_pattern(ENTITIES)
    for text in (
        "see *Setup\n  check*",
        "turn on *Enable on/off via Modbus*",
        f"turn on **Enable on/off via Modbus ([PH02{LINK}ph02))**",
    ):
        assert pattern.search(text), text
    assert not pattern.search("[*Setup check*](#setup-check)")


HINT_KEY = "enable_dehumidify_bms"


def hint_texts():
    """The reference and the texts Home Assistant shows, for one switch."""
    reference = (wiring_check.ROOT / "doc/entity-reference.md").read_text("utf-8")
    name = "Enable dehumidify (DEU) via Modbus (PH28)"
    english = wiring_check.shown_text(wiring_check.reference_text(reference, name))
    german = "PH28_Enable_DehumByBMS, 'Entfeuchtungsanforderung'"
    return reference, english, german


def test_a_hint_is_the_reference_without_links():
    reference, english, german = hint_texts()
    assert english.startswith(
        "Lets Home Assistant request dehumidifying (PH28_Enable_DehumByBMS)."
    )
    assert "](" not in english and "Turn it on" in english
    rows = register_doc.parse_registers(PAGE, UNUSED)
    hints = {HINT_KEY: (english, german)}
    assert wiring_check.hint_problems(hints, reference, rows) == []


@pytest.mark.parametrize(
    ("english", "german", "problem"),
    [
        (("dehumidifying", "drying"), ("", ""), "the reference says"),
        (("", ""), ("PH28_Enable_DehumByBMS", "PH28"), "does not name ['PH28_"),
        (("", ""), ("'Entfeuchtungs", "'Trocknungs"), "'Entfeuchtungsanforderung'"),
    ],
)
def test_a_hint_that_differs_from_the_reference_is_found(english, german, problem):
    reference, shown, translated = hint_texts()
    hints = {HINT_KEY: (shown.replace(*english), translated.replace(*german))}
    rows = register_doc.parse_registers(PAGE, UNUSED)
    problems = wiring_check.hint_problems(hints, reference, rows)
    assert any(problem in found for found in problems), problems


@pytest.mark.parametrize(
    ("drawn", "below", "problem"),
    [
        ("start speed PE28", "[PE28_Frequency_Level1](x#pe28) (start speed).", None),
        ("start speed PE28", "", "PE28_Frequency_Level1 is not linked below it"),
        (
            "start speed",
            "[PE28_Frequency_Level1](x#pe28) (start speed).",
            "PE28_Frequency_Level1 is linked but not shown",
        ),
        ("command 1105", "", "shows the address 1105"),
    ],
)
def test_diagram_problems_are_found(drawn, below, problem):
    page = (
        f"![a picture](../images/unit/a.svg)\n\n*Caption.*\n\nIn the picture: {below}\n"
    )
    svg = f"<svg><title>PE29</title><text>{drawn}</text></svg>"
    problems = wiring_check.diagram_problems(
        page, "a.svg", svg, register_doc.load_registers()
    )
    assert problems == ([f"a.svg: {problem}"] if problem else [])
