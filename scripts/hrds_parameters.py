#!/usr/bin/env python3
"""Back up and restore the parameters of an HRDS+ over a Modbus TCP gateway.

A firmware update resets every parameter of the unit. This program saves them
before it and writes them back after it. It is a service tool of its own: it
needs neither Home Assistant nor the integration to be set up (ADR-0039).

* ``backup`` reads the parameters into a JSON file; ``--map`` also writes a
  parameter file (``.map``) as hej.luft's Parameters Manager uses it. It never
  overwrites a file and writes nothing to the unit.
* ``restore`` reads such a JSON or ``.map`` file, or one of
  ``doc/references/parameter-files/``, and prints what differs on the unit. It
  writes only with ``--apply``, and only after you confirmed that the values
  fit the unit's firmware.

Left out, by register:

* commands (factory reset, history reset, holiday start, test mode): never read
  and never written;
* passwords: only with ``--include-passwords``; their values are never printed;
* serial settings (Modbus address, baud rate, parity, stop bits): in every
  backup, but restored only with ``--include-serial``, and last, since changing
  them can cut the connection.

Requirements:  pip install 'pymodbus>=3.13.1'

Examples:
    python3 scripts/hrds_parameters.py 192.168.1.50 backup
    python3 scripts/hrds_parameters.py 192.168.1.50 backup before_update.json --map
    python3 scripts/hrds_parameters.py 192.168.1.50 restore before_update.json
    python3 scripts/hrds_parameters.py 192.168.1.50 restore before_update.json --apply
    python3 scripts/hrds_parameters.py 192.168.1.50 --port 8899 --unit 1 backup

Exit code: 0 = done (also a dry run that found differences), 1 = refused, or
finished with problems (listed), 2 = no communication with the unit.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import pathlib
import re
import sys
import textwrap
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import TYPE_CHECKING, Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path += [str(HERE), str(HERE.parent / "tests")]

try:
    from pymodbus import ModbusException
    from pymodbus.client import ModbusTcpClient
except ImportError:  # pragma: no cover - environment problem, not logic
    sys.exit("pymodbus is required:  pip install 'pymodbus>=3.13.1'")

import hrds_registers as hr  # noqa: E402
import wiring_check  # noqa: E402
from hrds_registers import ParameterError  # noqa: E402

if TYPE_CHECKING:
    from custom_components.innova_hrds.registers import Register


def _load_integration() -> tuple[Any, Any, Any]:
    """The integration's const.py, hub_const.py and identity.py, without Home Assistant.

    The stubs of ``tests/wiring_check.py`` stand in for it during the import
    only; afterwards ``sys.modules`` is as it was.
    """
    before = dict(sys.modules)
    try:
        wiring_check.install_stubs()
        sys.modules.update(
            {k: v for k, v in before.items() if k.split(".")[0] == "pymodbus"}
        )
        return (
            wiring_check.load_const(),
            wiring_check.load_hub_const(),
            importlib.import_module("innova_hrds.identity"),
        )
    finally:
        for name in set(sys.modules) - set(before):
            if name.split(".")[0] in ("homeassistant", "innova_hrds"):
                del sys.modules[name]
        sys.modules.update(before)


const, hub_const, identity = _load_integration()

FORMAT, VERSION = "hrds-parameters", 1
DRIVER = "drv970AA09"
TIMEOUT = 3.0  # seconds per request, as identity.verify_device
OK, REFUSED, NO_COMMUNICATION = 0, 1, 2  # exit codes
# A gateway's own exceptions for a unit that does not answer.
GATEWAY_EXCEPTIONS = (0x0A, 0x0B)


class Stop(Exception):
    """End the program with a message; nothing further is written."""

    def __init__(self, message: str, code: int = REFUSED) -> None:
        super().__init__(message)
        self.code = code


# --------------------------------------------------------------------------
# What the program knows: the parameters of hej.luft's files
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Setting:
    """One parameter with a raw value, from a file or from the unit."""

    key: str
    row: Register
    raw: int


class Catalogue:
    """The keys of the vendor's files, their registers and value texts."""

    def __init__(self) -> None:
        self.rows = hr.ROWS
        self.groups = hr.key_groups(self.rows)
        paths = sorted(hr.PARAMETER_FILES.rglob("*.map"))
        files = [hr.parse_map(path.read_bytes()) for path in paths]
        # Any file serves as template: they differ in values and DATE only.
        self.template = files[-1]
        self.texts = hr.enum_texts(files)
        self.keys = {i.key: hr.resolve_key(i.key, self.rows) for i in files[-1].items}
        self.items = {self.keys[i.key].address: i for i in files[-1].items}

    def resolve(self, key: str) -> Register:
        """The register of a key; ParameterError unless it is a parameter.

        A key may be spelled differently, but it must name a register of the
        vendor's files: others (on/off, requests, counters) are no settings.
        """
        row = hr.resolve_key(key, self.rows)
        if row.address not in self.items:
            raise ParameterError(f"{key} names register {row.address}, no parameter")
        return row

    def group(self, row: Register) -> str | None:
        return self.groups.get(row.address)

    def value(self, row: Register, raw: int) -> str | int | float:
        """The value for a reader: an enum's text, a time, a scaled number."""
        item = self.items[row.address]
        if item.internal is not None:
            return hr.set_raw(item, row, raw, self.texts).usr
        if row.time:
            minutes, seconds = divmod(raw, 60)
            text = f"{minutes // 60}:{minutes % 60:02}"
            return f"{text}:{seconds:02}" if seconds else text
        return raw if row.factor == 1 else round(raw * row.factor, 4)

    def text(self, row: Register, raw: int) -> str:
        """``value`` for the screen; never of a password."""
        if self.group(row) == "password":
            return "(not shown)"
        if self.items[row.address].internal is not None:
            return f"{self.value(row, raw)} ({raw})"
        return f"{self.value(row, raw)} {row.unit or ''}".rstrip()


