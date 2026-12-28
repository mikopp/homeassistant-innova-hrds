#!/usr/bin/env python3
"""Set a few configuration parameters of an HRDS+ over a Modbus TCP gateway.

Reads the parameters to change from a JSON file in the format of
``hrds_parameters.py``, for example a list of values from hej.luft, and prints
what differs on the unit. It writes only with ``--apply``, and only after you
confirmed that the values fit. Before the first write it saves the old values as
``HRDS_undo_<date>_<time>.json`` in the current folder.

It accepts only plain configuration parameters (ADR-0041). A file is refused as
a whole if it holds anything else: commands, passwords, serial settings,
setpoints, schedules, enables, season selection, input/output allocation. It is
also refused if it is not for the unit's firmware.

Requirements:  pip install 'pymodbus>=3.13.1'

Examples:
    python3 scripts/hrds_load.py 192.168.1.50 values.json
    python3 scripts/hrds_load.py 192.168.1.50 values.json --apply
    python3 scripts/hrds_load.py 192.168.1.50 values.json --port 8899 --unit 1

Exit code: 0 = done (also a dry run that found differences), 1 = refused, or
finished with problems (listed), 2 = no communication with the unit.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from datetime import datetime

sys.path.append(str(pathlib.Path(__file__).resolve().parent))

import hrds_parameters as base  # noqa: E402
import hrds_registers as hr  # noqa: E402


def not_allowed(source: base.Source, cat: base.Catalogue) -> list[str]:
    """What the file must not hold; an unknown key is ``check_settings``' to say."""
    problems = []
    for key, raw in source.raws.items():
        try:
            row = cat.resolve(key)
        except hr.ParameterError:
            continue
        if not hr.loadable(row):
            problems.append(f"{key} (register {row.address}) may not be loaded")
            continue
        low, high = base.const.VENDOR_LIMITS.get(row.code, (None, None))
        if low is not None and not low <= round(raw * row.factor, 4) <= high:
            problems.append(
                f"{key}: {cat.text(row, raw)} is outside the vendor's limits, "
                f"{low} to {high} {row.unit}"
            )
    return problems


def printable(text: str) -> str:
    """One line of a text from the file, without control characters."""
    return "".join(c for c in " ".join(text.split()) if c.isprintable())


def load(args: argparse.Namespace, cat: base.Catalogue) -> int:
    source = base.load_source(pathlib.Path(args.file), cat, allow_map=False)
    source.problems += not_allowed(source, cat)
    settings, _, _ = base.check_settings(source, cat, args)
    if source.firmware is None:
        source.problems.append('"device" names no "firmware" the values are for')
    if source.problems:
        raise base.Stop(
            f"{args.file} is refused, nothing was written:\n"
            + "\n".join(f"  {problem}" for problem in source.problems)
        )
    origin = [source.model, f"firmware {source.firmware}"]
    print(f"File: {args.file}, for {printable(', '.join(filter(None, origin)))}")
    if source.comment:
        print(base.wrapped(f"  {printable(source.comment)}"))
    device = base.check_device(args)
    firmware = base.firmware_version(device.revision)
    if firmware and firmware != source.firmware:
        raise base.Stop(
            f"{args.file} is for firmware {source.firmware}, the unit runs "
            f"{firmware}. Nothing was written."
        )

    def save_undo(changes: list[base.Setting], held: dict[int, int]) -> None:
        now = datetime.now().astimezone()
        old = [base.Setting(s.key, s.row, held[s.row.address]) for s in changes]
        path = pathlib.Path(f"HRDS_undo_{now:%Y-%m-%d_%H%M%S}.json")
        base.write_new(path, base.render_json(cat, old, device, now), False)
        link = f"{args.host} --port {args.port} --unit {args.unit}"
        print(
            "To undo:\n  python3 scripts/hrds_parameters.py "
            f"{link} restore {path} --apply"
        )

    return base.compare_and_write(
        args, cat, source, device, settings, before_write=save_undo
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    examples = (__doc__ or "").partition("Examples:\n")[2].partition("\n\n")[0]
    parser = base._Parser(
        description="Set a few configuration parameters of an HRDS+ over Modbus TCP.",
        epilog=f"examples:\n{examples}",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    port, unit = base.const.DEFAULT_PORT, base.const.DEFAULT_HOSTID
    parser.add_argument("host", help="IP/hostname of the Modbus TCP gateway")
    parser.add_argument("file", metavar="FILE.json", help="the parameters to set")
    parser.add_argument(
        "--apply", action="store_true", help="write what differs (default: dry run)"
    )
    parser.add_argument(
        "--yes", action="store_true", help="answer yes: the values fit the unit"
    )
    parser.add_argument(
        "--port", type=int, default=port, help=f"Modbus TCP port (default: {port})"
    )
    parser.add_argument(
        "--unit", type=int, default=unit, help=f"Modbus unit id (default: {unit})"
    )
    parser.set_defaults(run=load, include_passwords=False, include_serial=False)
    if not (sys.argv[1:] if argv is None else argv):
        parser.print_help()
        parser.exit(base.REFUSED)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    return base.execute(parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
