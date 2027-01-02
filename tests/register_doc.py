"""Read ``doc/references/MODBUS_REGISTERS.md``, the home of every register fact,
and its sub page of the registers the HRDS+ does not use (ADR-0042).

Only for the wiring check (ADR-0040), which compares the code, the simulator and
the documents with the page. No program takes its registers from here: Python code
uses ``custom_components/innova_hrds/registers.py``.
"""

from __future__ import annotations

import itertools
import pathlib
import re
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTER_DOC = ROOT / "doc/references/MODBUS_REGISTERS.md"
UNUSED_DOC = ROOT / "doc/references/MODBUS_REGISTERS_UNUSED.md"

# A parameter code as documents write it: PH02, Pb01, HCF1, PSd2, PSdM.
CODE = r"(?:P[A-Z]\d\d|P[br]\d\d|H[A-D]\d\d|HCF\d|PSd[\dM])"

_HEADING = re.compile(r"^(#{2,3}) (\d+(?:\.\d+)?)\.? (.+?)\s*$")
_ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
_NUMBER = r"(-?\d+(?:\.\d+)?)(?![\d.])"
_RANGE = re.compile(rf"^{_NUMBER}\s*[…–-]\s*{_NUMBER}(?:\s+([^\s(]+))?")
_REF_RANGE = re.compile(r"^\[\w+\]\([^)#]*#(\w+)\) – \[\w+\]\([^)#]*#(\w+)\)")
_TIME_RANGE = "0:00:00–23:59:59"
# Footnotes of the range column: hej.luft's HRDS+ range, or only the controller's.
_FOOTNOTE = re.compile(r"\s*\[([¹²])\]\(#range-(?:hrds|controller)\)")
_CONTROLLER = "; controller "  # "20…40 % ¹; controller 0…100 %"
CODED = re.compile(r"(\d+)=([^`,]+)")  # `0=Off`, `0=Off,1=On`
QUOTED = re.compile(r"(?:`(\d+)`/)?`(\d+)`\s*=\s*([^,;.`)*]+)(?=[,;.)])")  # `0`=unused
LISTED = re.compile(r"\((\d+ [^()=]+)\)")  # (0 none, 1 light)


@dataclass
class Register:
    """One row of the register tables."""

    address: int
    hex_address: int
    section: str  # "7.2"
    title: str  # "Fans (PF)"
    name: str  # with spelling variants: "PF28_MinSpeedFan_Dehum"
    anchors: list[str]
    access: str
    scale: str
    range: str
    meaning: str
    page: str  # file name of the page that has the row
    values: dict[int, str] = field(default_factory=dict)
    closed: bool = False  # ``values`` lists every allowed value
    limits: tuple[float, float, str | None] | None = (
        None  # (min, max, unit), controller
    )
    vendor_limits: tuple[float, float] | None = None  # hej.luft's for the HRDS+
    footnote: str | None = None  # "¹": HRDS+ range, "²": controller range

    @property
    def code(self) -> str | None:
        """Anchor of the parameter code in lower case ("pf28"), if it has one."""
        return next((a for a in self.anchors if not a.startswith("reg-")), None)

    @property
    def anchor(self) -> str:
        """The anchor documents link to: the code's, else the address's."""
        return self.code or f"reg-{self.address}"

    @property
    def full_name(self) -> str:
        """The one name documents use (ADR-0048): "PH02_Enable_OnOffByBMS".

        The low word of a 32-bit value stands for the value, without "(Low)".
        """
        return self.name.split(" (also ")[0].removesuffix(" (Low)")

    @property
    def short_name(self) -> str | None:
        """The code as documents write it: "PH02", "SEtC"."""
        return self.full_name.split("_")[0] if self.code else None

    @property
    def factor(self) -> float | None:
        """The scale as a number, None if the row does not state one."""
        match = re.search(r"×([\d.]+)", self.scale)
        return float(match.group(1)) if match else None

    @property
    def unit(self) -> str | None:
        """Unit of the range or, for a live value, of the scale column."""
        unit = self.limits[2] if self.limits else None
        if unit is None and (
            match := re.match(r"INT16(?: ×[\d.]+)? ([^\s/×]+)", self.scale)
        ):
            unit = match.group(1)
        return (unit or "").removesuffix("RH").rstrip(";") or None

    @property
    def signed(self) -> bool:
        """The page says that the value can be negative."""
        return "INT16" in self.scale or bool(self.limits and self.limits[0] < 0)


