"""Register rows of MODBUS_REGISTERS.md and the vendor's parameter files (.map).

Shared by ``diagnose_hrds.py``, ``hrds_parameters.py`` and
``tests/wiring_check.py``; standard library only. The integration must not
import it (ADR-0039).

* ``read_registers`` reads the rows of ``doc/references/MODBUS_REGISTERS.md``,
  the only home of addresses, scales, ranges and enum values.
* ``resolve_key`` maps a parameter key of a ``.map`` file (``kyPU13_…``) to its
  row. There is no key table.
* ``parse_map`` / ``render_map`` read and write a ``.map`` file, byte for byte.
* ``item_raw`` / ``set_raw`` convert an item to its raw value and back.

A raw value is the signed integer the register holds; for a 32-bit value the
one both words hold together, low word at the lower address.
"""

from __future__ import annotations

import pathlib
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTER_DOC = ROOT / "doc/references/MODBUS_REGISTERS.md"
PARAMETER_FILES = ROOT / "doc/references/parameter-files"

# --------------------------------------------------------------------------
# Keys that are not plain settings (ADR-0039). These are the only
# lists; judge a key by its register (``key_groups``), which also catches
# another spelling of one of these keys.
# --------------------------------------------------------------------------
# Act when written: never read into a backup, never written.
COMMAND_KEYS = (
    "kyStartHoliday_custom",
    "kyPH15_RestoreDefault",
    "kyPH18_HistoryReset",
    "kyPT01_Enable_TestMode",
    "kyPT02_SpeedSupplyFan_TEST",
    "kyPT03_SpeedReturnFan_TEST",
    "kyPT04_PercExtDamper_TEST",
    "kyPT05_DOrecircDamper_TEST",
    "kyPT06_DOseriousAlarm_TEST",
    "kyPT07_DObypassFC_TEST",
    "kyPT08_DOwaterCond_TEST",
    "kyPT09_DOwaterFlow_TEST",
    "kyPT10_DOcmp_TEST",
    "kyPT11_PercCmp_TEST",
)
# Only on request, and never printed.
PASSWORD_KEYS = (
    "kyPSd1_UserPassword",
    "kyPSd2_MaintainPassword",
    "kyPSd3_InstallerPassword",
    "kyPSd4_CostructorPassword",
    "kyPSdM_ImportExportPassword",
)
# Changing one cuts the connection: restored only on request, and last.
SERIAL_KEYS = (
    "kyPH11_Modbus_Address",
    "kyPH12_Modbus_Baud",
    "kyPH13_Modbus_Parity",
    "kyPH14_Modbus_StopBit",
)


class ParameterError(ValueError):
    """A register row, key, value or parameter file that cannot be used."""


# --------------------------------------------------------------------------
# Register rows
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Register:
    """One row; ``low`` and ``high`` are raw limits, None if the page has none."""

    address: int
    cell: str  # the name cell as written
    names: tuple[str, ...]
    codes: tuple[str, ...]  # anchors other than reg-…, lower case
    access: str
    scale: float = 1
    low: int | None = None
    high: int | None = None
    unit: str = ""  # of the range
    int16: bool = False  # the row says so
    values: Mapping[int, str] = field(default_factory=dict)
    closed: bool = False  # ``values`` lists every allowed value
    words: int = 1
    high_word: bool = False  # second word of the row before
    time: bool = False  # time of day in seconds

    @property
    def signed(self) -> bool:
        return self.int16 or (self.low is not None and self.low < 0)


Registers = dict[int, Register]

