"""The sound machine is built once per run, then copied into each test, since building it is most of a test's time."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from test_check import Machine, sound_machine


@pytest.fixture(scope="session")
def sound_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return sound_machine(tmp_path_factory.mktemp("template")).root


@pytest.fixture
def machine(tmp_path: Path, sound_template: Path) -> Machine:
    """A copy of the sound machine. Its only absolute paths are the gitconfig's remotes rule and the agents' symlinks."""
    shutil.copytree(sound_template, tmp_path, symlinks=True, dirs_exist_ok=True)
    old, new = str(sound_template), str(tmp_path)
    (tmp_path / "gitconfig").write_text((tmp_path / "gitconfig").read_text().replace(old, new))
    for folder in (tmp_path / "home" / ".claude", tmp_path / "home" / ".config", tmp_path / "home" / ".codex", tmp_path / "home" / ".gemini"):
        for link in (path for path in folder.rglob("*") if path.is_symlink()):
            target = os.readlink(link)
            if target.startswith(old):
                link.unlink()
                link.symlink_to(new + target[len(old):])
    return Machine(tmp_path)
