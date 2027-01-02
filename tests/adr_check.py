"""Consistency check for the architecture decision records (ADRs).

Where an ADR lives follows its status (ADR-0046, ADR-0029):

* accepted: two files of the same name. The rules (frontmatter, ``## Decision``,
  ``## Why``) in ``.claude/rules/adr/``, which Claude Code loads when it reads a
  file matching their ``paths``; the background (every other section) in
  ``doc/adr/accepted/``, which nothing loads.
* proposed: one file in ``doc/adr/proposed/``
* superseded, rejected, deprecated: one file in ``doc/adr/superseded/``

Neither of the last two is under ``.claude/``, so nothing loads them, and
``.claude/settings.json`` asks before the Read tool opens them. Agents get a
digest from ``--history`` instead. ``doc/adr/README.md`` is the index.

Checked like code:

* frontmatter: ``status``, ``date``, ``decision-makers``, ``topics``; ``paths``
  for accepted and proposed ADRs (the small YAML subset Claude Code parses)
* every ``paths`` glob matches a file (a stale scope means the ADR silently
  stops loading) and every topic is one of ``TOPICS``
* ``paths`` cover the file that defines each code symbol the decision names, and
  each integration or script file that cites the ADR
* an accepted or proposed ADR has a ``## Decision`` with RFC 2119 rules, a short
  ``## Why`` and a ``## Confirmation`` whose test ids exist; accepted ones'
  ``sh`` blocks exit 0
* a retired ADR says ``## Why it was <superseded|rejected|deprecated>``; a
  superseded one names a successor that lists it in ``supersedes``
* ``revives: [ADR-NNNN]`` names a retired ADR and comes with a
  ``## What changed since ADR-NNNN`` section (the revival challenge, ADR-0029)
* an ADR sits in the files its status calls for (``--fix`` divides an accepted
  one and joins a retired one)
* the index, the two history READMEs and the topic map
  ``.claude/rules/adr-topics.md`` are current
* instruction files (CLAUDE.md, .claude/) cite only accepted ADRs

Only failures are printed, to keep the output short for agents.

Run with:  python3 tests/adr_check.py          (check, as CI does)
           python3 tests/adr_check.py --fix    (rewrite generated files, move, divide, join)
           python3 tests/adr_check.py --no-run (skip the sh blocks)
           python3 tests/adr_check.py --for FILE...    (accepted ADRs loading for these)
           python3 tests/adr_check.py --topic TOPIC... (accepted ADRs with these)
           python3 tests/adr_check.py --history [--topic TOPIC...]
                                       (digest of proposed and retired ADRs)
           python3 tests/adr_check.py --next   (next free ADR number)
"""

from __future__ import annotations

import argparse
import ast
import os
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parent.parent
ACCEPTED_DIR = ROOT / ".claude/rules/adr"  # loaded by Claude Code, by `paths`
BACKGROUND_DIR = ROOT / "doc/adr/accepted"  # the rest of an accepted ADR: on demand
PROPOSED_DIR = ROOT / "doc/adr/proposed"  # history: read only when recording
RETIRED_DIR = ROOT / "doc/adr/superseded"  # history: superseded, rejected, deprecated
INDEX = ROOT / "doc/adr/README.md"
INDEX_START = "<!-- adr-index:start -->"
INDEX_END = "<!-- adr-index:end -->"
COMPONENT = "custom_components/innova_hrds/"
CODE_DIRS = (COMPONENT, "scripts/")  # where a decision's symbols are looked up
RULE_SECTIONS = ("decision", "why")  # what loads; every other section is background
TOPIC_MAP = ROOT / ".claude/rules/adr-topics.md"
TOPIC_MAP_PATHS = ("custom_components/**", "scripts/**", "tests/**", ".github/**")

# What a decision is about, independent of the file it is in. Keep the set
# small: each topic is a line in the topic map that loads with all code.
TOPICS = {
    "modbus-reads": "polling, the block plan, decoding registers",
    "modbus-writes": "any write to the unit, the write paths, EEPROM wear",
    "requests": "switching the unit on/off, the DEU and INT requests, their guards",
    "state": "what an entity shows: read-back, unknown, unavailable, pending",
    "entities": "adding, grouping and renaming entities and devices",
    "config": "config and options flows, options, device identity, installer menu",
    "climate": "the climate entity",
    "fan": "the recirculation fan and the airflow estimate",
    "season": "summer and winter, heating",
    "water": "the water circuit and brine",
    "dependencies": "Home Assistant and pymodbus versions",
    "tests": "where a test goes, the simulator",
    "ci": "workflows, releases, repository rules",
    "docs": "documentation and the ADRs themselves",
}