def plain(text: str) -> str:
    """Markdown without links, code marks and bold."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return text.replace("`", "").replace("**", "")


def _enum(text: str) -> dict[int, str]:
    """Enum values named in a piece of text, in any of the page's notations."""
    found: dict[int, str] = {}
    for span in re.findall(r"`([^`]+)`", text):
        found.update((int(n), name.strip()) for n, name in CODED.findall(span))
    for also, number, name in QUOTED.findall(text):
        found.update((int(n), name.strip()) for n in (also, number) if n)
    for group in LISTED.findall(text):
        pairs = [re.fullmatch(r"(\d+) (.+)", part) for part in group.split(", ")]
        if len(pairs) > 1 and all(pairs):
            found.update((int(p[1]), p[2]) for p in pairs)
    return found


def _enums_elsewhere(text: str) -> dict[str, dict[int, str]]:
    """Enum values the page gives outside the row, by anchor (``f_p``: the modes)."""
    found: dict[str, dict[int, str]] = {}
    # §1: | Baud rate | `9600` | [PH12_Modbus_Baud](#ph12) — `0=1200,…` |
    for anchor, rest in re.findall(
        r"^\|[^|]*\|[^|]*\| \[\w+\]\(#([\w-]+)\) — (.*)\|$", text, re.M
    ):
        found[anchor] = _enum(rest)
    # §8.2: a table headed | [HA00](#ha00) value | Meaning | …
    # or for several, | [HA01](#ha01), [HA04](#ha04) to [HA07](#ha07) value | …
    for head, table in re.findall(
        r"^\| (\[[^|]*) value \|.*\n\|[-|]+\n((?:\|.*\n)+)", text, re.M
    ):
        rows = re.findall(r"^\| `(\d+)` \| ([^|*]+)", table, re.M)
        values = {int(n): name.strip() for n, name in rows}
        for first, last in re.findall(r"\(#(\w+)\)(?: to \[\w+\]\(#(\w+)\))?", head):
            for number in range(int(first[2:]), int((last or first)[2:]) + 1):
                found[f"{first[:2]}{number:02}"] = values
    if modes := re.search(r"A mode register holds\s(.*?);", text, re.S):
        found["f_p"] = _enum(modes[1])
    return found


def _limits(text: str) -> tuple[float, float, str | None] | None:
    if text == _TIME_RANGE:  # in seconds
        return 0, 24 * 3600 - 1, None
    match = _RANGE.match(text.replace("−", "-"))
    return (float(match[1]), float(match[2]), match[3]) if match else None


def _range_cell(text: str) -> dict:
    """Range column: the footnote, the controller's range and hej.luft's."""
    note = _FOOTNOTE.search(text)
    first, _, controller = _FOOTNOTE.sub("", text).partition(_CONTROLLER)
    vendor = _limits(first) if controller else None
    return {
        "footnote": note and note[1],
        "limits": _limits(controller or first),
        "vendor_limits": vendor and vendor[:2],
    }


def parse_registers(text: str, unused: str = "") -> list[Register]:
    """Every register row, in page order.

    ``unused`` is the text of the sub page. Its rows follow the main page's in the
    section of the same number.
    """
    rows = _parse_page(text, REGISTER_DOC.name) + _parse_page(unused, UNUSED_DOC.name)
    sections = list(dict.fromkeys(section for section, _ in _headings(text)))
    rows.sort(key=lambda row: sections.index(row.section))
    # A range between two other settings: their own outer limits.
    by_code = {row.code: row for row in rows if row.code}
    for row in rows:
        if ref := _REF_RANGE.match(row.range):
            low, high = by_code[ref[1]].limits, by_code[ref[2]].limits
            if low and high:
                row.limits = (low[0], high[1], low[2])
    return rows


def _headings(text: str) -> list[tuple[str, str]]:
    """Number and title of the sections."""
    found = map(_HEADING.match, text.splitlines())
    return [(match.group(2), match.group(3)) for match in found if match]


