"""Read ``doc/references/MODBUS_REGISTERS.md``, the home of every register fact.

One parser for everything that needs the register table (ADR-0039): the wiring
check compares the integration with it, the simulator and the bring-up script
take their addresses from it. Standard library only; imports nothing from the
integration, so the simulator stays independent of it (ADR-0019).
"""

from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTER_DOC = ROOT / "doc/references/MODBUS_REGISTERS.md"

# A parameter code as documents write it: PH02, Pb01, HCF1, PSd2, PSdM.
CODE = r"(?:P[A-Z]\d\d|P[br]\d\d|H[A-D]\d\d|HCF\d|PSd[\dM])"

_HEADING = re.compile(r"^(#{2,3}) (\d+(?:\.\d+)?)\.? (.+?)\s*$")
_ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
_RANGE = re.compile(r"^(-?[\d.]+)\s*[…–-]\s*(-?[\d.]+)(?:\s+([^\s(]+))?")
_VALUE = re.compile(r"`(\d+)(?:=([^`]*))?`")
_VALUE_TABLE = re.compile(r"^\| \[(\w+)\]\(#\w+\) value \|")


@dataclass
class Register:
    """One row of the register tables."""

    address: int
    hex_address: int
    section: str  # "7.2"
    title: str  # "Fans (PF)"
    name: str  # as the manual writes it: "PF28_MinSpeedFan_Dehum"
    anchors: list[str]
    access: str
    scale: str
    range: str
    meaning: str
    values: dict[int, str] = field(default_factory=dict)

    @property
    def code(self) -> str | None:
        """Anchor of the parameter code in lower case ("pf28"), if it has one."""
        return next((a for a in self.anchors if not a.startswith("reg-")), None)

    @property
    def factor(self) -> float | None:
        """The scale as a number, None if the row does not state one."""
        match = re.search(r"×([\d.]+)", self.scale)
        return float(match.group(1)) if match else None

    @property
    def limits(self) -> tuple[float, float, str | None] | None:
        """(min, max, unit) if the range is numeric."""
        match = _RANGE.match(self.range)
        if not match:
            return None
        return float(match.group(1)), float(match.group(2)), match.group(3)


def plain(text: str) -> str:
    """Markdown without links, code marks and bold."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return text.replace("`", "").replace("**", "")


def parse_registers(text: str) -> list[Register]:
    """Every register row, in page order."""
    rows: list[Register] = []
    tables: dict[str, dict[int, str]] = {}
    section = title = ""
    table = None
    for line in text.splitlines():
        if heading := _HEADING.match(line):
            section, title = heading.group(2), heading.group(3)
        if value_table := _VALUE_TABLE.match(line):
            table = tables.setdefault(value_table.group(1).lower(), {})
        elif not line.startswith("|"):
            table = None
        elif table is not None and (value := re.match(r"\| `(\d+)` \| ([^|]+)", line)):
            table[int(value.group(1))] = value.group(2).strip()
        if not line.startswith("| `0x"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            raise ValueError(f"register row with {len(cells)} cells: {line[:80]}")
        name = _ANCHOR.sub("", cells[2])
        rows.append(
            Register(
                address=int(cells[1]),
                hex_address=int(cells[0].strip("`"), 16),
                section=section,
                title=title,
                name=name.replace("`", ""),
                anchors=_ANCHOR.findall(cells[2]),
                access=cells[3],
                scale=cells[4],
                range=cells[5],
                meaning=cells[6],
                values={int(n): v for n, v in _VALUE.findall(cells[5] + cells[6])},
            )
        )
    for row in rows:
        if row.code in tables:
            row.values = tables[row.code]
    return rows


def load_registers() -> list[Register]:
    return parse_registers(REGISTER_DOC.read_text(encoding="utf-8"))


class RegisterMap:
    """Look an address up by parameter code or by the manual's register name."""

    def __init__(self, rows: list[Register] | None = None) -> None:
        self.rows = load_registers() if rows is None else rows
        self._by_name = {row.name.split(" (also ")[0]: row for row in self.rows}
        self._by_name |= {row.code: row for row in self.rows if row.code}

    def __getitem__(self, name: str) -> Register:
        return self._by_name.get(name) or self._by_name[name.lower()]

    def address(self, name: str) -> int:
        return self[name].address


