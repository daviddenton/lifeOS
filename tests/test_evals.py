"""Each skill eval's sandbox, built as the eval builds it, plans the Harvest its expected-plan.txt holds.

The sandbox is built on a fixed day in UTC, so the plan is the same on every run. TACKOS_APPROVE=1 writes the plan it gets instead."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

TACKOS = Path(__file__).resolve().parent.parent
CASES = sorted(path.parent for path in TACKOS.glob("skills/*/evals/*/case.yaml"))
TODAY = "2026-06-15"


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_an_evals_sandbox_plans_the_harvest_it_expects(case: Path, tmp_path: Path) -> None:
    env = {**os.environ, "SANDBOX_TODAY": TODAY, "TZ": "UTC"}
    subprocess.run(["bash", str(case / "place-files.sh")], cwd=tmp_path, env=env, check=True, capture_output=True)
    home = tmp_path / "home"
    check = home / ".tackOS/layers/tackOS/skills/tackOS-check/check.py"
    sandboxed = {**env, "HOME": str(home), "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}"}
    plan = subprocess.run(["uv", "run", "-q", "--script", str(check), "--harvest-plan", f"{TODAY}T12:00"],
                          cwd=home, env=sandboxed, check=True, capture_output=True, text=True).stdout
    expected = case / "expected-plan.txt"
    if os.environ.get("TACKOS_APPROVE"):
        expected.write_text(plan)
    assert plan == expected.read_text()
