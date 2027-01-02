"""Wiring / consistency checks that do not need Home Assistant installed.

Home Assistant is a heavy dependency and this repo has no test harness, so this
script stubs just enough of the HA API to import ``const.py``, then asserts the
things that have actually broken before:

* every ``ENTITIES_DICT`` entry is classified into a typed dict - an
  unclassified entry silently produces no entity at all
* every ``Platform`` in ``PLATFORMS`` has a matching module - ``select`` was
  declared for a while with no ``select.py``, so that entity was never created
* every entity key has an ``en`` and ``de`` translation
* every place that names a register agrees with
  ``doc/references/MODBUS_REGISTERS.md`` (ADR-0040): address, code, access,
  scale, range, enum values, installer names and sections, the entity
  reference, the address map and every link and code/address pair in the
  documents and in code comments
* no input-register block spans a holding-register address, because reading a
  holding register with FC 04 can fail the entire block
* every key of hej.luft's parameter files names one register, with a
  value it allows (``scripts/hrds_registers.py``, ADR-0039)
* the code map in ``CLAUDE.md`` lists every module of the integration, and each
  name it gives is defined in that module: agents pick the file to open by it

Run with:  python3 tests/wiring_check.py
           python3 tests/wiring_check.py --registers   # only the registers
"""

from __future__ import annotations

import argparse
import ast
import enum
import html
import importlib.util
import json
import pathlib
import re
import struct
import subprocess
import sys
import types
from dataclasses import dataclass

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import register_doc  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components/innova_hrds"

sys.path.append(str(ROOT / "scripts"))
import hrds_registers  # noqa: E402


# --------------------------------------------------------------------------
# Minimal Home Assistant stubs
# --------------------------------------------------------------------------
class EntityCategory:
    CONFIG = "config"
    DIAGNOSTIC = "diagnostic"


@dataclass
class EntityDescription:
    """Stand-in for HA's description base.

    Real HA uses ``metaclass=FrozenOrThawed``, which is what allows the
    integration's plain ``@dataclass`` subclasses. A plain dataclass here has
    the same effect for our purposes.
    """

    key: str = ""
    name: str | None = None
    translation_key: str | None = None
    device_class: object = None
    entity_category: object = None
    entity_registry_enabled_default: bool = True


@dataclass
class SensorEntityDescription(EntityDescription):
    native_unit_of_measurement: str | None = None
    state_class: object = None
    options: list | None = None


@dataclass
class BinarySensorEntityDescription(EntityDescription):
    pass


@dataclass
class SelectEntityDescription(EntityDescription):
    options: list | None = None


@dataclass
class NumberEntityDescription(EntityDescription):
    native_min_value: float | None = None
    native_max_value: float | None = None
    native_step: float | None = None
    native_unit_of_measurement: str | None = None
    mode: object = None


@dataclass
class ClimateEntityDescription(EntityDescription):
    pass


@dataclass
class ButtonEntityDescription(EntityDescription):
    pass


class ClimateEntityFeature(enum.IntFlag):
    TARGET_TEMPERATURE = 1
    TARGET_HUMIDITY = 2
    FAN_MODE = 4
    TURN_ON = 8
    TURN_OFF = 16


class NumberMode(enum.StrEnum):
    BOX = "box"
    SLIDER = "slider"
    AUTO = "auto"


class SensorDeviceClass(enum.StrEnum):
    HUMIDITY = "humidity"
    TEMPERATURE = "temperature"
    AQI = "aqi"
    ENUM = "enum"
    VOLUME_FLOW_RATE = "volume_flow_rate"
    TIMESTAMP = "timestamp"


class SensorStateClass(enum.StrEnum):
    MEASUREMENT = "measurement"


class Platform(enum.StrEnum):
    SENSOR = "sensor"
    BINARY_SENSOR = "binary_sensor"
    SWITCH = "switch"
    NUMBER = "number"
    SELECT = "select"
    CLIMATE = "climate"


class UnitOfTemperature(enum.StrEnum):
    CELSIUS = "°C"


class UnitOfVolumeFlowRate(enum.StrEnum):
    CUBIC_METERS_PER_HOUR = "m³/h"


class _DataType(enum.Enum):
    INT16 = "i"
    UINT16 = "H"


def _stub(name: str, is_package: bool = False, **attrs: object) -> types.ModuleType:
    module = types.ModuleType(name)
    if is_package:
        module.__path__ = []  # type: ignore[attr-defined]
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def install_stubs() -> None:
    """Register fake ``homeassistant`` / ``pymodbus`` modules in sys.modules."""
    _stub("homeassistant", is_package=True)
    _stub("homeassistant.components", is_package=True)
    _stub(
        "homeassistant.components.binary_sensor",
        BinarySensorDeviceClass=types.SimpleNamespace(
            PROBLEM="problem", RUNNING="running"
        ),
        BinarySensorEntityDescription=BinarySensorEntityDescription,
    )
    _stub(
        "homeassistant.components.button",
        ButtonEntityDescription=ButtonEntityDescription,
    )
    _stub(
        "homeassistant.components.climate",
        ClimateEntityDescription=ClimateEntityDescription,
        ClimateEntityFeature=ClimateEntityFeature,
    )
    _stub(
        "homeassistant.components.number",
        NumberEntityDescription=NumberEntityDescription,
        NumberMode=NumberMode,
    )
    _stub(
        "homeassistant.components.select",
        SelectEntityDescription=SelectEntityDescription,
    )
    _stub(
        "homeassistant.components.sensor",
        SensorEntityDescription=SensorEntityDescription,
        SensorDeviceClass=SensorDeviceClass,
        SensorStateClass=SensorStateClass,
    )
    _stub(
        "homeassistant.const",
        Platform=Platform,
        EntityCategory=EntityCategory,
        UnitOfTemperature=UnitOfTemperature,
        UnitOfVolumeFlowRate=UnitOfVolumeFlowRate,
    )
    _stub("pymodbus", is_package=True)
    _stub(
        "pymodbus.client",
        ModbusTcpClient=type("ModbusTcpClient", (), {"DATATYPE": _DataType}),
    )


def load_const() -> types.ModuleType:
    """Load const.py directly.

    Importing it as a package member would execute ``innova_hrds/__init__.py``,
    which needs far more of Home Assistant than is stubbed here.
    """
    # An empty package stand-in lets const.py's relative imports (e.g.
    # installer_params) resolve without running the real __init__.py.
    package = types.ModuleType("innova_hrds")
    package.__path__ = [str(COMP)]
    sys.modules.setdefault("innova_hrds", package)
    spec = importlib.util.spec_from_file_location(
        "innova_hrds.const", COMP / "const.py"
    )
    module = importlib.util.module_from_spec(spec)
    # const.py does sys.modules[__name__] at import time.
    sys.modules["innova_hrds.const"] = module
    spec.loader.exec_module(module)
    return module


def load_hub_const() -> types.ModuleType:
    """Load hub_const.py; call load_const() first, as it imports from const.py."""
    return importlib.import_module("innova_hrds.hub_const")


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------
FAILURES: list[str] = []

TYPED_DICT_PLATFORM = {
    "SENSOR_TYPES": "sensor",
    "BINARYSENSOR_TYPES": "binary_sensor",
    "BINARY_TYPES": "switch",
    "SELECT_TYPES": "select",
    "NUMBER_TYPES": "number",
    "BUTTON_TYPES": "button",
}


