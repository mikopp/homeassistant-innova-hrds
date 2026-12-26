"""tests/plans_check.py: the rules for plan files (ADR-0038).

Pure Python on temporary files; no Home Assistant, no git.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

SCRIPT = pathlib.Path(__file__).with_name("plans_check.py")
SPEC = importlib.util.spec_from_file_location("plans_check", SCRIPT)
plans_check = importlib.util.module_from_spec(SPEC)
sys.modules["plans_check"] = plans_check
SPEC.loader.exec_module(plans_check)

GOOD = "# P\n\n## Status\n\nOpen.\n\n## Steps\n\n1. [TODO] Close: distil, delete.\n"
# Names are joined at run time: the check scans this file for plan names too.
DIR = "plans"


@pytest.fixture
def repo(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / DIR).mkdir()
    return tmp_path


def write(repo: pathlib.Path, name: str, text: str) -> None:
    (repo / name).write_text(text, encoding="utf-8")


def failures(repo: pathlib.Path) -> list[str]:
    return plans_check.check_plans(repo)[0]


def test_a_good_plan_passes(repo):
    write(repo, f"{DIR}/a.md", GOOD)
    assert plans_check.check_plans(repo) == ([], [])


def test_plan_needs_status_and_close(repo):
    write(repo, f"{DIR}/a.md", "# P\n\n- Close the valve.\n")
    found = failures(repo)
    assert len(found) == 2
    assert "Status" in found[0]
    assert "Close" in found[1]


@pytest.mark.parametrize(
    "line",
    [
        "Close: done.",
        "- [DONE] Close: done.",
        "3) **[TODO]** **Close**: done.",
        "### Close",
        "## Step 4 - Close",
        "## Step 4 \u2013 Close",
    ],
)
def test_close_forms(repo, line):
    write(repo, f"{DIR}/a.md", f"## Status\n\n{line}\n")
    assert failures(repo) == []


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_fenced_examples_do_not_count(repo, fence):
    write(repo, f"{DIR}/a.md", f"{fence}\n## Status\nClose: x\n{fence}\n")
    assert len(failures(repo)) == 2


def test_size_warns_then_fails(repo):
    plan = repo / DIR / "a.md"
    plan.write_text(GOOD.ljust(plans_check.WARN_CHARS), encoding="utf-8")
    assert plans_check.check_plans(repo) == ([], [])
    plan.write_text(GOOD.ljust(plans_check.WARN_CHARS + 1), encoding="utf-8")
    found, warnings = plans_check.check_plans(repo)
    assert found == []
    assert len(warnings) == 1
    plan.write_text(GOOD.ljust(plans_check.MAX_CHARS + 1), encoding="utf-8")
    assert len(failures(repo)) == 1


def test_todo_is_exempt_from_status_and_close(repo):
    write(repo, f"{DIR}/todo.md", "# TODO\n")
    assert failures(repo) == []
    write(repo, f"{DIR}/todo.md", "x" * (plans_check.MAX_CHARS + 1))
    assert len(failures(repo)) == 1


def test_sub_plan_needs_a_master_that_names_it(repo):
    write(repo, f"{DIR}/a-part.md", f"Master: {DIR}/a.md\n\n{GOOD}")
    assert "missing" in failures(repo)[0]
    write(repo, f"{DIR}/a.md", GOOD)
    assert "does not name" in failures(repo)[0]
    write(repo, f"{DIR}/a.md", f"{GOOD}\nSub-plan: a-part.md\n")
    assert failures(repo) == []


def test_a_named_plan_must_exist(repo):
    write(repo, f"{DIR}/a.md", GOOD)
    write(repo, "x.py", f"# see {DIR}/a.md and {DIR}/gone.md\n")
    found = plans_check.check_named_plans(repo, ["x.py"])
    assert found == [f"x.py: names {DIR}/gone.md, which does not exist"]


def test_history_examples_and_placeholders_are_not_checked(repo):
    gone = f"{DIR}/gone.md"
    (repo / "doc/adr/superseded").mkdir(parents=True)
    write(repo, "CHANGELOG.md", gone)
    write(repo, "doc/adr/superseded/0001-x.md", gone)
    write(repo, "a.md", f"`{DIR}/<feature>.md`, `{DIR}/*.md`\n```\n{gone}\n```\n")
    files = ["CHANGELOG.md", "doc/adr/superseded/0001-x.md", "a.md", "deleted.md"]
    assert plans_check.check_named_plans(repo, files) == []