# --------------------------------------------------------------------------
# Modbus
# --------------------------------------------------------------------------
class NoAnswer(Exception):
    """The unit or the gateway did not answer."""


class Rejected(Exception):
    """The unit answered with a Modbus exception."""


class Link:
    """One connection to the unit: read a run of registers, write one register."""

    def __init__(self, host: str, port: int, unit: int) -> None:
        self.unit = unit
        # No retries inside pymodbus: the late answer to a repeated request
        # could be taken for the answer to the next one.
        self.client = ModbusTcpClient(host=host, port=port, timeout=TIMEOUT, retries=0)

    def close(self) -> None:
        self.client.close()

    def _call(self, name: str, **request: int) -> Any:
        try:
            reply = getattr(self.client, name)(device_id=self.unit, **request)
        except (ModbusException, OSError) as err:
            self.close()  # a late answer must not reach the next request
            raise NoAnswer(str(err)) from err
        code = getattr(reply, "exception_code", None)
        if reply is None or (reply.isError() and code in (None, *GATEWAY_EXCEPTIONS)):
            self.close()
            raise NoAnswer(str(reply))
        if reply.isError():
            raise Rejected(f"Modbus exception {code}")
        return reply

    def read(self, access: str, address: int, count: int) -> list[int]:
        """FC 04 for an input register, FC 03 otherwise; tried again once."""
        name = "read_input_registers" if access == "r" else "read_holding_registers"
        for last in (False, True):
            try:
                words = self._call(name, address=address, count=count).registers
                if len(words) == count:
                    return list(words)
                self.close()
                raise NoAnswer(f"{len(words)} of {count} registers")
            except NoAnswer:
                if last:
                    raise
        raise AssertionError("unreachable")

    def write(self, address: int, word: int) -> None:
        """FC 06, once: after no answer the register's value is not known."""
        self._call("write_register", address=address, value=word)


def build_blocks(rows: Iterable[Register]) -> list[list[Register]]:
    """Rows to read in one request each: contiguous, one function code.

    Unlike the integration's blocks they span no gap, so no register is read
    that was not asked for (a command, a password), and a two-word value is
    never split over two requests.
    """
    blocks: list[list[Register]] = []
    by_address = {row.address: row for row in rows}  # two keys may share one
    for _, row in sorted(by_address.items()):
        if blocks:
            first, before = blocks[-1][0], blocks[-1][-1]
            if (
                row.address == before.address + before.words
                and row.access == before.access
                and row.address + row.words - first.address <= hub_const.C_MAX_BLOCK
            ):
                blocks[-1].append(row)
                continue
        blocks.append([row])
    return blocks