def translations(lang: str) -> dict:
    return json.loads((COMP / f"translations/{lang}.json").read_text("utf-8"))


def check(condition: bool, message: str) -> None:
    print(("  ok   " if condition else "  FAIL ") + message)
    if not condition:
        FAILURES.append(message)


REFERENCE_PLATFORMS = {
    **TYPED_DICT_PLATFORM,
    "CLIMATE_TYPES": "climate",
    "OPERATION_TYPES": "switch",
    "SETTING_SWITCH_TYPES": "switch",
    "SETTING_NUMBER_TYPES": "number",
}
# The reference follows Home Assistant's "Supported functionality" pattern
# (ADR-0047): `## <device>`, `### <platform>` or `### Diagnostic`, then
# `- **<English name>**: <description>` with indented `**Available for**` /
# `**Options**` / `**Remarks**` items. A configuration entity says
# "Configuration entity" in its remarks; the diagnostic ones are the sensors
# under `### Diagnostic`.
REFERENCE_DEVICES = {
    "HRDS+": "main",
    "HRDS+ setup": "setup",
    "HRDS+ installer": "installer",
}
REFERENCE_PLATFORM_HEADINGS = {
    "Binary sensors": "binary_sensor",
    "Buttons": "button",
    "Climate": "climate",
    "Numbers": "number",
    "Selects": "select",
    "Sensors": "sensor",
    "Switches": "switch",
}
ENTITY_ITEM = re.compile(r"^- \*\*(.+?)\*\*(?::|\s*$)")
CATEGORY_REMARK = {"Configuration entity": "config"}
DIAGNOSTIC_HEADING = "Diagnostic"


def reference_entities(text: str) -> list[tuple[str, str, str, str | None]]:
    """(device, platform, name, category) for each entity item in the reference."""
    found: list[list] = []
    device = platform = None
    diagnostic = False
    for line in text.splitlines():
        heading = re.match(r"(#{2,3}) (.+)", line)
        if heading:
            title = heading.group(2).strip()
            if len(heading.group(1)) == 2:
                device, platform, diagnostic = REFERENCE_DEVICES.get(title), None, False
            else:
                diagnostic = title == DIAGNOSTIC_HEADING
                platform = (
                    "sensor" if diagnostic else REFERENCE_PLATFORM_HEADINGS.get(title)
                )
            continue
        item = ENTITY_ITEM.match(line)
        if item and device and platform:
            found.append(
                [device, platform, item.group(1), "diagnostic" if diagnostic else None]
            )
        elif found and line.lstrip().startswith("- **Remarks**"):
            for phrase, category in CATEGORY_REMARK.items():
                if phrase in line:
                    found[-1][3] = category
    return [tuple(f) for f in found]


def check_entity_reference(const) -> None:
    """doc/entity-reference.md lists every entity once, by name, device and platform."""
    names = json.loads((COMP / "translations/en.json").read_text("utf-8"))["entity"]
    expected: dict[tuple[str, str], tuple[str, str | None]] = {}
    for dict_name, platform in REFERENCE_PLATFORMS.items():
        for key in getattr(const, dict_name):
            if key in const.INSTALLER_KEYS:
                continue  # parameters are generated; MODBUS_REGISTERS.md sections 6 to 8
            if key in const.INSTALLER_DEVICE_EXTRA_KEYS:
                device = "installer"
            elif key in const.SETUP_KEYS:
                device = "setup"
            else:
                device = "main"
            name = names.get(platform, {}).get(key, {}).get("name")
            check(bool(name), f"{platform}.{key} has an English name")
            expected[(platform, name or key)] = (device, const.entity_category_for(key))
    path = ROOT / "doc/entity-reference.md"
    check(path.exists(), "doc/entity-reference.md exists")
    if not path.exists():
        return
    listed = reference_entities(path.read_text(encoding="utf-8"))
    seen: dict[tuple[str, str], list[tuple[str, str | None]]] = {}
    for device, platform, name, category in listed:
        seen.setdefault((platform, name), []).append((device, category))
    missing = sorted(f"{p}: {n}" for p, n in set(expected) - set(seen))
    check(not missing, f"every entity is in the entity reference (missing: {missing})")
    unknown = sorted(f"{p}: {n}" for p, n in set(seen) - set(expected))
    check(not unknown, f"the entity reference lists no unknown entity ({unknown})")
    twice = sorted(f"{p}: {n}" for (p, n), where in seen.items() if len(where) > 1)
    check(not twice, f"each entity is listed once (listed twice: {twice})")
    misplaced = sorted(
        f"{p}: {n} is listed as {seen[(p, n)][0]}, expected {want}"
        for (p, n), want in expected.items()
        if (p, n) in seen and seen[(p, n)][0] != want
    )
    check(
        not misplaced,
        f"each entity sits on its device with its category remark ({misplaced})",
    )
    check_entity_links([n for _, n in expected])
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    restated = re.findall(
        r"^- \*\*[^*]+\*\*:.*\n\s+- \*\*(?:Available for|Remarks)\*\*", readme, re.M
    )
    check(
        not restated,
        f"the README links the entity reference, not copies it ({len(restated)} items)",
    )


VENDOR_POST_LINK = re.compile(
    r"^\[(V#\d+)\]: (https://www\.energiesparhaus\.at/[^\s#]+/\d+_\d+#\d+)$", re.M
)


def vendor_post_problems(text: str) -> list[str]:
    """Vendor post tags of a page that do not link to the post."""
    linked = {tag for tag, _ in VENDOR_POST_LINK.findall(text)}
    body = re.sub(r"^\[V#\d+\]: .*$", "", text, flags=re.M)
    used = set(re.findall(r"\[(V#\d+)\]", body))
    return [
        *(
            f"{tag} is not in brackets"
            for tag in re.findall(r"(?<![\[`\w])V#\d+", body)
        ),
        *(f"{tag} is not [V#<post>]" for tag in re.findall(r"\bV\d+#\d+", body)),
        *(f"{tag} has no link to the post" for tag in sorted(used - linked)),
        *(f"{tag} is linked but not cited" for tag in sorted(linked - used)),
    ]


def check_vendor_posts() -> None:
    """Forum posts by the vendor are linked and listed in the post table (ADR-0027)."""
    print("== vendor posts are linked ==")
    evidence = (ROOT / "doc/references/UNIT_EVIDENCE.md").read_text("utf-8")
    listed = set(
        re.findall(r"^\| \[(V#\d+)\] \| [^|]*\d{4}-\d\d-\d\d[^|]*\|", evidence, re.M)
    )
    targets: dict[str, str] = {}
    for path in sorted(
        [*ROOT.glob("doc/**/*.md"), *ROOT.glob("plans/*.md"), *ROOT.glob("README*.md")]
    ):
        text = path.read_text("utf-8")
        if "adr" in path.relative_to(ROOT).parts or not re.search(r"\bV\d*#\d", text):
            continue
        problems = vendor_post_problems(text)
        for tag, url in VENDOR_POST_LINK.findall(text):
            if tag not in listed:
                problems.append(f"{tag} has no dated row in UNIT_EVIDENCE.md §5")
            if targets.setdefault(tag, url) != url:
                problems.append(f"{tag} stands for two posts")
        check(
            not problems,
            f"{path.relative_to(ROOT)}: vendor posts {problems or 'linked'}",
        )