ADR_FILE = re.compile(r"^(\d{4})-[a-z0-9-]+\.md$")
ADR_REF = re.compile(r"\bADR-(\d{4})\b")
TEST_REF = re.compile(r"\b(tests/[\w/]+\.py)::(\w+)")
RFC2119 = re.compile(r"\b(MUST|MUST NOT|SHOULD|SHOULD NOT|MAY)\b")
STATUSES = ("proposed", "accepted", "rejected", "deprecated")
SUPERSEDED = re.compile(r"^superseded by ADR-(\d{4})$")
MAX_RULE_LINES = 70  # the rules load into an agent's context: keep them short
MAX_BACKGROUND_LINES = 90
MAX_WHY_CHARS = 300
TEMPLATE_LEFTOVERS = (
    "YYYY-MM-DD",
    "# ADR-NNNN",
    "one rule per bullet",
    "At most 300 characters: what",
)
# (ADR, symbol) -> why the file that defines the symbol needs no scope.
SCOPE_EXCEPTIONS: dict[tuple[str, str], str] = {
    ("0005", "ENTITIES_DICT"): "says which entities; the rule is in entity_common.py",
    ("0025", "check_write_allowed"): "the rule is that climate.py calls it first",
    ("0034", "has_display"): "an example of an installation fact among the options",
    ("0045", "active_season"): "says how the season is judged; ADR-0013 binds it",
    ("0045", "check_write_allowed"): "the rule is when hub_writes.py calls it",
}

FAILURES: list[str] = []


def fail(message: str) -> None:
    FAILURES.append(message)
    print("  FAIL " + message)


@dataclass
class Adr:
    number: str
    path: pathlib.Path
    meta: dict = field(default_factory=dict)
    title: str = ""
    sections: dict = field(default_factory=dict)  # lower-case heading -> lines
    front: str = ""  # the frontmatter block as written
    chunks: list = field(default_factory=list)  # (heading as written, text)
    background: pathlib.Path | None = None
    repeated: list = field(default_factory=list)  # headings in both files

    @property
    def status(self) -> str:
        return str(self.meta.get("status", ""))

    @property
    def retired(self) -> bool:
        return self.status not in ("accepted", "proposed")

    @property
    def text(self) -> str:
        """The whole ADR as one file, as it is while proposed or retired."""
        return self.front + f"\n# {self.title}\n\n" + _join(self.chunks)

    @property
    def rules_text(self) -> str:
        where = (BACKGROUND_DIR / self.path.name).relative_to(ROOT).as_posix()
        chunks = [c for c in self.chunks if c[0].lower() in RULE_SECTIONS]
        return (
            self.front + f"\n# {self.title}\n\n" + _join(chunks) + "\n"
            f"Background, before changing or contradicting this: `{where}`\n"
        )

    @property
    def background_text(self) -> str:
        rules = ACCEPTED_DIR / self.path.name
        link = pathlib.Path(os.path.relpath(rules, BACKGROUND_DIR)).as_posix()
        chunks = [c for c in self.chunks if c[0].lower() not in RULE_SECTIONS]
        return (
            f"# Background of ADR-{self.number}: {self.short_title}\n\n"
            f"The decision is in its [rules]({link}) (ADR-0046).\n\n" + _join(chunks)
        )

    def _list(self, key: str) -> list[str]:
        value = self.meta.get(key, [])
        return value if isinstance(value, list) else [value]

    @property
    def paths(self) -> list[str]:
        return self._list("paths")

    @property
    def topics(self) -> list[str]:
        return self._list("topics")

    @property
    def short_title(self) -> str:
        return re.sub(r"^ADR-\d{4}:\s*", "", self.title)


def folder_for(status: str) -> pathlib.Path:
    if status == "accepted":
        return ACCEPTED_DIR
    if status == "proposed":
        return PROPOSED_DIR
    return RETIRED_DIR