def read_rows(
    link: Link, rows: Iterable[Register]
) -> tuple[dict[int, int], dict[int, str]]:
    """Raw values by address, and what the unit said of rows it rejects."""
    values: dict[int, int] = {}
    rejected: dict[int, str] = {}
    todo = build_blocks(rows)
    while todo:
        block = todo.pop(0)
        start = block[0].address
        count = sum(row.words for row in block)
        try:
            words = link.read(block[0].access, start, count)
        except Rejected as err:
            if len(block) == 1:
                rejected[start] = str(err)
            else:  # one bad register must not hide the others
                todo[:0] = [[row] for row in block]
            continue
        except NoAnswer as err:
            names = ", ".join(row.base_name for row in block)
            raise NoAnswer(f"no answer for register {start} ({names})") from err
        for row in block:
            at = row.address - start
            values[row.address] = hr.from_words(row, words[at : at + row.words])
    return values, rejected


def read_or_stop(link: Link, settings: dict[str, Register]) -> dict[int, int]:
    """Every register's value, or Stop naming the ones that could not be read."""
    try:
        values, rejected = read_rows(link, settings.values())
    except NoAnswer as err:
        raise Stop(f"{err}. Nothing was saved or written.", NO_COMMUNICATION) from err
    if rejected:
        lines = [
            f"  {key} (register {row.address}): {rejected[row.address]}"
            for key, row in settings.items()
            if row.address in rejected
        ]
        raise Stop(
            "The unit does not let these registers be read; nothing was saved or "
            "written:\n" + "\n".join(lines)
        )
    return values


# --------------------------------------------------------------------------
# The unit's identity
# --------------------------------------------------------------------------
def firmware_version(revision: str | None) -> str | None:
    """``V01.00.09.02`` is firmware 9.2 (UNIT_BEHAVIOUR.md); else as it stands."""
    revision = (revision or "").strip(" \0")
    if match := re.search(r"(\d+)\.(\d+)$", revision):
        return f"{int(match[1])}.{int(match[2])}"
    return revision or None


def check_device(args: argparse.Namespace) -> Any:
    """The identity of the HRDS+ at the address; Stop if it is none (ADR-0009)."""
    where = f"{args.host}:{args.port}, unit id {args.unit}"
    try:
        device = identity.verify_device(args.host, args.port, args.unit)
    except identity.WrongDevice as err:
        raise Stop(f"{where} is not an HRDS+: {err}") from err
    except (identity.CannotConnect, ModbusException, OSError) as err:
        raise Stop(f"No answer from {where}: {err}", NO_COMMUNICATION) from err
    name = " ".join(filter(None, (device.vendor, device.product_code)))
    firmware = firmware_version(device.revision) or "not known (gateway without FC 43)"
    print(f"Unit: {name or 'HRDS+'} at {where}, firmware {firmware}")
    return device


# --------------------------------------------------------------------------
# Backup
# --------------------------------------------------------------------------
def left_out(keys: Iterable[str], why: str) -> None:
    codes = [key.removeprefix("ky").split("_")[0] for key in keys]
    if codes:
        print(wrapped(f"Left out, {why}: {', '.join(codes)}"))