# --------------------------------------------------------------------------
# Consistency of the page itself, and of everything that cites it
# --------------------------------------------------------------------------
def table_problems(rows: list[Register]) -> list[str]:
    """Rows that contradict themselves or each other."""
    problems = []
    seen: dict[object, int] = {}
    for row in rows:
        where = f"{row.address} {row.name}"
        if row.hex_address != row.address:
            problems.append(f"{where}: 0x{row.hex_address:04X} is {row.hex_address}")
        if f"reg-{row.address}" not in row.anchors:
            problems.append(f"{where}: no anchor reg-{row.address}")
        for key in (row.address, *row.anchors):
            if key in seen:
                problems.append(f"{where}: {key} is also at {seen[key]}")
            seen[key] = row.address
        named = re.match(CODE, row.name)
        high_word = row.name.endswith("(High)")  # the low word carries the anchor
        if named and not high_word and named.group().lower() != row.code:
            problems.append(f"{where}: code anchor is {row.code}")
        # §6 to §8 are grouped by code: "7.2 Fans (PF)". Passwords sit in the
        # menu they open.
        if row.section[0] in "678" and row.code and not row.code.startswith("psd"):
            group = "PM" if row.section == "6" else row.title[-3:-1]
            if not row.code.startswith(group.lower()):
                problems.append(f"{where}: does not belong in §{row.section}")
    return problems


def address_map(rows: list[Register]) -> list[tuple[str, str, str, str]]:
    """The rows §9 must hold: (addresses, section, first name, last name)."""
    runs: list[list[Register]] = []
    for row in sorted(rows, key=lambda r: r.address):
        if runs and runs[-1][-1].section == row.section:
            runs[-1].append(row)
        else:
            runs.append([row])
    result = []
    for run in runs:
        first, last = run[0], run[-1]
        span = str(first.address)
        if first is not last:
            span += f"–{last.address}"
        result.append((span, first.section, first.name, last.name))
    return result


def address_map_problems(text: str, rows: list[Register]) -> list[str]:
    """Differences between §9 and the rows it summarises."""
    part = text.split("\n## 9. ", 1)[1].split("\n## 10. ", 1)[0]
    listed = []
    for span, section, names in re.findall(
        r"^\| ([\d–]+) \| \[§([\d.]+)\]\([^)]*\) \| (.+?) \|$", part, re.M
    ):
        first, _, last = names.partition(" … ")
        listed.append((span, section, first, last or first))
    expected = address_map(rows)
    return [f"§9 lacks {row}" for row in expected if row not in listed] + [
        f"§9 lists {row}" for row in listed if row not in expected
    ]


_LINK = re.compile(r"\[`?(\w+)`?\]\(([^)#\s]*)#([\w-]+)\)")
# "PH02 (1778)", "HA00 (reg 1803)", "PH05=1781", "[PH02](…) ([1778](…))" and the
# address and code cells of a table row. Not the end of a range or a list
# ("PF27/PF28 (1852/1853)"), where the first address is another code's.
_PAIR = re.compile(
    r"(?<![\w/–,&…-])(?<!and )(?<!or )(" + CODE + r")(?:_\w+)?`?"
    r"(?: ?\((?:reg(?:ister)? )?| ?= ?)(\d{4})\b"
)
_ROW_PAIR = re.compile(r"^\| (\d{3,4}) \| (" + CODE + r")\b", re.M)


def citation_problems(text: str, rows: list[Register], is_page: bool) -> list[str]:
    """Links and code/address pairs in ``text`` that disagree with the table."""
    anchors = {anchor: row.address for row in rows for anchor in row.anchors}
    problems = []
    for shown, page, anchor in _LINK.findall(text):
        if not (page.endswith("MODBUS_REGISTERS.md") or (is_page and not page)):
            continue
        cited = re.fullmatch(r"\d{3,4}", shown) or re.fullmatch(CODE, shown)
        wanted = f"reg-{shown}" if shown.isdigit() else shown.lower()
        if anchor.startswith("reg-") and anchor not in anchors:
            problems.append(f"[{shown}] links to #{anchor}, which does not exist")
        elif cited and anchor != wanted:
            problems.append(f"[{shown}] links to #{anchor}")
        elif cited and anchor not in anchors:
            problems.append(f"[{shown}] is not a register")
    # Only the link text counts now, so linked and plain pairs read the same.
    text = _LINK.sub(r"\1", text)
    pairs = _PAIR.findall(text) + [(c, a) for a, c in _ROW_PAIR.findall(text)]
    for code, address in pairs:
        if anchors.get(code.lower()) != int(address):
            problems.append(f"{code} is {anchors.get(code.lower())}, not {address}")
    return problems