ROW = re.compile(r"`0x([0-9A-Fa-f]{4})`\s*\|\s*(\d+)\s*\|([^|]+)\|([^\n]*)")
NUMBER = r"(-?\d+(?:\.\d+)?)"
SCALE = re.compile(r"×([\d.]+)")
RANGE = re.compile(rf"^{NUMBER}\s*[-…–]\s*{NUMBER}(?!\.\d)\s*([^\s(;]*)")
REF_RANGE = re.compile(r"^\[\w+\]\(#(\w+)\)…\[\w+\]\(#(\w+)\)")
TIME_RANGE = "0:00:00–23:59:59"
WORD = re.compile(r"\s*\((Low|High)\)")
CODED = re.compile(r"(\d+)=([^`,]+)")  # `0=Off`, `0=Off,1=On`
QUOTED = re.compile(r"(?:`(\d+)`/)?`(\d+)`\s*=\s*([^,;.`)*]+)(?=[,;.)])")  # `0`=unused
LISTED = re.compile(r"\((\d+ [^()=]+)\)")  # (0 none, 1 light)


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
    # §1: | Baud rate | `9600` | `0x06EE` ([1774](#reg-1774)) — `0=1200,…` |
    for anchor, rest in re.findall(r"^\|.*\(#(reg-\d+)\)\) — (.*)\|$", text, re.M):
        found[anchor] = _enum(rest)
    # §8.2: a table headed | [HA00](#ha00) value | Meaning | …
    for anchor, table in re.findall(
        r"^\| \[\w+\]\(#(\w+)\) value \|.*\n\|[-|]+\n((?:\|.*\n)+)", text, re.M
    ):
        rows = re.findall(r"^\| `(\d+)` \| ([^|*]+)", table, re.M)
        found[anchor] = {int(n): name.strip() for n, name in rows}
    if modes := re.search(r"A mode register holds\s(.*?);", text, re.S):
        found["f_p"] = _enum(modes[1])
    return found


def read_registers(text: str | None = None) -> Registers:
    """The register rows of the reference page, by address."""
    if text is None:
        text = REGISTER_DOC.read_text(encoding="utf-8")
    elsewhere = _enums_elsewhere(text)
    rows: Registers = {}
    refs: dict[int, tuple[str, str]] = {}
    for hex_addr, dec, cell, rest in ROW.findall(text):
        address = int(dec)
        if int(hex_addr, 16) != address:
            raise ParameterError(f"0x{hex_addr} and {dec} are not the same address")
        if address in rows:
            raise ParameterError(f"register {dec} has two rows")
        cells = [c.strip() for c in rest.strip().strip("|").split("|")]
        if len(cells) != 4:
            raise ParameterError(f"register {dec}: {len(cells) + 3} cells, not 7")
        anchors = re.findall(r'<a id="([^"]+)"></a>', cell)
        if f"reg-{dec}" not in anchors:
            raise ParameterError(f"register {dec} has no anchor reg-{dec}")
        access, scale_cell, range_cell, meaning = cells
        range_cell = range_cell.replace("−", "-")
        plain = re.sub(r"<a [^>]*></a>", "", cell)
        word = WORD.search(plain)
        plain = WORD.sub("", plain)
        names = tuple(re.findall(r"`([^`]+)`", plain)) or (plain.strip(),)
        high_word = bool(word) and word[1] == "High"
        if high_word:
            before = rows.get(address - 1)
            if before is None or before.names != names:
                raise ParameterError(f"register {dec} is no high word of {dec} - 1")
            rows[address - 1] = replace(before, words=2)

        found = SCALE.search(f"{scale_cell} {range_cell}")
        found = found or re.search(r"\((?:INT16 )?×([\d.]+)", meaning)
        scale = float(found[1]) if found else 1
        low = high = None
        unit = ""
        time = range_cell == TIME_RANGE
        if time:
            low, high = 0, 24 * 3600 - 1
        elif limits := RANGE.match(range_cell):
            low, high = (round(float(v) / scale) for v in limits.groups()[:2])
            unit = limits[3]
        elif ref := REF_RANGE.match(range_cell):
            refs[address] = ref.groups()

        # The table around a row wins: it is complete where the row is not.
        values = _enum(f"{range_cell} {meaning}")
        for anchor in anchors:
            values = elsewhere.get(anchor, values)
        if re.fullmatch(r"F\d_\w+_p\d", names[0]):
            values = elsewhere.get("f_p", values)
        # Some rows name only the values that matter ("`0`=unused, `45`=room
        # probe"): complete is a run from 0, or a row that says "Only".
        run = len(values) > 1 and set(values) == set(range(max(values) + 1))
        rows[address] = Register(
            address=address,
            cell=cell.strip(),
            names=names,
            codes=tuple(a for a in anchors if not a.startswith("reg-")),
            access=access,
            scale=scale,
            low=low,
            high=high,
            unit=unit,
            int16="INT16" in f"{scale_cell} {meaning}",
            values=values,
            closed=run or bool(values and "Only " in meaning),
            high_word=high_word,
            time=time,
        )
    # A range between two other settings: their own outer limits.
    codes = {code: row for row in rows.values() for code in row.codes}
    for address, (first, last) in refs.items():
        rows[address] = replace(
            rows[address],
            low=codes[first].low,
            high=codes[last].high,
            unit=codes[first].unit,
        )
    return rows