def wrapped(text: str, indent: str = "  ") -> str:
    return textwrap.fill(
        text,
        88,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


def map_path(path: pathlib.Path) -> pathlib.Path:
    """The ``.map`` next to a JSON; ``fw9.3`` has no suffix to replace."""
    if path.suffix.lower() == ".json":
        return path.with_suffix(".map")
    return path.with_name(f"{path.name}.map")


def check_targets(paths: list[pathlib.Path]) -> None:
    for path in paths:
        if path.exists() or path.is_symlink():
            raise Stop(f"{path} exists; a backup never overwrites a file.")
        if not path.parent.is_dir():
            raise Stop(f"{path.parent} is no folder.")


def write_new(path: pathlib.Path, data: bytes, private: bool) -> None:
    """Create the file; a private one only its owner can read (not on Windows)."""
    mode = 0o600 if private else 0o666  # the umask still applies
    try:
        with open(path, "xb", opener=lambda p, flags: os.open(p, flags, mode)) as file:
            try:
                file.write(data)
                file.flush()
            except OSError:
                path.unlink(missing_ok=True)  # no half a backup
                raise
    except OSError as err:
        raise Stop(f"Cannot write {path}: {err}") from err
    print(f"Saved {path}")


def must_be_private(cat: Catalogue, settings: list[Setting]) -> bool:
    """Whether a file with these settings holds a password."""
    return any(cat.group(setting.row) == "password" for setting in settings)


def render_json(
    cat: Catalogue,
    settings: list[Setting],
    device: Any,
    now: datetime,
) -> bytes:
    parameters = {}
    for setting in settings:
        row, raw = setting.row, setting.raw
        parameters[setting.key] = {
            "register": row.address,
            "raw": raw,
            "value": cat.value(row, raw),
            **({"unit": row.unit} if row.unit else {}),
        }
    content = {
        "format": FORMAT,
        "version": VERSION,
        "created": now.isoformat(timespec="seconds"),
        "device": {
            "vendor": device.vendor,
            "product": device.product_code,
            "firmware": firmware_version(device.revision),
        },
        "passwords_included": must_be_private(cat, settings),
        "parameters": parameters,
    }
    return (json.dumps(content, indent=2, ensure_ascii=False) + "\n").encode()


def render_map(cat: Catalogue, settings: list[Setting], now: datetime) -> bytes:
    """The settings as a vendor file; ParameterError if a value has no text."""
    # As in hej.luft's files: 2026_05_03_21_15_0, the seconds without a zero.
    date = f"{now:%Y_%m_%d_%H_%M}_{now.second}"
    header = re.sub(r"(?<=<DATE>)[^<]*", date, cat.template.header)
    items = {item.key: item for item in cat.template.items}
    problems, done = [], []
    for setting in settings:
        try:
            item = items[setting.key]
            done.append(hr.set_raw(item, setting.row, setting.raw, cat.texts))
        except ParameterError as err:
            problems.append(str(err))
    if problems:
        raise ParameterError("; ".join(problems))
    try:
        return hr.render_map(replace(cat.template, header=header, items=tuple(done)))
    except UnicodeEncodeError as err:
        raise ParameterError(f"a text does not fit the file's encoding: {err}") from err


def backup(args: argparse.Namespace, cat: Catalogue) -> int:
    now = datetime.now().astimezone()
    path = pathlib.Path(args.file) if args.file else None
    if path and path.suffix.lower() == ".map":
        raise Stop("FILE is the JSON file; --map adds a .map next to it.")
    if path:
        check_targets([path, map_path(path)] if args.map else [path])
    device = check_device(args)
    if path is None:
        firmware = firmware_version(device.revision)
        part = f"_fw{re.sub(r'[^0-9A-Za-z.-]+', '_', firmware)}" if firmware else ""
        path = pathlib.Path(f"HRDS{part}_{now:%Y-%m-%d}.json")
        check_targets([path, map_path(path)] if args.map else [path])

    skip = {"command"} if args.include_passwords else {"command", "password"}
    wanted = {k: row for k, row in cat.keys.items() if cat.group(row) not in skip}
    link = Link(args.host, args.port, args.unit)
    try:
        values = read_or_stop(link, wanted)
    finally:
        link.close()
    settings = [Setting(k, row, values[row.address]) for k, row in wanted.items()]
    for setting in settings:
        try:
            hr.check_raw(setting.row, setting.raw)
        except ParameterError as err:
            print(f"Warning: {err}. Saved as it is; restore will refuse it.")

    # Render both before the first is written.
    data = render_json(cat, settings, device, now)
    map_data, map_problem = None, None
    if args.map:
        try:
            map_data = render_map(cat, settings, now)
        except ParameterError as err:
            map_problem = str(err)
    private = must_be_private(cat, settings)
    write_new(path, data, private)
    if map_data is not None:
        write_new(map_path(path), map_data, private)
    if private:
        print("The backup holds the menu passwords in clear text: do not share it.")
    print(f"{len(settings)} of {len(cat.keys)} parameters saved.")
    report_left_out(cat, cat.keys, args, restoring=False)
    if map_problem:
        print(f"No .map file written: {map_problem}")
        return REFUSED
    return OK


def report_left_out(
    cat: Catalogue, keys: dict[str, Register], args: argparse.Namespace, restoring: bool
) -> None:
    """Say which keys of a file or of the unit are not handled, and why."""
    reasons = {"command": "commands, never saved or written"}
    if not args.include_passwords:
        reasons["password"] = "passwords (--include-passwords)"
    if restoring and not args.include_serial:
        reasons["serial"] = "serial settings (--include-serial)"
    for group, why in reasons.items():
        left_out([k for k, row in keys.items() if cat.group(row) == group], why)


# --------------------------------------------------------------------------
# Reading a file to restore
# --------------------------------------------------------------------------
@dataclass
class Source:
    """A file's parameters, before any check against the registers."""

    about: str  # what the file says of its origin, for the screen
    firmware: str | None
    raws: dict[str, int]
    problems: list[str] = field(default_factory=list)
    # What a hand-made file may add, for ``hrds_load.py``.
    model: str | None = None
    comment: str | None = None


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for key, value in pairs:
        if key in found:
            raise ParameterError(f"{key} is in the file twice")
        found[key] = value
    return found


def parse_json(data: bytes, cat: Catalogue) -> Source:
    try:
        content = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)
    except ParameterError:
        raise
    except (ValueError, RecursionError) as err:
        raise ParameterError(f"broken JSON: {err}") from err
    if not isinstance(content, dict) or content.get("format") != FORMAT:
        raise ParameterError(f'no parameter backup: "format" is not "{FORMAT}"')
    version = content.get("version")
    if not is_int(version) or version < 1:
        raise ParameterError('"version" is no positive whole number')
    if version > VERSION:
        raise ParameterError(
            f"version {version} is newer than this program knows ({VERSION})"
        )
    device = content.get("device", {})
    firmware = device.get("firmware") if isinstance(device, dict) else 0
    if not isinstance(firmware, str | None):
        raise ParameterError('"device" is no object with a firmware text or null')
    created = content.get("created")
    if not isinstance(created, str | None):
        raise ParameterError('"created" is no text')
    if not isinstance(content.get("passwords_included", False), bool):
        raise ParameterError('"passwords_included" is not true or false')
    parameters = content.get("parameters")
    if not isinstance(parameters, dict) or not parameters:
        raise ParameterError('"parameters" is no object with entries')

    about = f"backup of {created or 'unknown date'}, firmware {firmware or 'not given'}"
    source = Source(about, firmware or None, {})
    model, comment = device.get("model"), content.get("comment")
    source.model = model if isinstance(model, str) else None
    source.comment = comment if isinstance(comment, str) else None
    for key, entry in parameters.items():
        # Never the value in a message: it may be a password.
        if not isinstance(entry, dict) or not is_int(entry.get("raw")):
            source.problems.append(f'{key}: "raw" is no whole number')
            continue
        source.raws[key] = entry["raw"]
        if not is_int(entry.get("register")):
            source.problems.append(f'{key}: "register" is no whole number')
            continue
        try:
            address = cat.resolve(key).address
        except ParameterError:
            continue  # reported by ``check_settings``
        if entry["register"] != address:
            source.problems.append(
                f"{key}: the file names register {entry['register']}, it is {address}"
            )
    return source


