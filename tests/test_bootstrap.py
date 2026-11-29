"""bootstrap.sh run as a process: a sandboxed HOME, fake tools first on PATH, and a local bare repo in place of GitHub."""
import os
import select
import stat
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "bootstrap.sh"
OWNER = "someone"
# A fake tool that logs its working dir and arguments to $HOME/<name>.log.
LOGGING_TOOL = '#!/bin/bash\necho "$PWD $*" >> "$HOME/NAME.log"\n'


@dataclass(frozen=True)
class Machine:
    root: Path

    @property
    def home(self) -> Path:
        return self.root / "home"

    @property
    def bin(self) -> Path:
        return self.root / "bin"

    @property
    def github(self) -> Path:
        return self.root / "github"

    @property
    def tackOS(self) -> Path:
        return self.home / ".tackOS"

    @property
    def clone(self) -> Path:
        return self.tackOS / "layers/tackOS"

    @property
    def credentials(self) -> Path:
        return self.tackOS / "credentials"

    def log(self, name: str) -> list[str]:
        path = self.home / f"{name}.log"
        return path.read_text().splitlines() if path.exists() else []

    def fake(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_text(f"#!/bin/bash\n{body}\n")
        path.chmod(0o755)

    def logging_fake(self, name: str) -> None:
        path = self.bin / name
        path.write_text(LOGGING_TOOL.replace("NAME", name))
        path.chmod(0o755)

    def env(self) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.{self.github.as_uri()}/.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/",
        }

    def run(self, answers: str = "", args: tuple[str, ...] = (OWNER,)) -> subprocess.CompletedProcess[str]:
        # No controlling terminal, so the script reads the answers from stdin.
        return subprocess.run(["bash", str(SCRIPT), *args], env=self.env(), input=answers, start_new_session=True,
                              capture_output=True, text=True, timeout=60)


    def run_in_terminal(self, answers: str) -> str:
        """As curl | bash runs it: stdin is a pipe, stdout and stderr are a terminal, and the answers are typed there."""
        pid, terminal = os.forkpty()
        if pid == 0:
            os.environ.update(self.env())
            os.execvp("bash", ["bash", "-c", f'true | bash "{SCRIPT}" {OWNER}'])
        os.write(terminal, answers.encode())
        output, deadline = b"", time.time() + 30
        while time.time() < deadline and not os.waitpid(pid, os.WNOHANG)[0]:
            if select.select([terminal], [], [], 0.2)[0]:
                output += os.read(terminal, 4096)
        return output.decode(errors="replace")