def resolve_key(key: str, rows: Registers) -> Register:
    """The one register row a ``.map`` key names; ParameterError otherwise."""
    name = key.removeprefix("ky")
    base = name.removesuffix("_custom")
    code = name.split("_")[0].lower()
    settings = [row for row in rows.values() if not row.high_word]
    # In this order; the first rule that finds a row decides.
    rules = [
        lambda row: name in row.names,
        lambda row: name.lower() in (n.lower() for n in row.names),
        # `_custom` alias of a register, or of its `_BMS` command
        lambda row: base != name and {base, f"{base}_BMS"} & set(row.names),
        lambda row: base == name and code in row.codes,
    ]
    for rule in rules if name != key else []:
        found = [row for row in settings if rule(row)]
        if len(found) > 1:
            where = ", ".join(str(row.address) for row in found)
            raise ParameterError(f"{key} names several registers: {where}")
        if found:
            return found[0]
    raise ParameterError(f"{key} names no register of {REGISTER_DOC.name}")


def key_groups(rows: Registers) -> dict[int, str]:
    """``command``, ``password`` or ``serial`` by register address."""
    groups = {
        "command": COMMAND_KEYS,
        "password": PASSWORD_KEYS,
        "serial": SERIAL_KEYS,
    }
    return {
        resolve_key(key, rows).address: group
        for group, keys in groups.items()
        for key in keys
    }


def check_raw(row: Register, raw: int) -> None:
    """Raise ParameterError if the register cannot or must not hold the value."""
    bits = 16 * row.words
    low, high = (
        (-(1 << bits - 1), (1 << bits - 1) - 1) if row.signed else (0, (1 << bits) - 1)
    )
    low = low if row.low is None else row.low
    high = high if row.high is None else row.high
    # Never print a password (ADR-0039).
    shown = "the value" if any(c.startswith("psd") for c in row.codes) else raw
    if not low <= raw <= high:
        raise ParameterError(f"{row.names[0]}: {shown} is outside {low} to {high}")
    if row.closed and raw not in row.values:
        raise ParameterError(f"{row.names[0]}: {raw} is none of {sorted(row.values)}")


def to_words(row: Register, raw: int) -> list[int]:
    """The register words of a raw value, in address order (low word first)."""
    return [raw >> 16 * i & 0xFFFF for i in range(row.words)]


def from_words(row: Register, words: Iterable[int]) -> int:
    """The raw value of the register words read from the row's address on."""
    raw = sum(word << 16 * i for i, word in enumerate(words))
    bits = 16 * row.words
    return raw - (1 << bits) if row.signed and raw >> bits - 1 else raw


# --------------------------------------------------------------------------
# Parameter files
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Item:
    """One parameter as the file spells it; a part the item lacks is None."""

    key: str
    desc: str
    usr: str
    untranslated: str | None = None
    internal: str | None = None
    valblob: str | None = None


@dataclass(frozen=True)
class ParameterFile:
    header: str  # everything before the first item
    items: tuple[Item, ...]
    footer: str


ITEM = re.compile(r'<ITEM key="([^"]*)" R_map="RW">(.*?)</ITEM>\s*', re.S)
VALUE_TAGS = ("USR", "UNTRANSLATED", "INTERNAL", "VALBLOB")
PART = re.compile(rf"<(DESC|{'|'.join(VALUE_TAGS)})>(.*?)</\1>", re.S)
WRAP = 81  # the vendor's program breaks a line at the first gap from here on
# Texts of a switch; the file names them again as UNTRANSLATED (LIDEnabled).
SWITCH_TEXTS = (("Disabled", "Enabled"), ("Off", "On"))