def parse_map(data: bytes, cat: Catalogue) -> Source:
    file = hr.parse_map(data)
    driver, model, date = (
        found[1].strip() if (found := re.search(pattern, file.header, re.S)) else ""
        for pattern in (
            r"<DRIVER[^>]*>(.*?)</DRIVER>",
            r"<MODEL>(.*?)</MODEL>",
            r"<DATE>(.*?)</DATE>",
        )
    )
    driver = driver.split("\\")[-1]
    if driver != DRIVER:
        raise ParameterError(f"it is for driver {driver or 'unknown'}, not {DRIVER}")
    source = Source(f"driver {driver}, model {model}, date {date}", None, {})
    for item in file.items:
        try:
            if cat.group(cat.resolve(item.key)) == "command":
                source.raws[item.key] = 0  # skipped, so its value is of no interest
            else:
                source.raws[item.key] = hr.item_raw(item)
        except ParameterError as err:
            source.problems.append(str(err))
    return source


def load_source(path: pathlib.Path, cat: Catalogue, allow_map: bool = True) -> Source:
    """Read a file; its content, not its name, says which format it has."""
    try:
        data = path.read_bytes()
    except OSError as err:
        raise Stop(f"Cannot read {path}: {err}") from err
    start = data.removeprefix(b"\xef\xbb\xbf").lstrip()[:1]
    try:
        if start == b"{":
            return parse_json(data, cat)
        if start == b"<" and not allow_map:
            raise Stop(f"{path} is a .map file; load it with hrds_parameters.py.")
        if start == b"<":
            return parse_map(data, cat)
    except ParameterError as err:
        raise Stop(f"{path} is refused, nothing was written: {err}") from err
    raise Stop(f"{path} is neither a JSON backup nor a .map file.")