def _scalar(text: str) -> str | list[str]:
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [_scalar(p) for p in inner.split(",")] if inner else []
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def parse_frontmatter(text: str, name: str) -> tuple[dict, str]:
    """The ``key: value`` / ``key:`` + ``  - item`` subset, and the body."""
    if not text.startswith("---\n"):
        fail(f"{name}: no frontmatter")
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        fail(f"{name}: frontmatter not closed")
        return {}, text
    meta: dict = {}
    key = None
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") and key is not None:
            if not isinstance(meta[key], list):
                meta[key] = []
            meta[key].append(_scalar(line[4:]))
        elif re.match(r"^[a-z][a-z-]*:", line):
            key, _, value = line.partition(":")
            meta[key] = _scalar(value) if value.strip() else []
        else:
            fail(f"{name}: frontmatter line not understood: {line!r}")
    return meta, text[end + 5 :]


def _join(chunks: list[tuple[str, str]]) -> str:
    return "\n".join(f"## {heading}\n{text}\n" for heading, text in chunks)


def split_sections(body: str) -> tuple[str, list[tuple[str, str]]]:
    """The title and the ``##`` sections; a heading in a code fence is text."""
    title, chunks, fenced = "", [], False
    for line in body.splitlines():
        fenced ^= line.startswith("```")
        if line.startswith("# ") and not title and not fenced:
            title = line[2:].strip()
        elif line.startswith("## ") and not fenced:
            chunks.append((line[3:].strip(), []))
        elif chunks:
            chunks[-1][1].append(line)
    return title, [(h, "\n".join(lines).rstrip()) for h, lines in chunks]


def load_adrs() -> dict[str, Adr]:
    adrs: dict[str, Adr] = {}
    paths = [
        p
        for folder in (ACCEPTED_DIR, PROPOSED_DIR, RETIRED_DIR)
        if folder.is_dir()
        for p in folder.glob("*.md")
    ]
    for path in sorted(paths, key=lambda p: p.name):
        match = ADR_FILE.match(path.name)
        if not match:
            continue
        text = path.read_text(encoding="utf-8")
        adr = Adr(match.group(1), path)
        adr.meta, body = parse_frontmatter(text, path.name)
        adr.front = text[: len(text) - len(body)]
        adr.title, adr.chunks = split_sections(body)
        # The pointer that ends a rules file is generated, not part of the ADR.
        adr.chunks = [
            (h, re.sub(r"\n+Background, before changing .*\Z", "", t))
            for h, t in adr.chunks
        ]
        background = BACKGROUND_DIR / path.name
        if path.parent == ACCEPTED_DIR and background.is_file():
            adr.background = background
            _, more = split_sections(background.read_text(encoding="utf-8"))
            have = {h.lower() for h, _ in adr.chunks}
            adr.repeated = [h for h, _ in more if h.lower() in have]
            adr.chunks += [c for c in more if c[0] not in adr.repeated]
        adr.sections = {h.lower(): t.splitlines() for h, t in adr.chunks}
        if adr.number in adrs:
            fail(f"{path.name}: number {adr.number} used twice")
        adrs[adr.number] = adr
    return adrs