def unit_page_problems(behaviour: str, evidence: str) -> list[str]:
    """Test tags without a row, and test rows without a unit (ADR-0043)."""
    units = set(re.findall(r"^\| \*\*(U\d+)\*\* \|", evidence, re.M))
    rows = dict(
        re.findall(
            r'^\| <a id="t\d+"></a>(T\d+) \| [^|]*\| ([^|]*?) \|', evidence, re.M
        )
    )
    cited = set(re.findall(r"\bT\d+\b", behaviour))
    return [
        *(
            f"{tag} has no row in UNIT_EVIDENCE.md §2"
            for tag in sorted(cited - {*rows})
        ),
        *(f"{tag} names no tested unit" for tag, u in rows.items() if u not in units),
    ]


def heading_anchors(text: str) -> set[str]:
    """Anchors of a page: GitHub's for its headings, and the explicit ones."""
    titles = re.findall(r"^#{1,6} (.+)$", text, re.M)
    return {
        *(re.sub(r"[^\w\- ]", "", t.lower()).strip().replace(" ", "-") for t in titles),
        *re.findall(r'<a id="([^"]+)"', text),
    }


def check_unit_pages() -> None:
    """The behaviour page, its evidence and its diagrams belong together (ADR-0043)."""
    print("== unit tests and diagrams are linked ==")
    folder = ROOT / "doc/references"
    pages = {
        name: (folder / name).read_text("utf-8")
        for name in ("UNIT_BEHAVIOUR.md", "UNIT_EVIDENCE.md")
    }
    problems = unit_page_problems(*pages.values())
    check(not problems, f"tests have a row with a unit {problems or ''}")

    anchors = {name: heading_anchors(text) for name, text in pages.items()}
    dead = []
    for path in [
        *ROOT.glob("doc/**/*.md"),
        *ROOT.glob("plans/*.md"),
        *ROOT.glob("*.md"),
    ]:
        if "superseded" in path.parts:
            continue
        text = path.read_text("utf-8")
        links = re.findall(r"(UNIT_[A-Z]+\.md)#([\w-]+)", text)
        if path.name in pages:
            links += [(path.name, a) for a in re.findall(r"\]\(#([\w-]+)\)", text)]
        dead += [
            f"{path.relative_to(ROOT)}: {name}#{anchor}"
            for name, anchor in links
            if anchor not in anchors.get(name, ())
        ]
    check(not dead, f"links into the unit pages exist {dead or ''}")

    used = set(
        re.findall(
            r"!\[[^\]]+\]\((\.\./images/unit/[^)]+)\)", pages["UNIT_BEHAVIOUR.md"]
        )
    )
    files = {f"../images/unit/{p.name}" for p in (ROOT / "doc/images/unit").glob("*")}
    check(
        used == files, f"every diagram is shown, with alt text {sorted(used ^ files)}"
    )
    bare = [
        p.name
        for p in (ROOT / "doc/images/unit").glob("*.svg")
        if not re.search(r"<title.*<desc", p.read_text("utf-8"), re.S)
    ]
    check(not bare, f"every diagram has a title and a description {bare or ''}")
    rows = register_doc.load_registers()
    problems = [
        problem
        for p in sorted((ROOT / "doc/images/unit").glob("*.svg"))
        for problem in diagram_problems(
            pages["UNIT_BEHAVIOUR.md"], p.name, p.read_text("utf-8"), rows
        )
    ]
    check(not problems, f"registers of a diagram are linked below it {problems or ''}")


def diagram_problems(behaviour: str, name: str, svg: str, rows: list) -> list[str]:
    """Registers a diagram shows and the paragraph below it links (ADR-0048)."""
    shown = html.unescape(
        re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(title|desc|style)\b.*?</\1>", "", svg))
    )
    below = behaviour.partition(f"images/unit/{name})")[2].partition("![")[0]
    found = re.search(r"^In the picture: (.+?)(?=\n\n|\Z)", below, re.S | re.M)
    linked = set(re.findall(r"\[([^\]]+)\]\([^)]*#", found[1])) if found else set()
    problems = []
    for row in rows:
        words = [w for w in (row.full_name, row.short_name) if w]
        drawn = any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", shown) for w in words)
        if drawn != (row.full_name in linked):
            what = "is not linked below it" if drawn else "is linked but not shown"
            problems.append(f"{name}: {row.full_name} {what}")
        if row.address > 999 and re.search(rf"(?<!\w){row.address}(?!\w)", shown):
            problems.append(f"{name}: shows the address {row.address}")
    return problems


