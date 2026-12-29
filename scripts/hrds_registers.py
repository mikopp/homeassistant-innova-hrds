"""Parameter keys and the vendor's parameter files (.map), on the shared registers.

Shared by ``hrds_parameters.py``, ``hrds_load.py`` and ``tests/wiring_check.py``; standard library
only. The integration must not import it (ADR-0039).

* ``ROWS`` are the registers of the integration's ``registers.py`` by address, the
  one table of addresses, scales, ranges and enum values (ADR-0040).
* ``resolve_key`` maps a parameter key of a ``.map`` file (``kyPU13_…``) to its
  register. There is no key table.
* ``parse_map`` / ``render_map`` read and write a ``.map`` file, byte for byte.
* ``item_raw`` / ``set_raw`` convert an item to its raw value and back.

A raw value is the signed integer the register holds; for a 32-bit value the
one both words hold together, low word at the lower address.
"""

from __future__ import annotations

import importlib.util
import pathlib
import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARAMETER_FILES = ROOT / "doc/references/parameter-files"

if TYPE_CHECKING:
    from custom_components.innova_hrds.registers import Register


def _shared_registers() -> tuple[Register, ...]:
    """The integration's register table, without importing the integration.

    Its folder must not be on ``sys.path``: its ``select.py`` would hide Python's.
    """
    path = ROOT / "custom_components/innova_hrds/registers.py"
    spec = importlib.util.spec_from_file_location("hrds_shared_registers", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.REGISTERS


Registers = dict[int, "Register"]
ROWS: Registers = {row.address: row for row in _shared_registers()}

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

# What ``hrds_load.py`` may write, by parameter code (ADR-0041). Everything
# else is refused, so a new register is too until it is added here.
LOAD_GROUPS = ("PF", "PE", "Pb", "PS", "PU", "PA", "PC", "Pr")
LOAD_EXTRA = (
    *("FSC", "FSE", "FSN", "FRC", "FRE", "FRN"),  # fan speeds of the time bands
    *("PM00", "PM03"),  # service hour limits, not the counters
    *("PM80", "PM81", "PM82", "PM83", "PM84", "PM85"),  # probe calibration
    *("PM86", "PM87", "PM88", "PM89", "PM91", "PM92"),
    *("PH07", "PH08", "PH09", "PH10", "PH29", "PH30"),  # limits of the setpoints
    *("PH19", "PH20"),  # air quality probe; PH19 is the vendor's size code
    *("BKM", "BKU", "BKT", "LNG", "PH05", "PH06", "PH23"),  # display, units, LEDs
    *("PH31", "PH32", "PH33", "PH34", "PH35"),
)
LOAD_NEVER = (
    "PU01",  # humidity setpoint
    "PC05",  # season selection, its probe and its priority
    "PC06",
    "PC11",
    "PC12",  # on/off by a thermostat contact
    "PE27",  # fixed by the vendor for this compressor
    "PE28",
    "PE29",
)


class ParameterError(ValueError):
    """A register row, key, value or parameter file that cannot be used."""


# --------------------------------------------------------------------------
# Registers
# --------------------------------------------------------------------------
def resolve_key(key: str, rows: Registers) -> Register:
    """The one register a ``.map`` key names; ParameterError otherwise."""
    name = key.removeprefix("ky")
    base = name.removesuffix("_custom")
    code = name.split("_")[0].lower()
    settings = [row for row in rows.values() if not row.high_word]
    # In this order; the first rule that finds a row decides.
    rules = [
        lambda row: name == row.base_name,
        lambda row: name.lower() == row.base_name.lower(),
        # `_custom` alias of a register, or of its `_BMS` command
        lambda row: base != name and row.base_name in (base, f"{base}_BMS"),
        lambda row: base == name and row.code and code == row.code.lower(),
    ]
    for rule in rules if name != key else []:
        found = [row for row in settings if rule(row)]
        if len(found) > 1:
            where = ", ".join(str(row.address) for row in found)
            raise ParameterError(f"{key} names several registers: {where}")
        if found:
            return found[0]
    raise ParameterError(f"{key} names no register")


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


def loadable(row: Register) -> bool:
    """Whether ``hrds_load.py`` may write the register (ADR-0041)."""
    code = row.code or ""
    if not row.writable or code in LOAD_NEVER:
        return False
    # The whole code: PSd1, a password, is not of group PS.
    return code in LOAD_EXTRA or bool(
        re.fullmatch(rf"(?:{'|'.join(LOAD_GROUPS)})\d+", code)
    )


def check_raw(row: Register, raw: int) -> None:
    """Raise ParameterError if the register cannot or must not hold the value."""
    bits = 16 * row.words
    low, high = (
        (-(1 << bits - 1), (1 << bits - 1) - 1) if row.signed else (0, (1 << bits) - 1)
    )
    low, high = row.raw_limits or (low, high)
    # Never print a password (ADR-0039).
    shown = "the value" if (row.code or "").startswith("PSd") else raw
    if not low <= raw <= high:
        raise ParameterError(f"{row.base_name}: {shown} is outside {low} to {high}")
    if row.closed and raw not in row.values:
        raise ParameterError(f"{row.base_name}: {raw} is none of {sorted(row.values)}")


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