def parse_map(data: bytes) -> ParameterFile:
    """Read a ``.map`` file. It is no XML: a text may hold a bare ``<``."""
    text = data.decode("iso-8859-1")
    head, start, rest = text.partition("<ITEMS>")
    body, end, tail = rest.partition("</ITEMS>")
    start += rest[: len(rest) - len(rest.lstrip())]
    if not start or not end:
        raise ParameterError("not a parameter file: no <ITEMS>")
    if junk := ITEM.sub("", body).strip():
        # Never the text itself, here and below: it may be a password (ADR-0039).
        near = re.search(r'key="([^"]*)"', junk)
        where = f" near {near[1]}" if near else ""
        raise ParameterError(f"text that is no parameter item{where}")
    items = []
    for key, content in ITEM.findall(body):
        tags = dict(PART.findall(content))
        other = re.sub(r"</?(?:VTP|VALUE)>", "", PART.sub("", content)).strip()
        if other or not {"DESC", "USR"} <= set(tags):
            raise ParameterError(f"{key}: unexpected item content")
        items.append(Item(key, tags["DESC"], *(tags.get(t) for t in VALUE_TAGS)))
    keys = [item.key for item in items]
    if twice := sorted({k for k in keys if keys.count(k) > 1}):
        raise ParameterError(f"keys listed twice: {', '.join(twice)}")
    return ParameterFile(head + start, tuple(items), end + tail)


def _render_item(item: Item) -> str:
    texts = (item.usr, item.untranslated, item.internal, item.valblob)
    parts = [
        f'<ITEM key="{item.key}" R_map="RW">',
        "<VTP>",
        f"<DESC>{item.desc}</DESC>",
        "</VTP>",
        "<VALUE>",
        *(f"<{t}>{v}</{t}>" for t, v in zip(VALUE_TAGS, texts) if v is not None),
        "</VALUE>",
        "</ITEM>",
    ]
    out = line = ""
    for part in parts[:-1]:
        line += part
        out += part
        if len(line) >= WRAP:
            out, line = f"{out}\r\n", ""
        else:
            out, line = f"{out} ", f"{line} "
    return f"{out}{parts[-1]}\r\n"


def render_map(file: ParameterFile) -> bytes:
    """The file as the vendor's program writes it."""
    items = "".join(map(_render_item, file.items))
    return (file.header + items + file.footer).encode("iso-8859-1")


def item_raw(item: Item) -> int:
    """The raw value of an item: INTERNAL, else VALBLOB, else USR as it stands."""
    try:
        if item.internal is not None:
            return int(item.internal)
        if item.valblob is None:
            return int(item.usr)
        if not item.valblob.startswith("$"):
            return int(item.valblob)
        raw = int(item.valblob[1:], 16)
    except ValueError as err:
        raise ParameterError(f"{item.key}: unreadable value") from err
    if raw >> 32:
        raise ParameterError(f"{item.key}: value has more than 32 bits")
    return raw - (1 << 32) if raw >> 31 else raw


EnumTexts = dict[tuple[str, int], tuple[str, str | None]]


def enum_texts(files: Iterable[ParameterFile]) -> EnumTexts:
    """The vendor's USR and UNTRANSLATED of every (key, enum value) in the files."""
    return {
        (item.key, item_raw(item)): (item.usr, item.untranslated)
        for file in files
        for item in file.items
        if item.internal is not None
    }


def _enum_text(
    item: Item, row: Register, raw: int, seen: EnumTexts
) -> tuple[str, str | None]:
    """USR and UNTRANSLATED: the vendor's, else the page's text, else the number."""
    if (item.key, raw) in seen:
        return seen[item.key, raw]
    for texts in SWITCH_TEXTS if item.untranslated else ():
        if item.usr in texts and raw in (0, 1):
            return texts[raw], f"LID{texts[raw]}"
    return row.values.get(raw, str(raw)), None


def set_raw(item: Item, row: Register, raw: int, seen: EnumTexts) -> Item:
    """The item with another raw value, in the item's own format (decimals)."""
    if item.internal is not None:
        usr, untranslated = _enum_text(item, row, raw, seen)
        return replace(item, usr=usr, untranslated=untranslated, internal=str(raw))
    if row.time:
        minutes, seconds = divmod(raw, 60)
        if seconds:
            raise ParameterError(f"{item.key}: no text known for a time with seconds")
        hours, minutes = divmod(minutes, 60)
        usr = f"{hours}h" + (f"{minutes}'" if minutes else "")
    else:
        decimals = len(item.usr.partition(".")[2])
        usr = f"{raw / 10**decimals:.{decimals}f}"
    # A whole positive number needs no VALBLOB: USR is the raw value.
    if not row.time and usr == str(raw) and raw >= 0:
        return replace(item, usr=usr, valblob=None)
    decimal = 0 <= raw < 1 << 15
    blob = str(raw) if decimal else f"${raw & 0xFFFFFFFF:X}"
    return replace(item, usr=usr, valblob=blob)