def entity_slug(name: str) -> str:
    """Anchor id of an entity item in the reference."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def entity_name_pattern(names: list[str]) -> re.Pattern[str]:
    """An entity name in italics or bold that is not a link.

    Also across a line break, and without the code at its end or with a link
    there: *Enable on/off via Modbus ([PH02_…](…))*.
    """
    code = rf"(?:{register_doc.CODE}|\[[^\]]*\]\([^)]*\))"
    forms = []
    for name in sorted(names, key=len, reverse=True):
        base = re.sub(rf" \({register_doc.CODE}\)$", "", name)
        form = r"\s+".join(map(re.escape, base.split()))
        forms.append(form if base == name else rf"{form}(?:\s+\({code}\))?")
    return re.compile(rf"(?<![\[\w*])(\*{{1,2}})({'|'.join(forms)})\1(?![\]\w*(])")


def shortened_entities(text: str, names: list[str]) -> list[str]:
    """Entity names cut short: *Fan min speed*, or [*maximum*](…#summer-setpoint-maximum).

    Two or more words at the start or end of a name count as a cut name.
    """
    short = set()
    for name in names:
        words = name.lower().split()
        for cut in range(2, len(words)):
            short |= {" ".join(words[:cut]), " ".join(words[-cut:])}
    short -= {name.lower() for name in names}
    found = [
        phrase
        for phrase in re.findall(r"(?<![\[\w*])\*([^*\[\]]+)\*(?![\]\w*(])", text)
        if " ".join(phrase.lower().split()) in short
    ]
    slugs = {entity_slug(name) for name in names}
    for shown, anchor in re.findall(r"\[\*([^*]+)\*\]\([^)#]*#([\w-]+)\)", text):
        base = re.sub(rf"-{register_doc.CODE.lower()}$", "", anchor)
        if anchor in slugs and entity_slug(shown) not in (anchor, base):
            found.append(shown)
    return found


def check_entity_links(names: list[str]) -> None:
    """Each entity name in italics links to its item in the reference."""
    ref = ROOT / "doc/entity-reference.md"
    items = {
        m.group(1): m.group(0)
        for m in re.finditer(r"^- \*\*(.+?)\*\*.*$", ref.read_text("utf-8"), re.M)
    }
    for name in names:
        check(
            f'<a id="{entity_slug(name)}"></a>' in items.get(name, ""),
            f"entity '{name}' ends its item with an anchor in the reference",
        )
    bare = entity_name_pattern(names)
    skip = ("node_modules", ".git", ".claude", "doc/adr")
    unlinked: list[str] = []
    for path in ROOT.rglob("*.md"):
        rel = path.relative_to(ROOT).as_posix()
        if path.name == "CLAUDE.md" or rel.startswith(skip):
            continue
        text = path.read_text(encoding="utf-8")
        if path == ref:  # the names in bold that start the items
            text = re.sub(r"^- \*\*.+?\*\*:", "", text, flags=re.M)
        if rel == "CHANGELOG.md":  # released sections keep the names of their day
            text = text.split("\n## ", 2)[1] if "## Unreleased" in text else ""
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        unlinked += [f"{rel}: {name}" for _, name in bare.findall(text)]
        if rel != "README.de.md":  # the anchors are made of the English names
            unlinked += [f"{rel}: {name}" for name in shortened_entities(text, names)]
    check(
        not unlinked,
        f"entity names link to their item in the reference ({sorted(set(unlinked))[:8]})",
    )


def shown_text(markdown: str) -> str:
    """A description of the reference as Home Assistant shows it: without markup.

    What only points to another page goes: "See [x](y)." and "([x](y))". A link to
    a register leaves the register's name.
    """
    text = re.sub(r'\s*<a id="[^"]*"></a>', "", markdown)
    text = re.sub(r" ?See \[[^\]]*\]\([^)]*\)\.", "", text)
    text = re.sub(r" \(\[[^\]]*\]\((?!references/MODBUS_REGISTERS)[^)]*\)\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("**", "")
    return re.sub(r"\*([^*]+)\*", r"'\1'", text).strip()


def reference_text(reference: str, name: str) -> str:
    """Description and remarks of an entity item, in Markdown."""
    item = re.search(
        rf"^- \*\*{re.escape(name)}\*\*: (.*)\n((?:  .*\n?)*)", reference, re.M
    )
    if item is None:
        return ""
    remarks = re.search(r"^  - \*\*Remarks\*\*: (.*)$", item[2], re.M)
    return f"{item[1]} {remarks[1] if remarks else ''}"


def hint_problems(hints: dict, reference: str, rows: list) -> list[str]:
    """Entity descriptions in Home Assistant that differ from the reference (ADR-0047).

    English is the reference's text; German names the same registers and entities.
    """
    names = {lang: {} for lang in ("en", "de")}
    for lang, by_key in names.items():
        for platform in translations(lang)["entity"].values():
            by_key |= {key: item["name"] for key, item in platform.items()}
    slugs = {entity_slug(name): key for key, name in names["en"].items()}
    registers = {row.full_name for row in rows}
    problems = []
    for key, (english, german) in hints.items():
        name = names["en"][key]
        markdown = reference_text(reference, name)
        if english != shown_text(markdown):
            problems.append(f"{name}: the reference says '{shown_text(markdown)}'")
        wanted = set(re.findall(r"\w+", english)) & registers
        if set(re.findall(r"\w+", german)) & registers != wanted:
            problems.append(f"{name}: the German text does not name {sorted(wanted)}")
        problems += [
            f"{name}: the German text does not name '{names['de'][slugs[slug]]}'"
            for slug in re.findall(r"\]\(#([\w-]+)\)", markdown)
            if f"'{names['de'][slugs[slug]]}'" not in german
        ]
    return problems


# --------------------------------------------------------------------------
# Registers: every place that names one agrees with MODBUS_REGISTERS.md
# --------------------------------------------------------------------------
SECTION_COMMENT = re.compile(r"^    # --- §([\d.]+) (.+?)(?:; .*)? ---$")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", register_doc.plain(text).lower()).strip("_")


def register_table_problems(source: str, shared, rows: list) -> list[str]:
    """How registers.py differs from the page: rows, order and section comments."""
    table = shared.REGISTERS
    problems = []
    for row, have in zip(rows, table, strict=False):
        limits = row.limits or (None, None)
        page = {
            "address": row.address,
            "name": manual_name(row, have.name),
            "access": {"R/O": "r", "R/W": "rw"}[row.access],
            "factor": row.factor or 1,
            "signed": row.signed or row.unit == "°C",
            "low": limits[0],
            "high": limits[1],
            "unit": row.unit,
            "values": row.values,
            "closed": row.closed,
        }
        for field, value in page.items():
            if getattr(have, field) != value:
                problems.append(
                    f"{have.address} {have.name}: {field} is {getattr(have, field)}, "
                    f"the page has {value} ({row.address})"
                )
        if not have.high_word and (have.code or "").lower() != (row.code or ""):
            problems.append(
                f"{have.address}: code {have.code}, the page has {row.code}"
            )
        if problems:  # the rows after a missing one would all differ
            return problems
    if len(rows) != len(table):
        problems.append(f"{len(table)} rows, the page has {len(rows)}")
    names = [key for row in table for key in {row.name, row.code} if key]
    problems += [f"{n} is not unique" for n in names if names.count(n) > 1]
    used = {*shared.VALUES, *shared.INCOMPLETE_VALUES}
    problems += [f"values of {n}, which is no register" for n in used - set(names)]
    return problems + section_problems(source, r"    \((\d+), ", rows, "address")


def register_name(row) -> str:
    """The name of a page row without spelling variants."""
    return row.name.split(" (also ")[0]


def manual_name(row, named: str) -> str:
    """``named`` if it is the manual's name for the page row, else the page's name.

    For inputs and outputs the manual has only the code ("HA01"), or the code behind
    the name ("DI3_Configuration (HB03)"); the page puts both in one (ADR-0048).
    """
    full = register_name(row)
    if (row.code or "").startswith("h"):
        words = re.fullmatch(r"(.+) \((\w+)\)", named)
        joined = re.sub(r"[^\w ]", "", words[1]).replace(" ", "_") if words else ""
        if named == row.short_name or (words and f"{words[2]}_{joined}" == full):
            return named
    return full


def section_problems(source: str, item: str, rows: list, by: str) -> list[str]:
    """Items of a Python table outside their page section or out of page order."""
    position = {str(getattr(row, by)).lower(): i for i, row in enumerate(rows)}
    problems = []
    section = None
    previous = -1
    for line in source.splitlines():
        if heading := SECTION_COMMENT.match(line):
            section = heading.groups()
        elif match := re.match(item, line):
            index = position.get(match.group(1).lower())
            if index is None:
                problems.append(f"{match.group(1)} is not on the page")
                continue
            row = rows[index]
            if section != (row.section, row.title):
                problems.append(f"{match.group(1)} belongs under §{row.section}")
            if index < previous:
                problems.append(f"{match.group(1)} is not in page order")
            previous = index
    return problems


def entity_register_problems(props: dict, row) -> list[str]:
    """What an entity adds to its register (limits, unit, values), against the page.

    Address, access, scale and sign come from registers.py.
    """
    problems = []
    limits, low, high = row.limits, props.get("MIN"), props.get("MAX")
    if limits and low is not None and high is not None:
        if not limits[0] <= low <= high <= limits[1]:
            problems.append(f"range {low} to {high} exceeds {row.range}")
        if row.unit != props.get("UNIT"):
            problems.append(f"unit is {props.get('UNIT')}, the page says {row.range}")
    values = {k: v for k, v in props.get("VALUES", {}).items() if k != "default"}
    labels = {raw: slug(label) for raw, label in row.values.items()}
    for raw, value in values.items():
        if raw not in labels:
            problems.append(f"value {raw} ({value}) is not on the page")
        elif any(labels[raw] == v for r, v in values.items() if r != raw):
            problems.append(f"value {raw} is {value}, the page says {labels[raw]}")
    return problems


def installer_row_problems(params: tuple, vendor_limits: dict, row, name: str) -> list:
    """How an installer row (and its English name) differs from the page."""
    code, kind, _on = params
    problems = []
    if row.limits is None:
        problems.append("the page gives no range")
    elif kind == "s" and row.limits[:2] != (0, 1):
        problems.append("is a switch but not 0/1")
    if vendor_limits.get(code) != row.vendor_limits:
        problems.append(
            f"VENDOR_LIMITS is {vendor_limits.get(code)}, not {row.vendor_limits}"
        )
    meaning = register_doc.plain(row.meaning)
    if not re.match(re.escape(name.removeprefix(f"{code} ")) + r"(?!\w)", meaning):
        problems.append(f"is named '{name}', the page says '{meaning[:60]}'")
    return problems


def simulator_problems(source: str, rows: list) -> list[str]:
    """Addresses of the simulator that do not carry the page's register name."""
    by_address = {row.address: row for row in rows}
    problems = []
    for line in source.splitlines():
        if not (number := re.match(r"(?:\w+ = |    )(\d{3,4})\b(.*)", line)):
            continue
        address, rest = int(number.group(1)), number.group(2)
        named = rest.partition("  # ")[2].partition("; ")[0]
        row = by_address.get(address)
        name = row and manual_name(row, named)
        if named != name:
            problems.append(f"{address} is {name}, not '{named}'")
        alarm = re.match(r': "(AL\d\d)"', rest)
        if alarm and named != f"BMS_{alarm.group(1)}":
            problems.append(f"{address} resets {named}, not {alarm.group(1)}")
    return problems


def reference_register_problems(const, text: str, rows: list) -> list[str]:
    """Entity items of the reference that do not cite the entity's register."""
    names = translations("en")["entity"]
    items = {m[1]: m[0] for m in re.finditer(r"^- \*\*(.+?)\*\*.*$", text, re.M)}
    by_address = {row.address: row for row in rows}
    problems = []
    for dict_name, platform in TYPED_DICT_PLATFORM.items():
        for key in getattr(const, dict_name):
            props = const.ENTITIES_DICT.get(key)
            if props is None or key in const.INSTALLER_KEYS:
                continue
            name = names[platform][key]["name"]
            item = items.get(name, "")
            row = by_address[props["REG"]]
            link = f"[{row.full_name}](references/MODBUS_REGISTERS.md#{row.anchor})"
            if link not in item:
                problems.append(f"{name}: does not cite {row.full_name}")
            if "BITMASK" in props and f"bit {props['BITMASK']})" not in item:
                problems.append(f"{name}: is bit {props['BITMASK']}")
            for code in re.findall(register_doc.CODE, name):
                if row.code != code.lower():
                    problems.append(f"{name}: {props['REG']} is {row.code}")
    return problems


def reference_section_problems(const, text: str, rows: list) -> list[str]:
    """The installer sections of the entity reference against the installer rows."""
    installer = text.split("\n## HRDS+ installer\n", 1)[1]
    listed = re.findall(r"^\| \[§([\d.]+) (.+?)\]\([^)]*\) \|", installer, re.M)
    registers = {const.ENTITIES_DICT[key]["REG"] for key in const.INSTALLER_KEYS}
    expected = list(
        dict.fromkeys((r.section, r.title) for r in rows if r.address in registers)
    )
    if listed != expected:
        return [f"sections are {listed}, expected {expected}"]
    return []


def named_documents() -> dict[str, str]:
    """The documents that name registers as ADR-0048 says, {path: text}."""
    paths = [
        *ROOT.glob("doc/*.md"),
        *ROOT.glob("doc/references/*.md"),
        *ROOT.glob("plans/*.md"),
        *ROOT.glob("README*.md"),
    ]
    texts = {
        path.relative_to(ROOT).as_posix(): path.read_text("utf-8")
        for path in sorted(paths)
    }
    changelog = (ROOT / "CHANGELOG.md").read_text("utf-8")
    unreleased = re.search(r"^## Unreleased\n(.*?)(?=^## )", changelog, re.S | re.M)
    # It also names entities that are gone: *PT02 Supply fan speed in test mode*.
    gone = rf"\*{register_doc.CODE} [^*\n]+\*"
    texts["CHANGELOG.md"] = re.sub(gone, "", unreleased[1]) if unreleased else ""
    return texts


def text_files() -> list[str]:
    """Tracked and new documents and Python files, without retired history."""
    names = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "*.md", "*.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\n")
    return [
        name
        for name in names
        if name and (ROOT / name).exists() and not name.startswith("doc/adr/")
    ]


