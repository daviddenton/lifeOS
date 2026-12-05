"""Each skill eval's sandbox, built as the eval builds it, plans the Harvest its expected-plan.txt holds, and the recap's passes every check with no warning.

The sandbox is built on a fixed day in UTC, so the plan is the same on every run. TACKOS_APPROVE=1 writes the plan it gets instead."""
from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

TACKOS = Path(__file__).resolve().parent.parent
CASES = sorted(path.parent for path in TACKOS.glob("skills/*/evals/*/case.yaml"))
TODAY = "2026-06-15"


def sandbox(case: Path, folder: Path) -> Callable[..., subprocess.CompletedProcess[str]]:
    """Builds a case's sandbox in the folder, and gives a runner of check.py in it."""
    env = {**os.environ, "SANDBOX_TODAY": TODAY, "TZ": "UTC"}
    subprocess.run(["bash", str(case / "place-files.sh")], cwd=folder, env=env, check=True, capture_output=True)
    home = folder / "home"
    check = home / ".tackOS/layers/tackOS/skills/tackOS-check/check.py"
    sandboxed = {**env, "HOME": str(home), "PATH": f"{folder / 'bin'}{os.pathsep}{os.environ['PATH']}"}
    return lambda *args: subprocess.run(["uv", "run", "-q", "--script", str(check), *args], check=False, cwd=home, env=sandboxed, capture_output=True, text=True)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_an_evals_sandbox_plans_the_harvest_it_expects(case: Path, tmp_path: Path) -> None:
    plan = sandbox(case, tmp_path)("--harvest-plan", f"{TODAY}T12:00").stdout
    expected = case / "expected-plan.txt"
    if os.environ.get("TACKOS_APPROVE"):
        expected.write_text(plan)
    assert plan == expected.read_text()


def test_the_recap_evals_sandbox_passes_every_check_with_no_warning(tmp_path: Path) -> None:
    check = sandbox(TACKOS / "skills/tackOS-recap/evals/recaps-two-projects-from-four-days", tmp_path)()
    assert [line for line in check.stdout.splitlines() if not line.startswith("ok ")] == ["Check: ok"], check.stdout