def check_settings(
    source: Source, cat: Catalogue, args: argparse.Namespace
) -> tuple[list[Setting], list[Setting], dict[str, Register]]:
    """Settings to write, read-only ones to compare, and every key of the file.

    Problems go to ``source.problems``. The serial settings come last.
    """
    skip = {"command"}
    if not args.include_passwords:
        skip.add("password")
    if not args.include_serial:
        skip.add("serial")
    keys: dict[str, Register] = {}
    chosen: dict[int, Setting] = {}
    for key, raw in source.raws.items():
        try:
            row = keys[key] = cat.resolve(key)
            if cat.group(row) in skip:
                continue
            if row.writable:
                hr.check_raw(row, raw)
        except ParameterError as err:
            text = str(err)
            source.problems.append(text if key in text else f"{key}: {text}")
            continue
        other = chosen.setdefault(row.address, Setting(key, row, raw))
        if other.raw != raw:
            source.problems.append(
                f"{other.key} and {key} are both register {row.address}, "
                "but their values differ"
            )
        elif other.key == f"{key}_custom":  # show the plain key, not its alias
            chosen[row.address] = Setting(key, row, raw)
    settings = list(chosen.values())
    writable = [s for s in settings if s.row.writable]
    writable.sort(key=lambda s: cat.group(s.row) == "serial")  # stable
    return writable, [s for s in settings if not s.row.writable], keys


# --------------------------------------------------------------------------
# Restore
# --------------------------------------------------------------------------
def print_differences(
    cat: Catalogue, changes: list[Setting], held: dict[int, int]
) -> None:
    table = [("Parameter", "Register", "On the unit", "In the file")]
    for s in changes:
        texts = (cat.text(s.row, held[s.row.address]), cat.text(s.row, s.raw))
        if cat.group(s.row) == "password":
            texts = ("(not shown)", "changes")
        table.append((s.key, str(s.row.address), *texts))
    widths = [max(len(line[i]) for line in table) for i in range(3)]
    for line in table:
        cells = [cell.ljust(width) for cell, width in zip(line, widths)]
        print("  ".join([*cells, line[3]]))