def check_registers(const) -> None:
    print("== registers agree with MODBUS_REGISTERS.md ==")
    text = register_doc.REGISTER_DOC.read_text("utf-8")
    rows = register_doc.load_registers()
    by_address = {row.address: row for row in rows}

    def report(what: str, problems: list[str]) -> None:
        check(not problems, f"{what} ({problems[:12] if problems else 'in sync'})")

    report("register page: rows are consistent", register_doc.table_problems(rows))
    report(
        "register page: §9 matches the rows",
        register_doc.address_map_problems(text, rows),
    )
    shared = sys.modules["innova_hrds.registers"]
    report(
        "registers.py: same rows, order and sections",
        register_table_problems(
            (COMP / "registers.py").read_text("utf-8"), shared, rows
        ),
    )
    report(
        "simulator: addresses and names",
        simulator_problems((ROOT / "tests/sim/registers.py").read_text("utf-8"), rows),
    )
    report(
        "const.py: range, unit and values",
        [
            f"{key} ({props['REG']}): {problem}"
            for key, props in const.ENTITIES_DICT.items()
            if props["REG"] in by_address
            for problem in entity_register_problems(props, by_address[props["REG"]])
        ],
    )

    unused = {r.address for r in rows if r.page == register_doc.UNUSED_DOC.name}
    report(
        "no entity uses a register the HRDS+ does not use",
        [k for k, props in const.ENTITIES_DICT.items() if props["REG"] in unused],
    )

    by_code = {row.code: row for row in rows if row.code}
    params = [p for p in const.INSTALLER_PARAMS if p[0].lower() in by_code]
    for lang in ("en", "de"):
        entity = translations(lang)["entity"]
        names = {k: v["name"] for p in entity.values() for k, v in p.items()}
        report(
            f"{lang}.json: installer names start with their code",
            [
                f"{p[0]}: {names[const.installer_key(p[0])]}"
                for p in params
                if not names[const.installer_key(p[0])].startswith(f"{p[0]} ")
            ],
        )
        if lang == "en":
            report(
                "installer_params.py: kind, vendor limits and name",
                [
                    f"{p[0]}: {problem}"
                    for p in params
                    for problem in installer_row_problems(
                        p,
                        const.VENDOR_LIMITS,
                        by_code[p[0].lower()],
                        names[const.installer_key(p[0])],
                    )
                ],
            )
        stale = {k for k in names if k.startswith("inst_")} - const.INSTALLER_KEYS
        check(not stale, f"{lang}.json names no unknown installer key ({stale})")
    report(
        "installer_params.py: ordered by the page's sections",
        section_problems(
            (COMP / "installer_params.py").read_text("utf-8"),
            r'    \("(\w+)", "[nsr]"',
            rows,
            "code",
        ),
    )

    reference = (ROOT / "doc/entity-reference.md").read_text("utf-8")
    report(
        "entity reference: registers and bits",
        reference_register_problems(const, reference, rows),
    )
    report(
        "entity reference: installer sections",
        reference_section_problems(const, reference, rows),
    )
    pages = {
        page.relative_to(ROOT).as_posix(): page.name
        for page in (register_doc.REGISTER_DOC, register_doc.UNUSED_DOC)
    }
    entity_names = [
        item["name"]
        for lang in ("en", "de")
        for platform in translations(lang)["entity"].values()
        for item in platform.values()
    ]
    report(
        "documents: full register names, linked (ADR-0048)",
        [
            f"{name}: {problem}"
            for name, document in named_documents().items()
            for problem in register_doc.naming_problems(
                document, rows, entity_names, pages.get(name, "")
            )
        ],
    )
    report(
        "entity descriptions in Home Assistant are the reference's (ADR-0047)",
        hint_problems(const.ENTITY_HINTS, reference, rows),
    )
    report(
        "documents and comments: links, codes and addresses",
        [
            f"{name}: {problem}"
            for name in text_files()
            for problem in register_doc.citation_problems(
                (ROOT / name).read_text("utf-8"), rows, pages.get(name, "")
            )
        ],
    )


