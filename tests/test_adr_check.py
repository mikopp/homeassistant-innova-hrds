"""tests/adr_check.py: dividing ADRs and the scope check (ADR-0046).

Pure Python on temporary files; no Home Assistant, no git.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

SCRIPT = pathlib.Path(__file__).with_name("adr_check.py")
SPEC = importlib.util.spec_from_file_location("adr_check", SCRIPT)
adr_check = importlib.util.module_from_spec(SPEC)
sys.modules["adr_check"] = adr_check
SPEC.loader.exec_module(adr_check)

HUB = "custom_components/innova_hrds/hub.py"
LIMITS = "custom_components/innova_hrds/limits.py"
NAME = "9001-read-in-small-blocks.md"
ADR = f"""---
status: accepted
date: 2027-01-01
decision-makers: someone
topics: [modbus-reads]
paths:
  - "{HUB}"
---

# ADR-9001: Read in small blocks

## Decision

- The hub MUST read with `_read_blocks`.

```
## not a heading
```

## Why

The gateway never answers a large read.

## Context

Seen on the real unit.

## Consequences

- Good: it works.

## Confirmation

- By eye.
"""


@pytest.fixture
def repo(tmp_path, monkeypatch):
    folders = {
        "ACCEPTED_DIR": ".claude/rules/adr",
        "BACKGROUND_DIR": "doc/adr/accepted",
        "PROPOSED_DIR": "doc/adr/proposed",
        "RETIRED_DIR": "doc/adr/superseded",
    }
    monkeypatch.setattr(adr_check, "ROOT", tmp_path)
    monkeypatch.setattr(adr_check, "FAILURES", [])
    for constant, folder in folders.items():
        (tmp_path / folder).mkdir(parents=True)
        monkeypatch.setattr(adr_check, constant, tmp_path / folder)
    write(tmp_path, HUB, "def _read_blocks():\n    pass\n")
    write(tmp_path, LIMITS, "C_MAX_BLOCK = 10\n")
    return tmp_path


def write(repo: pathlib.Path, name: str, text: str) -> pathlib.Path:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def rules(repo: pathlib.Path) -> pathlib.Path:
    return repo / ".claude/rules/adr" / NAME


def background(repo: pathlib.Path) -> pathlib.Path:
    return repo / "doc/adr/accepted" / NAME


def check(fix: bool = False) -> list[str]:
    """The failures of one run over the files and scopes."""
    adr_check.FAILURES.clear()
    adrs = adr_check.load_adrs()
    for adr in adrs.values():
        adr_check.check_adr(adr, adrs, [HUB, LIMITS], run=False)
    adr_check.check_folders(adrs, fix)
    adr_check.check_parts(adrs, fix)
    adr_check.check_scopes(adrs, [HUB, LIMITS])
    return list(adr_check.FAILURES)


@pytest.fixture
def divided(repo):
    write(repo, f".claude/rules/adr/{NAME}", ADR)
    check(fix=True)
    assert check() == []
    return repo


def test_fix_divides_an_accepted_adr(divided):
    loaded, on_demand = rules(divided).read_text(), background(divided).read_text()
    assert "MUST read with" in loaded and "## not a heading" in loaded
    assert "## Why" in loaded and f"doc/adr/accepted/{NAME}" in loaded
    assert "## Context" not in loaded
    assert "Seen on the real unit." in on_demand and "## Confirmation" in on_demand
    assert "MUST" not in on_demand


def test_fix_joins_a_retired_adr_and_loses_nothing(divided):
    path = rules(divided)
    path.write_text(path.read_text().replace("accepted", "rejected", 1))
    check(fix=True)
    assert not path.exists() and not background(divided).exists()
    joined = divided / "doc/adr/superseded" / NAME
    assert joined.read_text() == ADR.replace("accepted", "rejected", 1)


def test_rules_need_a_background(divided):
    background(divided).unlink()
    assert any("doc/adr/accepted" in f for f in check())


def test_background_needs_rules(divided):
    rules(divided).unlink()
    assert any("background without rules" in f for f in check())


def test_background_in_the_rules_fails_and_is_moved(divided):
    with rules(divided).open("a") as file:
        file.write("\n## More information\n\nA link.\n")
    assert any("out of date" in f for f in check())
    check(fix=True)
    assert check() == []
    assert "A link." in background(divided).read_text()


def test_a_section_in_both_files_is_never_resolved_by_fix(divided):
    with rules(divided).open("a") as file:
        file.write("\n## Context\n\nSomething else.\n")
    assert any("Context in both" in f for f in check(fix=True))
    assert "Something else." in rules(divided).read_text()
    assert "Seen on the real unit." in background(divided).read_text()


@pytest.mark.parametrize("why", ["", "x" * 301])
def test_why_is_short_and_not_empty(repo, why):
    text = ADR.replace("The gateway never answers a large read.", why)
    write(repo, f".claude/rules/adr/{NAME}", text)
    assert any("Why has" in f for f in check())


def test_why_is_required(repo):
    text = ADR.replace("## Why\n\nThe gateway never answers a large read.\n\n", "")
    write(repo, f".claude/rules/adr/{NAME}", text)
    assert any("no '## Why' section" in f for f in check())


def test_rules_have_a_size_limit(repo):
    text = ADR.replace("## Why", "- MUST.\n" * 70 + "\n## Why")
    write(repo, f".claude/rules/adr/{NAME}", text)
    assert any("rules of" in f for f in check())


@pytest.mark.parametrize(
    ("block", "passes"),
    [
        ("! grep -q 99 {limits}\ntrue\n", True),
        ("! grep -q 10 {limits}\n", False),
        ("! grep -q 10 {limits}\ntrue\n", False),
        ("! grep 10 {limits} |\n  grep -q MAX\ntrue\n", False),
        ("! grep -q \\\n  10 {limits}  # why\ntrue\n", False),
        # Nothing to search is no proof.
        ("! grep -q 99 gone.py\ntrue\n", False),
    ],
)
def test_each_confirmation_command_can_fail(divided, block, passes):
    path = background(divided)
    shell = f"```sh\n{block.format(limits=LIMITS)}```\n"
    path.write_text(path.read_text() + "\n" + shell)
    adr_check.FAILURES.clear()
    adrs = adr_check.load_adrs()
    for adr in adrs.values():
        adr_check.check_adr(adr, adrs, [HUB, LIMITS], run=True)
    assert (adr_check.FAILURES == []) is passes, adr_check.FAILURES


def test_paths_must_cover_a_symbol_the_decision_names(divided, monkeypatch):
    path = rules(divided)
    path.write_text(path.read_text().replace("`_read_blocks`", "`C_MAX_BLOCK`"))
    found = check()
    assert len(found) == 1 and "C_MAX_BLOCK" in found[0] and LIMITS in found[0]
    monkeypatch.setitem(
        adr_check.SCOPE_EXCEPTIONS, ("9001", "C_MAX_BLOCK"), "only mentioned"
    )
    assert check() == []


def test_paths_must_cover_a_file_that_cites_the_adr(divided):
    write(divided, LIMITS, "# ADR-9001\nC_MAX_BLOCK = 10\n")
    assert any("whose paths do not cover it" in f for f in check())


def test_code_cites_accepted_adrs_only(divided):
    write(divided, HUB, "# ADR-9002\ndef _read_blocks():\n    pass\n")
    assert any("ADR-9002, which is not accepted" in f for f in check())
