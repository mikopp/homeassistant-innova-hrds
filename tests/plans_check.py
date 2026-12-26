"""Consistency check for the plan files in ``plans/`` (ADR-0038).

* every plan has a ``## Status`` section and a ``Close:`` step or ``Close``
  heading (text in fenced code blocks does not count)
* a ``Master: plans/<master>.md`` line names an existing plan, and that master
  names the sub-plan's file
* no file in ``plans/`` is over ``MAX_CHARS``; over ``WARN_CHARS`` only warns
* ``plans/todo.md`` is the backlog, not a plan: no Status or Close needed
* every plan file named in a text file of the repository exists (not checked
  in the CHANGELOG, retired ADRs and fenced examples in Markdown;
  placeholders such as ``plans/<feature>.md`` are not names)

Only failures and warnings are printed, to keep the output short for agents.

Run with:  python3 tests/plans_check.py
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WARN_CHARS = 25_000
MAX_CHARS = 40_000
BACKLOG = "todo.md"  # open hardware questions: never closed
# History names plans that have since been deleted.
NOT_SCANNED = ("CHANGELOG.md", "doc/adr/superseded/")

STATUS = re.compile(r"^##\s+Status\b", re.M)
# The step as its own line: [list marker] [status tag] [bold] `Close:`.
CLOSE_STEP = re.compile(
    r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(?:\*{0,2}\[[A-Z_]+\]\*{0,2}\s*)?"
    r"\*{0,2}Close(?::|\*\*:)",
    re.M,
)
# Or a heading, optionally "Step N - Close" (hyphen or en dash).
CLOSE_HEADING = re.compile(r"^#{1,6}\s+(?:Step\s+\d+\s*[-\u2013]\s*)?Close\b", re.M)
MASTER = re.compile(r"^Master:\s*plans/([\w.-]+\.md)", re.M)
# `<`, `*` and `{` are not in the class, so placeholders and globs never match.
PLAN_NAME = re.compile(r"(?<![\w-])plans/([\w.-]+\.md)(?![\w-])")


def strip_fences(text: str) -> str:
    """Drop fenced code blocks, so an example in one never counts."""
    out: list[str] = []
    fence = None
    for line in text.splitlines():
        match = re.match(r"\s*(```|~~~)", line)
        if match and fence is None:
            fence = match.group(1)
        elif match and match.group(1) == fence:
            fence = None
        elif fence is None:
            out.append(line)
    return "\n".join(out)


def check_plans(root: pathlib.Path) -> tuple[list[str], list[str]]:
    """Failures and warnings about the files in ``plans/``."""
    failures: list[str] = []
    warnings: list[str] = []
    for path in sorted((root / "plans").glob("*.md")):
        name = f"plans/{path.name}"
        raw = path.read_text(encoding="utf-8")
        if len(raw) > MAX_CHARS:
            failures.append(f"{name}: {len(raw)} characters, limit {MAX_CHARS}")
        elif len(raw) > WARN_CHARS:
            warnings.append(
                f"{name}: {len(raw)} characters, over {WARN_CHARS}: reduce or split"
            )
        if path.name == BACKLOG:
            continue
        text = strip_fences(raw)
        if not STATUS.search(text):
            failures.append(f"{name}: no '## Status' section")
        if not (CLOSE_STEP.search(text) or CLOSE_HEADING.search(text)):
            failures.append(f"{name}: no 'Close:' step or 'Close' heading")
        master_line = MASTER.search(text)
        if master_line:
            master = root / "plans" / master_line.group(1)
            if master == path or not master.is_file():
                failures.append(
                    f"{name}: Master plans/{master.name} is missing or the plan itself"
                )
            elif path.name not in master.read_text(encoding="utf-8"):
                failures.append(
                    f"{name}: master plans/{master.name} does not name {path.name}"
                )
    return failures, warnings


def check_named_plans(root: pathlib.Path, files: list[str]) -> list[str]:
    """Failures for each named plan file that does not exist."""
    failures: list[str] = []
    for name in files:
        path = root / name
        if name.startswith(NOT_SCANNED) or path.is_symlink() or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary
        if path.suffix == ".md":
            text = strip_fences(text)
        for plan in sorted(set(PLAN_NAME.findall(text))):
            if not (root / "plans" / plan).is_file():
                failures.append(f"{name}: names plans/{plan}, which does not exist")
    return failures


def repo_files(root: pathlib.Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [name for name in result.stdout.split("\0") if name]


def main() -> int:
    failures, warnings = check_plans(ROOT)
    failures += check_named_plans(ROOT, repo_files(ROOT))
    for message in warnings:
        print("  WARN " + message)
    for message in failures:
        print("  FAIL " + message)
    count = len(list((ROOT / "plans").glob("*.md")))
    print(
        f"Plans: {count} - "
        + ("ALL PASS" if not failures else f"{len(failures)} FAILURE(S)")
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