# The commands among the parameters: holiday start, PH15, PH18, PT01 to PT11.
# Written out here so that hrds_registers.COMMAND_KEYS cannot lose one unseen.
COMMAND_REGISTERS = {1107, 1787, 1790, *range(1897, 1906), 1912, 1913}


def parameter_file_problems(data: bytes, rows: hrds_registers.Registers) -> list[str]:
    """What is wrong with one ``.map`` file, measured against the registers."""
    parsed = hrds_registers.parse_map(data)
    groups = hrds_registers.key_groups(rows)
    problems = []
    if hrds_registers.render_map(parsed) != data:
        problems.append("parsing and writing it does not give the same bytes")
    named: dict[int, str] = {}
    commands = set()
    for item in parsed.items:
        try:
            row = hrds_registers.resolve_key(item.key, rows)
            raw = hrds_registers.item_raw(item)
            hrds_registers.check_raw(row, raw)
        except hrds_registers.ParameterError as err:
            problems.append(str(err))
            continue
        if not item.key.endswith("_custom"):  # an alias shares its register
            other = named.setdefault(row.address, item.key)
            if other != item.key:
                problems.append(f"{item.key} and {other} name register {row.address}")
        if groups.get(row.address) == "command":
            commands.add(item.key)
            if raw:
                problems.append(f"command {item.key} is {raw}, not 0")
        if item.key.startswith("kyPSd") and item.key not in (
            hrds_registers.PASSWORD_KEYS
        ):
            problems.append(f"{item.key} is not in PASSWORD_KEYS")
    if odd := commands ^ set(hrds_registers.COMMAND_KEYS):
        problems.append(f"command keys differ from COMMAND_KEYS: {sorted(odd)}")
    return problems


def check_parameter_files() -> None:
    """The stored parameter files and the registers fit together (ADR-0039)."""
    print("== parameter files resolve against the registers ==")
    paths = sorted(hrds_registers.PARAMETER_FILES.rglob("*.map"))
    check(bool(paths), f"{len(paths)} parameter files found")
    try:
        rows = hrds_registers.ROWS
        groups = hrds_registers.key_groups(rows)
        commands = {a for a, group in groups.items() if group == "command"}
        check(
            commands == COMMAND_REGISTERS,
            f"COMMAND_KEYS are the command registers "
            f"(differ: {sorted(commands ^ COMMAND_REGISTERS)})",
        )
        key_lists = set()
        for path in paths:
            data = path.read_bytes()
            problems = parameter_file_problems(data, rows)
            check(
                not problems, f"{path.name}: {problems or 'every key and value fits'}"
            )
            parsed = hrds_registers.parse_map(data)
            key_lists.add(tuple(item.key for item in parsed.items))
        check(len(key_lists) == 1, "all parameter files list the same keys in order")
        codes = {row.code for row in rows.values()}
        odd = {*hrds_registers.LOAD_NEVER, *hrds_registers.LOAD_EXTRA} - codes
        check(not odd, f"LOAD_NEVER and LOAD_EXTRA name parameters (odd: {odd})")
        # The vendor's table is a second source for the addresses.
        vendor = (ROOT / "doc/references/VENDOR_PARAMETERS.md").read_text("utf-8")
        listed = set(map(int, re.findall(r"^\| \[(\d+)\]\(", vendor, re.M)))
        used = {hrds_registers.resolve_key(k, rows).address for k in min(key_lists)}
        odd = sorted((used ^ listed) - COMMAND_REGISTERS)
        check(not odd, f"VENDOR_PARAMETERS.md lists the same addresses (differ: {odd})")
    except hrds_registers.ParameterError as err:
        check(False, f"parameter files are readable ({err})")