def glob_regex(pattern: str) -> re.Pattern:
    """Claude Code's ``paths`` globs: ``**``, ``*``, ``?`` and ``{a,b}``."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        elif pattern[i] == "{":
            end = pattern.index("}", i)
            options = pattern[i + 1 : end].split(",")
            out, i = out + "(?:" + "|".join(map(re.escape, options)) + ")", end + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r"\Z")


def repo_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.split()


def confirmation_script(block: str) -> str:
    """The block, with every ``! command`` able to fail it.

    ``bash -e`` ignores a negated command unless it is the last one.
    """
    command = r"^!(?:.*(?:\\|\|)\n)*.*$"  # goes on after a backslash or a pipe
    return re.sub(command, r"{ \g<0>\n} || exit 1", block, flags=re.M)


def check_adr(adr: Adr, adrs: dict[str, Adr], files: list[str], run: bool) -> None:
    name = adr.path.name
    for key in ("status", "date", "decision-makers"):
        if not adr.meta.get(key):
            fail(f"{name}: frontmatter has no {key}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(adr.meta.get("date", ""))):
        fail(f"{name}: date must be YYYY-MM-DD")
    if not adr.title.startswith(f"ADR-{adr.number}: "):
        fail(f"{name}: title must start with 'ADR-{adr.number}: '")
    text = adr.text
    for leftover in TEMPLATE_LEFTOVERS:
        if leftover in text:
            fail(f"{name}: template text left in: {leftover!r}")
    if "<!--" in text:
        fail(f"{name}: HTML comment (costs tokens, says nothing)")
    if not adr.topics:
        fail(f"{name}: no topics, so --history and the topic map miss it")
    for topic in adr.topics:
        if topic not in TOPICS:
            fail(f"{name}: unknown topic {topic!r}; one of {sorted(TOPICS)}")

    superseded = SUPERSEDED.match(adr.status)
    if superseded:
        successor = adrs.get(superseded.group(1))
        if successor is None:
            fail(f"{name}: successor ADR-{superseded.group(1)} does not exist")
        elif f"ADR-{adr.number}" not in successor.meta.get("supersedes", []):
            fail(f"{name}: ADR-{successor.number} does not list it in supersedes")
    elif adr.status not in STATUSES:
        fail(
            f"{name}: status {adr.status!r} is not one of {STATUSES} "
            "or 'superseded by ADR-NNNN'"
        )
    for ref in adr.meta.get("supersedes", []):
        old = adrs.get(ref.removeprefix("ADR-"))
        if old is None or old.status != f"superseded by ADR-{adr.number}":
            fail(f"{name}: supersedes {ref}, whose status does not point back")
    for ref in adr.meta.get("revives", []):
        number = ref.removeprefix("ADR-")
        old = adrs.get(number)
        section = adr.sections.get(f"what changed since adr-{number}", [])
        if old is None or not old.retired:
            fail(f"{name}: revives {ref}, which is not a retired ADR")
        elif not any(line.strip() for line in section):
            fail(
                f"{name}: revives {ref}: add '## What changed since ADR-{number}' "
                "with the new evidence"
            )

    if "decision" not in adr.sections:
        fail(f"{name}: no '## Decision' section")
    if adr.retired:
        why = [v for k, v in adr.sections.items() if k.startswith("why it was ")]
        if not any(line.strip() for lines in why for line in lines):
            fail(f"{name}: retired ADR needs '## Why it was superseded/rejected/...'")
        return

    # In force (or about to be): an agent must be able to act on it.
    decision = "\n".join(adr.sections.get("decision", []))
    if not RFC2119.search(decision):
        fail(f"{name}: Decision has no MUST/SHOULD/MAY rule")
    for section in ("why", "context", "consequences", "confirmation"):
        if section not in adr.sections:
            fail(f"{name}: no '## {section.capitalize()}' section")
    why = " ".join(" ".join(adr.sections.get("why", [])).split())
    if "why" in adr.sections and not 0 < len(why) <= MAX_WHY_CHARS:
        fail(f"{name}: Why has {len(why)} characters; 1 to {MAX_WHY_CHARS}")
    for part, part_text, limit in (
        ("rules", adr.rules_text, MAX_RULE_LINES),
        ("background", adr.background_text, MAX_BACKGROUND_LINES),
    ):
        if (count := len(part_text.splitlines())) > limit:
            fail(f"{name}: {part} of {count} lines; keep them under {limit}")
    if not adr.paths:
        fail(f"{name}: no paths, so it never loads for an agent")
    for pattern in adr.paths:
        if not any(glob_regex(pattern).match(f) for f in files):
            fail(f"{name}: paths glob {pattern!r} matches no file")

    confirmation = "\n".join(adr.sections.get("confirmation", []))
    for module, test in TEST_REF.findall(confirmation):
        source = ROOT / module
        if not source.is_file() or not re.search(
            rf"^(?:async )?def {test}\(", source.read_text(encoding="utf-8"), re.M
        ):
            fail(f"{name}: confirmation cites {module}::{test}, which does not exist")
    if run and adr.status == "accepted":  # a proposal's check may not hold yet
        for block in re.findall(r"```sh\n(.*?)```", confirmation, re.S):
            result = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", confirmation_script(block)],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            # A message, such as grep's "No such file", means that it checked nothing.
            if result.returncode or result.stderr:
                fail(
                    f"{name}: confirmation command failed:\n"
                    f"{block}{result.stdout}{result.stderr}"
                )


def defined_symbols(files: list[str]) -> dict[str, set[str]]:
    """Functions, classes and module-level names of the code, and their files."""
    defined: dict[str, set[str]] = {}
    for name in files:
        if not (name.endswith(".py") and name.startswith(CODE_DIRS)):
            continue
        if not (ROOT / name).is_file():
            continue  # deleted, not yet staged
        tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
        names = [
            node.name
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ]
        for node in tree.body:
            targets = getattr(node, "targets", [getattr(node, "target", None)])
            names += [t.id for t in targets if isinstance(t, ast.Name)]
        for symbol in names:
            defined.setdefault(symbol, set()).add(name)
    return defined


def check_scopes(adrs: dict[str, Adr], files: list[str]) -> None:
    """A file with code a decision names, or that cites it, loads its rules.

    Only names with an underscore count: a plain word in backticks (``check``)
    is rarely the function of that name. A name defined in several files
    (``async_setup_entry``) needs one of them in scope.
    """
    accepted = {n: a for n, a in adrs.items() if a.status == "accepted"}
    scopes = {n: [glob_regex(p) for p in a.paths] for n, a in accepted.items()}
    defined = defined_symbols(files)
    for number, adr in accepted.items():
        decision = " ".join(adr.sections.get("decision", []))
        quoted = " ".join(re.findall(r"`([^`]+)`", decision))
        for symbol in sorted(set(re.findall(r"\w*_\w*", quoted)) & defined.keys()):
            where = sorted(defined[symbol])
            if (number, symbol) in SCOPE_EXCEPTIONS:
                continue
            if not any(r.match(f) for r in scopes[number] for f in where):
                fail(
                    f"{adr.path.name}: names {symbol}, but its paths do not cover "
                    f"{' or '.join(where)}"
                )
    for name in files:
        if not (name.endswith(".py") and name.startswith(CODE_DIRS)):
            continue
        if not (ROOT / name).is_file():
            continue
        for number in sorted(
            set(ADR_REF.findall((ROOT / name).read_text(encoding="utf-8")))
        ):
            if number not in accepted:
                fail(f"{name}: cites ADR-{number}, which is not accepted")
            elif not any(r.match(name) for r in scopes[number]):
                fail(f"{name}: cites ADR-{number}, whose paths do not cover it")


def check_folders(adrs: dict[str, Adr], fix: bool) -> None:
    """Each ADR in the folder its status calls for (only accepted ones load)."""
    for adr in adrs.values():
        folder = folder_for(adr.status)
        if adr.path.parent == folder:
            continue
        target = folder / adr.path.name
        if fix:
            folder.mkdir(parents=True, exist_ok=True)
            moved = subprocess.run(
                ["git", "mv", str(adr.path), str(target)], cwd=ROOT, capture_output=True
            )
            if moved.returncode:
                adr.path.replace(target)
            adr.path = target
        else:
            fail(
                f"{adr.path.relative_to(ROOT)}: status {adr.status!r} belongs in "
                f"{folder.relative_to(ROOT)}/ (--fix)"
            )


def check_parts(adrs: dict[str, Adr], fix: bool) -> None:
    """An accepted ADR as rules and background, any other as one file."""
    used = set()
    for adr in adrs.values():
        if adr.repeated:
            fail(
                f"{adr.path.name}: {', '.join(adr.repeated)} in both the rules and "
                "the background; keep one"
            )
            used.add(adr.path.name)
            continue
        if adr.status == "accepted":
            used.add(adr.path.name)
            sync_file(adr.path, adr.rules_text, fix)
            sync_file(BACKGROUND_DIR / adr.path.name, adr.background_text, fix)
        elif adr.background:  # retired: check_folders moved the rules already
            if fix:
                adr.path.write_text(adr.text, encoding="utf-8")
                adr.background.unlink()
    if BACKGROUND_DIR.is_dir():
        for path in sorted(BACKGROUND_DIR.glob("*.md")):
            if path.name not in used and path.name != "README.md":
                fail(f"{path.relative_to(ROOT)}: background without rules")


def index_text(adrs: dict[str, Adr]) -> str:
    """Accepted ADRs, with links to both files; the rest as links to their lists."""
    rows = [
        "| ADR | Decision | Background | Rules load for |",
        "|---|---|---|---|",
    ]
    for adr in adrs.values():
        if adr.status != "accepted":
            continue
        scope = ", ".join(f"`{p.removeprefix(COMPONENT)}`" for p in adr.paths)
        link = pathlib.Path(os.path.relpath(adr.path, INDEX.parent)).as_posix()
        background = f"[why]({BACKGROUND_DIR.name}/{adr.path.name})"
        rows.append(
            f"| [{adr.number}]({link}) | {adr.short_title} | {background} | {scope} |"
        )
    history = [
        f"[{label} ({count})]({folder.name}/README.md)"
        for label, folder in (("proposed", PROPOSED_DIR), ("superseded", RETIRED_DIR))
        if (count := sum(a.path.parent == folder for a in adrs.values()))
    ]
    if history:
        rows += [
            "",
            "Not in force and not loaded; read only when recording an ADR "
            "(ADR-0029): " + ", ".join(history) + ".",
        ]
    return "\n".join(rows)


def history_readme(adrs: dict[str, Adr], folder: pathlib.Path) -> str | None:
    items = [a for a in adrs.values() if a.path.parent == folder]
    if not items:
        return None
    heading = (
        "Proposed" if folder == PROPOSED_DIR else "Superseded, rejected, deprecated"
    )
    lines = [
        f"# {heading} ADRs",
        "",
        "Not loaded by Claude Code. Agents read this folder only when recording,",
        "superseding or reviving a decision (ADR-0029), and then through",
        "`python3 tests/adr_check.py --history`. Generated by `--fix`.",
        "",
        "| ADR | Decision | Status | Topics |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| [{a.number}]({a.path.name}) | {a.short_title} | {a.status} "
        f"| {', '.join(a.topics)} |"
        for a in items
    ]
    return "\n".join(lines) + "\n"


def sync_file(path: pathlib.Path, wanted: str | None, fix: bool) -> None:
    current = path.read_text(encoding="utf-8") if path.is_file() else None
    if current == wanted:
        return
    if not fix:
        return fail(f"{path.relative_to(ROOT)} is out of date (--fix)")
    if wanted is None:
        path.unlink()
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(wanted, encoding="utf-8")


def check_index(adrs: dict[str, Adr], fix: bool) -> None:
    text = INDEX.read_text(encoding="utf-8")
    start, end = text.find(INDEX_START), text.find(INDEX_END)
    if start < 0 or end < 0:
        fail(f"{INDEX.name}: index markers missing")
    else:
        body = text[: start + len(INDEX_START)] + "\n"
        sync_file(INDEX, body + index_text(adrs) + "\n" + text[end:], fix)
    for folder in (PROPOSED_DIR, RETIRED_DIR):
        sync_file(folder / "README.md", history_readme(adrs, folder), fix)


def topic_map(adrs: dict[str, Adr]) -> str:
    lines = ["---", "paths:", *(f'  - "{p}"' for p in TOPIC_MAP_PATHS), "---", ""]
    lines += [
        "# Accepted ADRs by topic",
        "",
        "Generated by `python3 tests/adr_check.py --fix` from the ADRs' `topics`.",
        "A decision is about a topic and binds its logic in any file. File paths",
        "only make the likely ADRs load by themselves. When you add or move logic",
        "on a topic below, also in a file whose ADRs have loaded, first read the",
        "topic's ADRs that have not: ADR-NNNN is `.claude/rules/adr/NNNN-*.md`; run",
        "`python3 tests/adr_check.py --topic <topic>` for their titles.",
        "",
    ]
    for topic, description in TOPICS.items():
        ids = ", ".join(
            f"ADR-{a.number}"
            for a in adrs.values()
            if a.status == "accepted" and topic in a.topics
        )
        lines.append(f"- **{topic}** ({description}): {ids}")
    return "\n".join(lines) + "\n"


def check_topic_map(adrs: dict[str, Adr], fix: bool) -> None:
    for topic in TOPICS:
        if not any(a.status == "accepted" and topic in a.topics for a in adrs.values()):
            fail(f"topic {topic!r} has no accepted ADR; drop it from TOPICS")
    sync_file(TOPIC_MAP, topic_map(adrs), fix)


def check_references(adrs: dict[str, Adr]) -> None:
    """Instruction files cite accepted ADRs only; every ADR cites real ones."""
    adr_files = {p for a in adrs.values() for p in (a.path, a.background) if p}
    instruction_files = []
    for path in ROOT.rglob("*.md"):
        # Relative: the checkout itself may lie under a .claude/ directory.
        parts = path.relative_to(ROOT).parts
        if ".git" in parts or parts[:2] == (".claude", "worktrees"):
            continue  # worktrees are other checkouts, checked on their own
        if (path.name == "CLAUDE.md" or ".claude" in parts) and path not in adr_files:
            instruction_files.append(path)
    for path in instruction_files:
        for number in ADR_REF.findall(path.read_text(encoding="utf-8")):
            adr = adrs.get(number)
            if adr is None or adr.status != "accepted":
                status = adr.status if adr else "missing"
                fail(f"{path.relative_to(ROOT)}: cites ADR-{number} ({status})")
    for adr in adrs.values():
        for number in ADR_REF.findall(adr.text):
            if number not in adrs:
                fail(f"{adr.path.name}: cites ADR-{number}, which does not exist")


def first_paragraph(lines: list[str], limit: int) -> str:
    out: list[str] = []
    for line in lines:
        if not line.strip():
            if out:
                break
            continue
        out.append(line.strip())
    text = " ".join(out)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def print_history(adrs: dict[str, Adr], topics: list[str]) -> None:
    """Digest of proposed and retired ADRs, so the files need not be opened."""
    shown = [
        a
        for a in adrs.values()
        if a.status != "accepted" and (not topics or set(topics) & set(a.topics))
    ]
    scope = f" for topics {', '.join(topics)}" if topics else ""
    if not shown:
        print(f"No proposed or retired ADRs{scope}.")
        return
    for adr in shown:
        print(f"ADR-{adr.number} [{adr.status}] {adr.short_title}")
        print(f"  topics: {', '.join(adr.topics)}")
        print(f"  decided: {first_paragraph(adr.sections.get('decision', []), 300)}")
        for key, lines in adr.sections.items():
            if key.startswith("why it was "):
                print(f"  {key}: {first_paragraph(lines, 400)}")
        print(
            f"  file (open only if the new decision overlaps): {adr.path.relative_to(ROOT)}"
        )
    if any(a.retired for a in shown):
        print(
            "A decision that re-adopts a rule above is a revival: stop and "
            "challenge it before writing (ADR-0029)."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--fix", action="store_true", help="rewrite generated files, move ADRs"
    )
    parser.add_argument("--no-run", action="store_true", help="skip sh blocks")
    parser.add_argument(
        "--for",
        dest="files",
        nargs="*",
        metavar="FILE",
        help="list the ADRs that load for these",
    )
    parser.add_argument(
        "--topic", dest="topics", nargs="+", metavar="TOPIC", help="list ADRs by topic"
    )
    parser.add_argument(
        "--history", action="store_true", help="digest of proposed and retired ADRs"
    )
    parser.add_argument("--next", action="store_true", help="next free ADR number")
    args = parser.parse_args()

    adrs = load_adrs()
    accepted = [a for a in adrs.values() if a.status == "accepted"]
    if args.next:
        print(f"{max(int(n) for n in adrs) + 1:04d}")
        return 0
    if args.topics:
        unknown = sorted(set(args.topics) - TOPICS.keys())
        if unknown:
            print(f"unknown topic(s) {unknown}; known: {', '.join(TOPICS)}")
            return 1
    if args.history:
        print_history(adrs, args.topics or [])
        return 0
    if args.topics is not None:
        for adr in accepted:
            if set(args.topics) & set(adr.topics):
                print(f"{adr.path.relative_to(ROOT)} {adr.title}")
        return 0
    if args.files is not None:
        covered: set[str] = set()
        for adr in accepted:
            hits = {
                f for f in args.files if any(glob_regex(p).match(f) for p in adr.paths)
            }
            covered |= hits
            if hits:
                print(f"{adr.path.relative_to(ROOT)} {adr.title}")
        for f in args.files:
            if f not in covered:
                print(f"no ADR loads for {f}")
        print("These load by path. Others may bind: check the topics too (--topic).")
        return 0
    files = repo_files()
    for adr in adrs.values():
        check_adr(adr, adrs, files, run=not args.no_run)
    check_folders(adrs, args.fix)
    check_parts(adrs, args.fix)
    check_scopes(adrs, files)
    check_index(adrs, args.fix)
    check_topic_map(adrs, args.fix)
    check_references(adrs)
    print(
        f"ADRs: {len(adrs)} ({len(accepted)} accepted) - "
        + ("ALL PASS" if not FAILURES else f"{len(FAILURES)} FAILURE(S)")
    )
    return 1 if FAILURES else 0


if __name__ == "__main__":
    try:
        code = main()
        sys.stdout.flush()
    except BrokenPipeError:
        # The reader left early (`| grep -q`, `| head`): not an error, and under
        # `pipefail` a traceback here would fail the reader's pipeline.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 1 if FAILURES else 0
    sys.exit(code)