def confirmed(question: str) -> bool:
    """Only a typed yes counts; no terminal or no input is a no."""
    if sys.stdin is None or not sys.stdin.isatty():
        print(f"{question} no (no terminal to answer; --yes answers for a script)")
        return False
    try:
        return input(f"{question} ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def firmware_question(path: str, unit: str | None, file: str | None) -> str:
    runs = (
        f"The unit runs firmware {unit}" if unit else "The unit's firmware is unknown"
    )
    if file is None:
        origin = "the file does not say which firmware it is from"
    elif file == unit:
        origin = f"the file is from the same firmware {file}"
    else:
        origin = f"the file is from firmware {file}"
    return f"{runs}, {origin}.\nDo the values in {path} fit this firmware? [y/N]"


def word_writes(row: Register, old: int, new: int) -> list[tuple[int, int]]:
    """(address, word) for every word that differs, in the order to write them.

    Between the two writes of a 32-bit value the unit holds a mix. A high word
    that shrinks goes first, so that the mix is never above both values, which
    the unit could refuse (a time after 24 h).
    """
    before, after = hr.to_words(row, old), hr.to_words(row, new)
    writes = [
        (row.address + i, word) for i, word in enumerate(after) if word != before[i]
    ]
    return writes[::-1] if after[-1] < before[-1] else writes


PENDING, WRITTEN = "not written", "written"
NOT_KNOWN = "not known: no answer to the write"
NOT_VERIFIED = "written, but not verified"


class Restore:
    """Writes the changes and keeps the state of each, by key."""

    def __init__(
        self, link: Link, cat: Catalogue, changes: list[Setting], held: dict[int, int]
    ) -> None:
        self.link, self.cat, self.held = link, cat, dict(held)
        self.serial = [s for s in changes if cat.group(s.row) == "serial"]
        self.normal = [s for s in changes if s not in self.serial]
        self.state = {s.key: PENDING for s in changes}
        self.stopped: str | None = None  # why the run ended early
        self.serial_lost = False  # no answer once a serial setting was written

    def run(self) -> None:
        try:
            self._write_normal()
            self._write_serial()
        except NoAnswer as err:
            self.stopped = f"the connection was lost ({err})"
        except KeyboardInterrupt:
            self.stopped = "interrupted"

    def _write(self, setting: Setting) -> str | None:
        """Write the words that differ; the unit's exception if it refuses."""
        old = self.held[setting.row.address]
        self.state[setting.key] = NOT_KNOWN
        try:
            for address, word in word_writes(setting.row, old, setting.raw):
                self.link.write(address, word)
        except Rejected as err:
            self.state[setting.key] = f"refused ({err})"
            return self.state[setting.key]
        self.state[setting.key] = NOT_VERIFIED
        return None

    def _verify(self, setting: Setting, refusal: str | None) -> None:
        """Read the register back and note what became of the write."""
        row = setting.row
        try:
            words = self.link.read(row.access, row.address, row.words)
        except Rejected as err:
            self.state[setting.key] = f"{refusal or 'written'}, not readable ({err})"
            return
        raw = self.held[row.address] = hr.from_words(row, words)
        if raw == setting.raw:
            self.state[setting.key] = WRITTEN
            return
        holds = self.cat.text(row, raw)
        self.state[setting.key] = f"{refusal or 'not taken over'}, unit holds {holds}"

    def _write_normal(self) -> None:
        # Settings limit each other (PU01 stays between PH29 and PH30), and one
        # may be written before its new limit. So check all once more at the
        # end and write what does not hold the file's value a second time.
        todo = self.normal
        for again in (False, True):
            if again and todo:
                values, _ = read_rows(self.link, (s.row for s in self.normal))
                self.held.update(values)
                todo = [s for s in todo if values.get(s.row.address) != s.raw]
                for s in self.normal:
                    if values.get(s.row.address) == s.raw:
                        self.state[s.key] = WRITTEN
            for setting in todo:
                self._verify(setting, self._write(setting))

    def _write_serial(self) -> None:
        """All writes before the first read-back: the link may be gone by then."""
        refusals: dict[str, str | None] = {}
        try:
            for setting in self.serial:
                refusals[setting.key] = self._write(setting)
            for setting in self.serial:
                self._verify(setting, refusals[setting.key])
        except NoAnswer:
            self.serial_lost = True

    def report(self) -> int:
        """Print the outcome; the exit code."""
        by_state: dict[str, list[str]] = {}
        for key, state in self.state.items():
            by_state.setdefault(state, []).append(key)
        written = by_state.pop(WRITTEN, [])
        print(f"{len(written)} of {len(self.state)} parameters written and read back.")
        if self.stopped:
            print(f"Stopped: {self.stopped}.")
            if written:
                print(wrapped(f"Written: {', '.join(written)}"))
        for state, keys in by_state.items():
            print(wrapped(f"{state[0].upper()}{state[1:]}: {', '.join(keys)}"))
        if self.serial_lost:
            print(
                wrapped(
                    "No answer after writing serial settings, which is expected once "
                    "the unit uses them: they could not be verified. Set the gateway "
                    "(and --unit) to them, power-cycle the unit and compare again "
                    "with restore --include-serial, without --apply.",
                    "",
                )
            )
        elif by_state:
            print("Run the same command again to write only what still differs.")
        if self.stopped and self.stopped != "interrupted":
            return NO_COMMUNICATION
        return REFUSED if by_state else OK


def restore(args: argparse.Namespace, cat: Catalogue) -> int:
    source = load_source(pathlib.Path(args.file), cat)
    settings, read_only, keys = check_settings(source, cat, args)
    if source.problems:
        raise Stop(
            f"{args.file} is refused, nothing was written:\n"
            + "\n".join(f"  {problem}" for problem in source.problems)
            + "\nAn entry removed from a JSON file is not written."
        )
    print(f"File: {args.file}, {source.about}")
    device = check_device(args)
    report_left_out(cat, keys, args, restoring=True)
    return compare_and_write(args, cat, source, device, settings, read_only)


def compare_and_write(
    args: argparse.Namespace,
    cat: Catalogue,
    source: Source,
    device: Any,
    settings: list[Setting],
    read_only: Iterable[Setting] = (),
    before_write: Callable[[list[Setting], dict[int, int]], None] | None = None,
) -> int:
    """Show what differs; with ``--apply`` and a yes, write it.

    ``before_write`` gets the changes and the unit's values just before the first
    write; a Stop from it means that nothing is written.
    """
    link = Link(args.host, args.port, args.unit)
    try:
        held = read_or_stop(link, {s.key: s.row for s in [*settings, *read_only]})
        for s in read_only:
            if held[s.row.address] != s.raw:
                print(
                    f"Read-only, not written: {s.key} (register {s.row.address}), "
                    f"unit {cat.text(s.row, held[s.row.address])}, "
                    f"file {cat.text(s.row, s.raw)}"
                )
        changes = [s for s in settings if held[s.row.address] != s.raw]
        if not changes:
            print(
                f"Nothing to write: all {len(settings)} writable registers are as in "
                "the file."
            )
            return OK
        print(f"\n{len(changes)} of {len(settings)} writable registers differ:")
        print_differences(cat, changes, held)
        print()
        if not args.apply:
            print(
                "Dry run, nothing was written. Add --apply to write the file's values."
            )
            return OK
        # A gateway may drop a connection that is idle while the owner reads.
        link.close()
        question = firmware_question(
            args.file, firmware_version(device.revision), source.firmware
        )
        if args.yes:
            print(f"{question} yes (--yes)")
        elif not confirmed(question):
            print("Not confirmed, nothing was written.")
            return REFUSED
        if before_write:
            before_write(changes, held)
        job = Restore(link, cat, changes, held)
        job.run()
        return job.report()
    finally:
        link.close()


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------
class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Any:
        """Exit 1: argparse's own 2 means "no communication" here."""
        self.print_usage(sys.stderr)
        self.exit(REFUSED, f"{self.prog}: error: {message}\n")


def _common(default: bool) -> argparse.ArgumentParser:
    """Options allowed before and after the command; only one side sets defaults."""
    parser = argparse.ArgumentParser(add_help=False)

    def option(name: str, value: Any, text: str, **more: Any) -> None:
        shown = value if default else argparse.SUPPRESS
        parser.add_argument(name, default=shown, help=text, **more)

    port, unit = const.DEFAULT_PORT, const.DEFAULT_HOSTID
    option("--port", port, f"Modbus TCP port (default: {port})", type=int)
    option("--unit", unit, f"Modbus unit id (default: {unit})", type=int)
    option(
        "--include-passwords",
        False,
        "also save or restore the menu passwords",
        action="store_true",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    examples = (__doc__ or "").partition("Examples:\n")[2].partition("\n\n")[0]
    parser = _Parser(
        description="Back up and restore the parameters of an HRDS+ over Modbus TCP.",
        epilog=f"examples:\n{examples}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        parents=[_common(True)],
    )
    parser.add_argument("host", help="IP/hostname of the Modbus TCP gateway")
    commands = parser.add_subparsers(dest="command", required=True)

    save = commands.add_parser(
        "backup", parents=[_common(False)], help="save the parameters as JSON"
    )
    save.add_argument(
        "file",
        nargs="?",
        metavar="FILE.json",
        help="new file (default: HRDS_fw<firmware>_<date>.json)",
    )
    save.add_argument(
        "--map", action="store_true", help="also write a .map file next to it"
    )
    save.set_defaults(run=backup)

    load = commands.add_parser(
        "restore",
        parents=[_common(False)],
        help="compare a file with the unit; write it with --apply",
    )
    load.add_argument("file", metavar="FILE", help="JSON backup or .map file")
    load.add_argument(
        "--apply", action="store_true", help="write what differs (default: dry run)"
    )
    load.add_argument(
        "--include-serial",
        action="store_true",
        help="also write the Modbus address, baud rate, parity and stop bits, last",
    )
    load.add_argument(
        "--yes",
        action="store_true",
        help="answer yes: the values fit the unit's firmware",
    )
    load.set_defaults(run=restore)
    if not (sys.argv[1:] if argv is None else argv):
        parser.print_help()
        parser.exit(REFUSED)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    return execute(parse_args(argv))


def execute(args: argparse.Namespace) -> int:
    """Run the chosen command; the exit code."""
    try:
        return args.run(args, Catalogue())
    except Stop as stop:
        print(stop, file=sys.stderr)
        return stop.code
    except KeyboardInterrupt:
        print("\nInterrupted, nothing was written.", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