def _parse_page(text: str, page: str) -> list[Register]:
    elsewhere = _enums_elsewhere(text)
    rows: list[Register] = []
    section = title = ""
    for line in text.splitlines():
        if heading := _HEADING.match(line):
            section, title = heading.group(2), heading.group(3)
        if not line.startswith("| `0x"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            raise ValueError(f"register row with {len(cells)} cells: {line[:80]}")
        name = _ANCHOR.sub("", cells[2]).replace("`", "")
        anchors = _ANCHOR.findall(cells[2])
        # The table around a row wins: it is complete where the row is not.
        values = {} if name.startswith("Packed") else _enum(f"{cells[5]} {cells[6]}")
        for anchor in anchors:
            values = elsewhere.get(anchor, values)
        if re.fullmatch(r"F\d_\w+_p\d", name):
            values = elsewhere.get("f_p", values)
        # Some rows name only the values that matter ("`0`=unused, `45`=room
        # probe"): complete is a run from 0, or a row that says "Only".
        run = len(values) > 1 and set(values) == set(range(max(values) + 1))
        rows.append(
            Register(
                address=int(cells[1]),
                hex_address=int(cells[0].strip("`"), 16),
                section=section,
                title=title,
                name=name,
                anchors=anchors,
                access=cells[3],
                scale=cells[4],
                range=cells[5],
                meaning=cells[6],
                page=page,
                values=values,
                closed=run or bool(values and "Only " in cells[6]),
                **_range_cell(cells[5]),
            )
        )
    return rows


def load_registers() -> list[Register]:
    return parse_registers(
        REGISTER_DOC.read_text(encoding="utf-8"),
        UNUSED_DOC.read_text(encoding="utf-8"),
    )


# --------------------------------------------------------------------------
# Consistency of the page itself, and of everything that cites it
# --------------------------------------------------------------------------
def table_problems(rows: list[Register]) -> list[str]:
    """Rows that contradict themselves or each other."""
    problems = []
    names = {row.address: row.name for row in rows}
    # Both words must be marked: only then do programs read and write the pair.
    for row in rows:
        for word, other, step in (("(High)", "(Low)", -1), ("(Low)", "(High)", 1)):
            wanted = row.name.removesuffix(word) + other
            if row.name.endswith(word) and names.get(row.address + step) != wanted:
                problems.append(f"{row.address + step} is not {wanted}")
    seen: dict[object, int] = {}
    for row in rows:
        where = f"{row.address} {row.name}"
        full = row.full_name
        if not re.fullmatch(r"\w+( \(High\))?", full) or (
            row.code and not full.lower().startswith(f"{row.code}_")
        ):
            problems.append(f"{where}: {full} is no full name")
        if row.hex_address != row.address:
            problems.append(f"{where}: 0x{row.hex_address:04X} is {row.hex_address}")
        if f"reg-{row.address}" not in row.anchors:
            problems.append(f"{where}: no anchor reg-{row.address}")
        for key in (row.address, *row.anchors, full):
            if key in seen:
                problems.append(f"{where}: {key} is also at {seen[key]}")
            seen[key] = row.address
        if row.page == REGISTER_DOC.name and row.footnote != _wanted_footnote(row):
            problems.append(f"{where}: range footnote is {row.footnote}")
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


def _wanted_footnote(row: Register) -> str | None:
    """A writable number says whose range it shows; a time or date does not."""
    if _CONTROLLER in row.range:
        return "¹"
    own_range = row.limits and row.range != _TIME_RANGE
    if row.access == "R/W" and own_range and not _REF_RANGE.match(row.range):
        return "²"
    return None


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
        result.append((span, first.section, first.full_name, last.full_name))
    return result


def address_map_problems(text: str, rows: list[Register]) -> list[str]:
    """Differences between §9 and the rows it summarises."""
    part = text.split("\n## 9. ", 1)[1].split("\n## 10. ", 1)[0]
    listed = []
    for span, section, names in re.findall(
        r"^\| ([\d–]+) \| \[§([\d.]+)\]\([^)]*\) \| (.+?) \|$", part, re.M
    ):
        first, _, last = plain(names).partition(" … ")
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


def citation_problems(text: str, rows: list[Register], own_page: str = "") -> list[str]:
    """Links and code/address pairs in ``text`` that disagree with the tables.

    ``own_page`` is the file name if ``text`` is one of the register pages.
    """
    pages = {anchor: row.page for row in rows for anchor in row.anchors}
    anchors = {anchor: row.address for row in rows for anchor in row.anchors}
    problems = []
    for shown, page, anchor in _LINK.findall(text):
        target = page.rsplit("/", 1)[-1] or own_page
        if target not in (REGISTER_DOC.name, UNUSED_DOC.name):
            continue
        cited = re.fullmatch(r"\d{3,4}", shown) or re.fullmatch(CODE, shown)
        wanted = f"reg-{shown}" if shown.isdigit() else shown.lower()
        if anchor.startswith("reg-") and anchor not in anchors:
            problems.append(f"[{shown}] links to #{anchor}, which does not exist")
        elif cited and anchor != wanted:
            problems.append(f"[{shown}] links to #{anchor}")
        elif cited and anchor not in anchors:
            problems.append(f"[{shown}] is not a register")
        elif pages.get(anchor, target) != target:
            problems.append(f"[{shown}] is on {pages[anchor]}, not on {target}")
    # Only the link text counts now, so linked and plain pairs read the same.
    text = _LINK.sub(r"\1", text)
    pairs = _PAIR.findall(text) + [(c, a) for a, c in _ROW_PAIR.findall(text)]
    for code, address in pairs:
        if anchors.get(code.lower()) != int(address):
            problems.append(f"{code} is {anchors.get(code.lower())}, not {address}")
    return problems


# --------------------------------------------------------------------------
# How documents name a register (ADR-0048)
# --------------------------------------------------------------------------
_FENCE = re.compile(r"^( *)```.*?^ *```[^\n]*$", re.S | re.M)
_ITEM = re.compile(r"\s*(?:>\s*)*(?:[-*+]|\d+\.)\s")
_ANY_LINK = re.compile(r"\[([^\[\]]*)\]\(([^)#\s]*)(?:#([\w-]+))?\)")
ADDRESS_COLUMN = "| Address |"


def blocks(text: str) -> list[tuple[str, bool]]:
    """The paragraphs, list items and table rows, without code blocks.

    With each whether it is a row of a table whose first column is the address.
    """
    found: list[tuple[str, bool]] = []
    current: list[str] = []
    addressed = False

    def close() -> None:
        if current:
            found.append(("\n".join(current), False))
            current.clear()

    for line in _FENCE.sub("", text).splitlines():
        row = line.lstrip("> ").startswith("|")
        if row or line.startswith("#"):
            close()
            addressed = row and (addressed or line.startswith(ADDRESS_COLUMN))
            found.append((line, addressed))
            continue
        addressed = False
        if not line.strip("> ") or _ITEM.match(line):
            close()
        if line.strip("> "):
            current.append(line)
    close()
    return found


def naming_problems(
    text: str, rows: list[Register], entity_names: list[str], own_page: str = ""
) -> list[str]:
    """Registers that ``text`` does not name as ADR-0048 says.

    A link to a register shows its full name; within one paragraph, list item or
    table row, the code alone is enough after that. A name or code is always a link,
    except in an entity name. In a register row of the register pages (``own_page``)
    the cells that define the register are not looked at, and the others need no link
    to the row's own register; its range cell has the code alone. A row that starts with the linked address needs no full
    name.
    """
    by_anchor = {anchor: row for row in rows for anchor in row.anchors}
    spellings = {id(row): _spellings(row) for row in rows}
    names = {name for found in spellings.values() for name in found}
    bare = re.compile(rf"(?<!\w)(?:{_any_of(names)})(?!\w)")
    titles = _any_of(entity_names).replace(r"\ ", r"\s+")  # also across a line break
    entities = re.compile(rf"(\*{{1,2}})(?:{titles})\1")
    problems = []
    for block, addressed in blocks(text):
        own: set[str] = set()
        where = ""
        in_range = 0  # links of the range cell, which come first
        if own_page and (found := _ROW_START.match(block)):
            row = by_anchor[f"reg-{found[1]}"]
            own = spellings[id(row)]
            where = f"row {row.address}: "
            block = "|".join(block.split("|")[6:])  # the range and the meaning
            in_range = len(_ANY_LINK.findall(block.split("|")[0]))
            if re.search(rf"\| (?:\*\*|`)?(?:{_any_of(own)})(?:\*\*|`)? [—:-]", block):
                problems.append(f"{where}the meaning starts with its own name")
        in_map = _MAP_ROW.match(block)
        ends = set() if in_map else _range_ends(block, by_anchor, _DASH)
        may_be_ends = _range_ends(block, by_anchor, _TO)
        named = set()
        for number, (shown, page, anchor) in enumerate(_ANY_LINK.findall(block)):
            target = page.rsplit("/", 1)[-1] or own_page
            row = by_anchor.get(anchor)
            if row is None or target not in (REGISTER_DOC.name, UNUSED_DOC.name):
                problems += [
                    f"{where}{name} is in the text of a link to another place"
                    for name in bare.findall(entities.sub("", shown))
                ]
                continue
            if addressed and number == 0 and shown == str(row.address):
                own = spellings[id(row)]  # the address is the link of the row
                continue
            if anchor != row.anchor:
                problems.append(
                    f"{where}[{shown}] links to #{anchor}, not #{row.anchor}"
                )
            if where and shown in own:
                problems.append(f"{where}[{shown}] links to its own row")
            if row.short_name and (number < in_range or number in ends):
                if shown != row.short_name:
                    problems.append(f"{where}the range has [{shown}], not the code")
            elif shown == row.short_name and number in may_be_ends:
                continue
            elif shown == row.full_name:
                named.add(shown)
            elif shown != row.short_name or not (addressed or row.full_name in named):
                problems.append(f"{where}[{shown}] is not [{row.full_name}]")
        bare_text = _ANY_LINK.sub("", block)
        linked = {
            str(by_anchor[anchor].address)
            for _, _, anchor in _ANY_LINK.findall(block)
            if anchor in by_anchor
        }
        if not own_page or where:
            problems += [  # a reader could not look it up in the link's text
                f"{where}{number} is the address of a register named here"
                for number in re.findall(
                    r"(?<![\w.,:/–-])\d{3,4}(?![\w.:–])", bare_text
                )
                if number in linked
            ]
        problems += [
            f"{where}{found[1]} is named twice in a row"
            for found in _TWICE.finditer(block)
        ]
        problems += [
            f"{where}0x{number} names a register by its address"
            for number in re.findall(r"`0x([0-9A-F]{4})`", bare_text)
            if f"reg-{int(number, 16)}" in by_anchor
        ]
        problems += [
            f"{where}{number} names a register by its address"
            for number in _BY_ADDRESS.findall(bare_text)
            if f"reg-{number}" in by_anchor
        ]
        problems += [
            f"{where}{name} is not a link"
            for name in bare.findall(entities.sub("", bare_text))
            if name not in own
        ]
    return problems


# Between the two ends of a range; "to" can also mean "set to".
_DASH = re.compile(r"\s*(?:–|-|…|\.\.\.?)\s*")
_TO = re.compile(r"\s+to\s+")
# The address map of §9 has the full names: | 1602–1626 | [§6](…) | first … last |
_MAP_ROW = re.compile(r"\| [\d–]+ \| \[§")


def _range_ends(block: str, by_anchor: dict, between: re.Pattern) -> set[int]:
    """Which links of the block are the ends of a range of two parameters."""
    links = list(_ANY_LINK.finditer(block))
    return {
        number
        for i, (first, last) in enumerate(itertools.pairwise(links))
        if between.fullmatch(block[first.end() : last.start()])
        and all((row := by_anchor.get(end[3])) and row.code for end in (first, last))
        for number in (i, i + 1)
    }


# A register row: its address in the second cell.
_ROW_START = re.compile(r"\| `0x[0-9A-F]+` \| (\d+) \|")
_BY_ADDRESS = re.compile(r"\b(?:[Rr]eg(?:ister)?\.?|[Aa]ddress|Adresse) `?(\d{3,4})\b")
# "[X](#x) 3, [X](#x)" or "[PH02_…](#ph02) ([PH02](#ph02))".
_TWICE = re.compile(r"\[(\w+)\]\(([^)]*)\)(?: = \w+| \d+)?[\s,(:]*\[\w+\]\(\2\)")


def _spellings(row: Register) -> set[str]:
    """Every way a text may write the register: full name, code, the manual's names."""
    if row.name.endswith("(High)"):  # its base name is the low word's
        return {row.full_name}
    names = {row.full_name, *re.split(r" \(also |\)? \(|\)", row.name)}
    if row.code:
        names |= {row.short_name, row.full_name.split("_", 1)[1]}
    # Plain words ("Preheating", "Language") are no names.
    return {n for n in names if n and not re.fullmatch("[A-Z][a-z]+", n)}


def _any_of(names) -> str:
    return "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