# The default agent (claude, installed), the token, then the defaults: the owner as author, no other layers, no Projects.
FIRST_ANSWERS = "\nsecret\n\n\n\n"
OPENCODE_PROMPT = "Read skills/tackOS-sync/SKILL.md and follow it."


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    m = Machine(tmp_path)
    for folder in (m.home, m.bin):
        folder.mkdir()
    upstream = m.github / OWNER / "tackOS"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(upstream)], check=True)
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    (work / "README.md").write_text("tackOS\n")
    for args in (["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "first"],
                 ["push", "-q", str(upstream), "main"]):
        subprocess.run(["git", "-C", str(work), *args], check=True)
    m.fake("uname", "echo Darwin")
    m.fake("node", "exit 0")
    for tool in ("brew", "uv", "claude"):
        m.logging_fake(tool)
    return m


def helpers(machine: Machine) -> list[str]:
    out = subprocess.run(["git", "-C", str(machine.clone), "config", "--local", "--get-all", "credential.helper"],
                         capture_output=True, text=True, check=True).stdout
    return out.split("\n")[:-1]


def test_a_blank_machine_ends_in_claude_running_sync_from_the_tackOS_clone(machine: Machine) -> None:
    result = machine.run(FIRST_ANSWERS)

    assert result.returncode == 0, result.stderr
    assert machine.credentials.read_text() == f"https://{OWNER}:secret@github.com\n"
    assert stat.S_IMODE(machine.credentials.stat().st_mode) == 0o600
    assert (machine.clone / "README.md").read_text() == "tackOS\n"
    assert helpers(machine) == ["", "store --file ~/.tackOS/credentials"]
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_with_no_owner_given_it_asks_for_one(machine: Machine) -> None:
    result = machine.run(f"{OWNER}\n{FIRST_ANSWERS}", args=())

    assert result.returncode == 0, result.stderr
    assert machine.credentials.read_text() == f"https://{OWNER}:secret@github.com\n"
    assert (machine.clone / "README.md").read_text() == "tackOS\n"
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_piped_through_curl_claude_gets_the_terminal_device_not_dev_tty(machine: Machine) -> None:
    # Bun, which Claude Code runs on, fails with EINVAL on /dev/tty on macOS.
    machine.fake("claude", 'tty >> "$HOME/claude.log"')

    machine.run_in_terminal(FIRST_ANSWERS)

    assert (machine.tackOS / "loadout.md").exists()
    assert len(machine.log("claude")) == 1
    assert machine.log("claude")[0].startswith("/dev/tty") and machine.log("claude")[0] != "/dev/tty"


def test_a_second_run_keeps_the_token_and_the_clone_and_asks_for_nothing(machine: Machine) -> None:
    machine.run(FIRST_ANSWERS)
    (machine.clone / "local-note").write_text("kept\n")

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.credentials.read_text() == f"https://{OWNER}:secret@github.com\n"
    assert (machine.clone / "local-note").read_text() == "kept\n"
    assert helpers(machine) == ["", "store --file ~/.tackOS/credentials"]
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"] * 2


def test_on_macOS_missing_tools_are_installed_before_the_clone(machine: Machine) -> None:
    for tool in ("node", "uv", "claude"):
        (machine.bin / tool).unlink()
    template = machine.root / "logging-tool"
    template.write_text(LOGGING_TOOL)
    machine.fake("brew", f'echo "$*" >> "$HOME/brew.log"\n'
                         f'sed "s/NAME/$2/" "{template}" > "{machine.bin}/$2"\nchmod +x "{machine.bin}/$2"')
    installer = machine.root / "claude-installer.sh"
    installer.write_text(f'mkdir -p "$HOME/.local/bin"\nsed "s/NAME/claude/" "{template}" > "$HOME/.local/bin/claude"\n'
                         'chmod +x "$HOME/.local/bin/claude"\n')
    machine.fake("curl", f'[[ "$*" == *claude.ai/install.sh* ]] && cat "{installer}"')

    result = machine.run("\n\n" + FIRST_ANSWERS[1:])

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install node", "install uv"]
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_the_loadout_lists_tackOS_first_then_the_layers_and_Projects_asked_for(machine: Machine) -> None:
    answers = "\nsecret\nDave\ntackOS-layer-base\nhttps://github.com/other/tackOS-layer-x\n\ntackOS-project-p\n\n"

    result = machine.run(answers)

    assert result.returncode == 0, result.stderr
    assert (machine.tackOS / "loadout.md").read_text() == f"""---
author: Dave
layers:
  - url: https://github.com/{OWNER}/tackOS
  - url: https://github.com/{OWNER}/tackOS-layer-base
  - url: https://github.com/other/tackOS-layer-x
projects:
  - url: https://github.com/{OWNER}/tackOS-project-p
agents: [claude]
---
"""


def test_with_every_default_the_loadout_holds_tackOS_alone(machine: Machine) -> None:
    machine.run(FIRST_ANSWERS)

    assert (machine.tackOS / "loadout.md").read_text() == f"""---
author: {OWNER}
layers:
  - url: https://github.com/{OWNER}/tackOS
projects: []
agents: [claude]
---
"""


def test_off_macOS_a_missing_tool_stops_the_run_with_its_install_hint(machine: Machine) -> None:
    machine.fake("uname", "echo Linux")
    (machine.bin / "uv").unlink()

    result = machine.run(FIRST_ANSWERS)

    assert result.returncode == 1
    assert "missing: uv (https://docs.astral.sh/uv/)" in result.stderr
    assert machine.log("brew") == []
    assert not machine.clone.exists()


def test_choosing_opencode_wires_it_and_starts_it_on_sync(machine: Machine) -> None:
    machine.logging_fake("opencode")

    result = machine.run("opencode\n" + FIRST_ANSWERS[1:])

    assert result.returncode == 0, result.stderr
    assert "agents: [opencode]" in (machine.tackOS / "loadout.md").read_text()
    assert machine.log("opencode") == [f"{machine.clone} --prompt {OPENCODE_PROMPT}"]
    assert machine.log("claude") == []


def test_choosing_both_installs_only_the_missing_one_and_starts_claude(machine: Machine) -> None:
    machine.fake("brew", 'echo "$*" >> "$HOME/brew.log"')

    result = machine.run("both\n\n" + FIRST_ANSWERS[1:])

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install opencode"]
    assert "agents: [claude, opencode]" in (machine.tackOS / "loadout.md").read_text()
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_declining_to_install_the_agent_ends_with_the_command_to_run_later(machine: Machine) -> None:
    (machine.bin / "claude").unlink()
    machine.fake("curl", 'echo "$*" >> "$HOME/curl.log"')

    result = machine.run("\nn\n" + FIRST_ANSWERS[1:])

    assert result.returncode == 0, result.stderr
    assert machine.log("curl") == []
    assert (machine.clone / "README.md").exists()
    assert f"cd ~/.tackOS/layers/tackOS && claude /tackOS-sync" in result.stdout


def test_a_second_run_takes_the_agents_from_the_loadout(machine: Machine) -> None:
    machine.logging_fake("opencode")
    machine.run("opencode\n" + FIRST_ANSWERS[1:])

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.log("opencode") == [f"{machine.clone} --prompt {OPENCODE_PROMPT}"] * 2
