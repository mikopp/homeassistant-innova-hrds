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
        ("[PH02](#ph02)", "[PH02](#ph03)", "[PH02] links to #ph03"),
        ("[PH02](#ph02)", "[Pr01](#pr01)", "is on MODBUS_REGISTERS_UNUSED.md"),
        ("0…999 s [²](#range-controller)", "0…999 s", "range footnote is None"),
        ("[¹](#range-hrds)", "[²](#range-controller)", "range footnote is ²"),
        ("([1778](#reg-1778))", "([1779](#reg-1779))", "PH02 is 1778, not 1779"),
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