def png_size(path: pathlib.Path) -> tuple[int, int]:
    """Return (width, height) read from a PNG's IHDR chunk."""
    data = path.read_bytes()
    check(data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is a PNG")
    return struct.unpack(">II", data[16:24])


def declared_platforms(source: str) -> list[str]:
    """The platforms ``FIRST_PLATFORMS`` and ``PLATFORMS`` of __init__.py name."""
    lists = re.findall(
        r"^(?:FIRST_)?PLATFORMS\b[^=\n]*= \[(.*?)\]", source, re.S | re.M
    )
    return re.findall(r"Platform\.(\w+)", "\n".join(lists))


def defined_names(source: str) -> set[str]:
    """Functions, classes, methods and module-level names a module defines."""
    tree = ast.parse(source)
    names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    for node in tree.body:
        targets = getattr(node, "targets", [getattr(node, "target", None)])
        names |= {t.id for t in targets if isinstance(t, ast.Name)}
    return names


def code_map_problems(text: str, modules: dict[str, str]) -> list[str]:
    """Where the code map differs from the modules, {file name: source}.

    A name in the role column counts when it is alone in its backticks, such as
    ``PLATFORMS`` or ``init()``; file names and patterns do not.
    """
    section = text.partition("\n## Code map\n")[2].partition("\n## ")[0]
    listed: set[str] = set()
    problems = []
    for files, role in re.findall(r"^\| (`.+?) \| (.+) \|$", section, re.M):
        names = re.findall(r"`([\w/.]+\.py)`", files)
        listed |= set(names)
        defined = set().union(*(defined_names(modules.get(n, "")) for n in names))
        problems += [
            f"{name} is not defined in {', '.join(names)}"
            for name in re.findall(r"`(\w+)(?:\(\))?`", role)
            if name not in defined
        ]
    problems += [f"{name} does not exist" for name in sorted(listed - modules.keys())]
    problems += [f"{name} is not listed" for name in sorted(modules.keys() - listed)]
    return problems


def check_code_map() -> None:
    print("== the code map in CLAUDE.md matches the code ==")
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    paths = {path.name: path for path in COMP.glob("*.py")}
    paths |= {  # listed by path; which of these to list is a choice
        name: ROOT / name
        for name in re.findall(r"^\| `((?:scripts|tests)/\w+\.py)`", text, re.M)
        if (ROOT / name).exists()
    }
    modules = {name: path.read_text(encoding="utf-8") for name, path in paths.items()}
    problems = code_map_problems(text, modules)
    check(not problems, f"each module is listed with names it defines ({problems})")


def build_blocks(addresses, foreign, max_gap, max_block):
    """Mirror of ``_build_blocks`` in hub_polling.py, for the block-span check."""
    addresses = sorted(set(addresses))
    blocks = []
    start = prev = addresses[0]
    for addr in addresses[1:]:
        fits = addr - prev <= max_gap and addr - start + 1 <= max_block
        spans_foreign = any(a in foreign for a in range(prev + 1, addr))
        if fits and not spans_foreign:
            prev = addr
        else:
            blocks.append((start, prev - start + 1))
            start = prev = addr
    blocks.append((start, prev - start + 1))
    return blocks


def result() -> int:
    """Print the outcome; the exit code."""
    print()
    print("RESULT:", "ALL PASS" if not FAILURES else f"{len(FAILURES)} FAILURE(S)")
    return 1 if FAILURES else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Consistency checks without HA.")
    parser.add_argument(
        "--registers",
        action="store_true",
        help="only check that every place naming a register is in sync",
    )
    args = parser.parse_args()
    install_stubs()
    const = load_const()
    hub_const = load_hub_const()
    if args.registers:
        check_registers(const)
        check_parameter_files()
        return result()

    print("== typed dicts populated ==")
    for name in REFERENCE_PLATFORMS:
        entries = getattr(const, name)
        check(len(entries) > 0, f"{name} has {len(entries)} entries")
    check("probe_source" in const.SELECT_TYPES, "probe_source classified as a select")
    check(
        const.SELECT_TYPES["probe_source"].default_select_option
        == "cnu2_temp_humidity",
        "probe_source default resolves via the DEFAULT field",
    )
    check("default" not in const.PROBE_SOURCE, "PROBE_SOURCE map has no sentinel key")

    print("== setup issue texts ==")
    check(
        len(hub_const.SETUP_ISSUE_TEXTS) == 16
        and all(all(t) for t in hub_const.SETUP_ISSUE_TEXTS.values()),
        "every setup issue slug has an English and a German text",
    )
    print("== entity hints ==")
    settings = set(const.SETTING_SWITCH_TYPES) | set(const.SETTING_NUMBER_TYPES)
    check(
        set(const.ENTITY_HINTS) <= set(const.BINARY_TYPES) | settings,
        "every hint belongs to a switch or an integration-held setting",
    )

    print("== integration-held settings ==")
    check(
        not settings & set(const.ENTITIES_DICT),
        "no integration-held setting is backed by a register",
    )
    check(settings <= const.SETUP_KEYS, "integration-held settings are on setup")
    low, high = const.VENDOR_LIMITS["PU11"]
    bad = [
        key
        for key, r in const.EVAPORATOR_SETPOINT_RANGES.items()
        if not low <= r.low <= r.default <= r.high <= high
    ]
    check(not bad, f"evaporator ranges lie within the vendor's PU11 range ({bad})")

    print("== headless / identity / probe sentinel ==")
    # PG01 is the fan arrangement, not "has recirculation"; reading it as the
    # latter made an `R` unit report "no recirculation".
    check(
        "has_recirculation" not in const.ENTITIES_DICT,
        "no entity claims PG01 means 'has recirculation'",
    )
    check("machine_type" not in const.ENTITIES_DICT, "PG01 has no entity")
    for key, (decoded, raw) in hub_const.HEADLESS_SETTINGS.items():
        props = const.ENTITIES_DICT[key]
        if const.is_entity_select(props):
            actual = const.get_entity_select(props).get(raw)
        else:
            actual = "on" if raw else "off"
        check(
            actual == decoded,
            f"HEADLESS_SETTINGS[{key}] raw {raw} decodes to '{decoded}'",
        )
        check(
            not const.is_entity_readonly(props),
            f"headless setting {key} is writable",
        )
    check(
        {"enable_onoff_display", "probe_source"} <= set(hub_const.HEADLESS_SETTINGS),
        "headless mode asserts PH01 and HA00",
    )
    check(
        hub_const.is_probe_sentinel(0x8004) and hub_const.is_probe_sentinel(0x7FFA),
        "observed unwired-probe words (0x8004, 0x7FFA) are sentinels",
    )
    check(
        not hub_const.is_probe_sentinel(0xFFF6)
        and not hub_const.is_probe_sentinel(215),
        "a real reading (-1.0 degC, 21.5 degC) is not a sentinel",
    )
    for lang in ("en", "de"):
        tr = json.loads((COMP / f"translations/{lang}.json").read_text())
        for section in (tr["config"], tr["options"]):
            check(
                {"cannot_connect", "wrong_device"} <= set(section["error"]),
                f"{lang}.json has the identity-check form errors",
            )
        check(
            "has_display" in tr["config"]["step"]["user"]["data"],
            f"{lang}.json labels the has_display option",
        )

    print("== composite entities resolve availability correctly ==")
    # Regression guard: HubBackedEntity.available gates register-backed entities
    # on their key being in hub.data, which is populated only from
    # ENTITIES_DICT. climate/fan are composite and have no such key, so gating
    # them the same way made them permanently unavailable.
    common = (COMP / "entity_common.py").read_text()
    check(
        "if key not in ENTITIES_DICT:" in common,
        "available() special-cases keys that are not register-backed",
    )
    for dict_name in ("CLIMATE_TYPES",):
        for key in getattr(const, dict_name):
            check(
                key not in const.ENTITIES_DICT,
                f"{dict_name}['{key}'] is composite, so it must take that branch",
            )

    print("== installer menu stays out of the regular poll ==")
    hub_source = (COMP / "hub.py").read_text()
    check(
        "frozenset(ENTITIES_DICT) - INSTALLER_KEYS" in hub_source,
        "the poll reads every key except the installer menu",
    )
    check(
        const.INSTALLER_LOGIC_KEYS <= const.INSTALLER_KEYS,
        "INSTALLER_LOGIC_KEYS are installer keys",
    )
    check(
        not const.DEFAULT_INSTALLER_DEVICE,
        "the installer device is off by default",
    )

    print("== every entity is classified ==")
    classified: set[str] = set()
    for name in TYPED_DICT_PLATFORM:
        classified |= set(getattr(const, name))
    orphans = sorted(set(const.ENTITIES_DICT) - classified)
    check(not orphans, f"no unclassified ENTITIES_DICT keys (orphans: {orphans})")

    print("== device classes ==")
    check(
        const.SENSOR_TYPES["room_humidity"].device_class == SensorDeviceClass.HUMIDITY,
        "room_humidity keeps device_class humidity",
    )
    for key in ("supply_fan_output", "compressor_output"):
        check(
            const.SENSOR_TYPES[key].device_class is None,
            f"{key} is not mislabelled as humidity",
        )

    print("== climate features ==")
    features = const.CLIMATE_TYPES["hrds_climate"].supported_features
    check(
        bool(features & ClimateEntityFeature.TURN_ON)
        and bool(features & ClimateEntityFeature.TURN_OFF),
        "climate declares TURN_ON/TURN_OFF (the HA compat shim is gone in 2026.9)",
    )

    print("== number descriptions use native_* ==")
    number = const.NUMBER_TYPES["humidity_setpoint"]
    check(
        number.native_min_value is not None and number.native_max_value is not None,
        "native bounds are set",
    )
    check(number.mode == NumberMode.BOX, "mode is a NumberMode, not a bare string")

    print("== every declared platform has a module ==")
    source = (COMP / "__init__.py").read_text()
    declared = declared_platforms(source)
    check(
        {name.lower() for name in declared} == set(REFERENCE_PLATFORMS.values()),
        f"PLATFORMS names every platform that has entities, and no other ({declared})",
    )
    for platform in declared:
        check(
            (COMP / f"{platform.lower()}.py").exists(),
            f"{platform.lower()}.py exists for Platform.{platform}",
        )

    check_code_map()

    print("== translations cover every entity ==")
    for lang in ("en", "de"):
        entity = json.loads((COMP / f"translations/{lang}.json").read_text())["entity"]
        missing = [
            f"{platform}.{key}"
            for name, platform in REFERENCE_PLATFORMS.items()
            for key in getattr(const, name)
            if key not in entity.get(platform, {})
        ]
        check(not missing, f"{lang}.json covers all entities (missing: {missing})")

    check_vendor_posts()
    check_unit_pages()

    check_registers(const)

    check_parameter_files()

    print("== input blocks must not span holding addresses ==")
    inputs = [
        p["REG"]
        for p in const.ENTITIES_DICT.values()
        if p["RT"] == const.C_REG_TYPE_INPUT_REGISTERS
    ]
    holdings = {
        p["REG"]
        for p in const.ENTITIES_DICT.values()
        if p["RT"] == const.C_REG_TYPE_HOLDING_REGISTERS
    }
    blocks = build_blocks(inputs, holdings, hub_const.C_MAX_GAP, hub_const.C_MAX_BLOCK)
    bad = [b for b in blocks if any(a in holdings for a in range(b[0], b[0] + b[1]))]
    check(not bad, f"no input block spans a holding register (offenders: {bad})")
    print(f"   input blocks: {blocks}")

    print("== setup / config / operation grouping and gate ==")
    known = (
        set(const.ENTITIES_DICT)
        | set(const.COMPUTED_SENSORS)
        | set(const.COMPUTED_BINARY_SENSORS)
        | set(const.OPERATION_TYPES)
        | set(const.SETTING_SWITCH_TYPES)
        | set(const.SETTING_NUMBER_TYPES)
    )
    for label in ("SETUP_KEYS", "CONFIG_KEYS", "DIAGNOSTIC_KEYS"):
        stray = sorted(set(getattr(const, label)) - known)
        check(not stray, f"{label} only names existing entities (stray: {stray})")
    check(
        not (const.SETUP_KEYS & (const.CONFIG_KEYS | const.DIAGNOSTIC_KEYS)),
        "a key is either setup or config/diagnostic, never both",
    )
    check(
        const.C_OPERATION_ALLOWED in const.OPERATION_TYPES
        and const.C_OPERATION_ALLOWED in const.SETUP_KEYS,
        "the operation gate switch exists and lives on the setup device",
    )
    check(
        all(k in const.ENTITIES_DICT for k in hub_const.OPERATIONAL_KEYS),
        "every gated key is a register-backed entity",
    )
    check(
        not (set(hub_const.OPERATIONAL_KEYS) & const.SETUP_KEYS),
        "gated request entities stay on the main device",
    )
    for lang in ("en", "de"):
        tr = json.loads((COMP / f"translations/{lang}.json").read_text("utf-8"))
        ent = tr["entity"]
        check(
            "operation_allowed" in ent.get("switch", {}),
            f"{lang}.json names the operation_allowed switch",
        )
        states = ent.get("sensor", {}).get("setup_check", {}).get("state", {})
        check(
            set(states) == {"ok", "attention"},
            f"{lang}.json translates both setup_check states",
        )

    print("== entity reference matches the code ==")
    check_entity_reference(const)

    print("== installer device, season and heating guard ==")
    inst = const.INSTALLER_KEYS
    check(
        not (inst & (const.SETUP_KEYS | const.CONFIG_KEYS | const.DIAGNOSTIC_KEYS)),
        "installer parameters live only on the installer device",
    )
    regs = [const.ENTITIES_DICT[k]["REG"] for k in inst]
    others = {
        p["REG"]
        for k, p in const.ENTITIES_DICT.items()
        if k not in inst and p["RT"] == const.C_REG_TYPE_HOLDING_REGISTERS
    }
    check(len(regs) == len(set(regs)), "no installer register is listed twice")
    dup = sorted(set(regs) & others)
    check(not dup, f"installer rows do not repeat an existing entity ({dup})")
    # Passwords, PH15 restore-defaults and PH18 clear-history must never be
    # reachable; above 1900 readability is unverified (one bad address forces
    # the slow per-register fallback for its whole block).
    forbidden = {1601, 1626, 1787, 1790, 1796, 1802, 1875}
    check(not (set(regs) & forbidden), "no password / reset parameter is exposed")
    check(max(regs) <= 1900, "no installer register above 1900 is polled")
    season = const.ENTITIES_DICT[const.C_SEASON]
    check(
        season["REG"] == 1825 and set(season["VALUES"]) == {3, 4},
        "season select writes only HB04 = 3/4 (anything else raises AL25)",
    )
    check(
        const.is_entity_readonly(const.ENTITIES_DICT[const.C_WATER_VALVE_PUMP]),
        "water valve / pump output is read-only (the unit drives it)",
    )
    hub_src = (COMP / "hub_guards.py").read_text(encoding="utf-8")
    check(
        "self._check_request_allowed(entity_key, raw)" in hub_src,
        "every write passes the winter-heating / brine guard",
    )

    print("== brine temperature guard ==")
    guard = const.C_BRINE_GUARD
    check(
        guard in const.BINARYSENSOR_TYPES and guard not in const.ENTITIES_DICT,
        "the brine guard is a computed binary sensor (no register)",
    )
    check(
        const.BINARYSENSOR_TYPES[guard].device_class == "problem",
        "the brine guard is a problem indicator (on = blocking)",
    )
    # Its availability must not hinge on hub.data/poll health alone.
    check(
        "C_BRINE_GUARD" in (COMP / "binary_sensor.py").read_text(encoding="utf-8"),
        "binary_sensor.py special-cases the brine guard",
    )
    check(
        "self.update_brine_guard()" in hub_src and "brine_guard_ok is True" in hub_src,
        "requests re-judge the guard, and winter brine DEU needs it passing",
    )
    for lang in ("en", "de"):
        tr = json.loads((COMP / f"translations/{lang}.json").read_text("utf-8"))
        for section, step in ((tr["config"], "user"), (tr["options"], "init")):
            check(
                {"brine_temperature_entity", "brine_min_temperature"}
                <= set(section["step"][step]["data"]),
                f"{lang}.json labels the brine guard options ({step})",
            )

    print("== manifest and brand images ==")
    manifest = json.loads((COMP / "manifest.json").read_text())
    pinned = [r for r in manifest["requirements"] if "==" in r]
    check(not pinned, f"no exact == requirement pin (hassfest rejects: {pinned})")
    brand = COMP / "brand"
    for name, side in (("icon", 256), ("icon@2x", 512)):
        for prefix in ("", "dark_"):
            width, height = png_size(brand / f"{prefix}{name}.png")
            check(
                (width, height) == (side, side),
                f"{prefix}{name}.png is {side}x{side} (got {width}x{height})",
            )
    for name, short in (("logo", 256), ("logo@2x", 512)):
        for prefix in ("", "dark_"):
            width, height = png_size(brand / f"{prefix}{name}.png")
            check(
                min(width, height) == short,
                f"{prefix}{name}.png shortest side is {short} (got {width}x{height})",
            )

    return result()


if __name__ == "__main__":
    sys.exit(main())
