"""bootstrap.sh run as a process: a sandboxed HOME, fake tools first on PATH, and local bare repos in place of GitHub."""
import getpass
import os
import pty
import select
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "bootstrap.sh"
DEFAULT_TACKOS = "https://github.com/tackOS-dev/tackOS"
FORK = "https://github.com/someone/tackOS"
OPENCODE_PROMPT = "Read skills/tackOS-sync/SKILL.md and follow it."
# A fake tool that logs its working dir and arguments to $HOME/<name>.log.
LOGGING_TOOL = '#!/bin/bash\necho "$PWD $*" >> "$HOME/NAME.log"\n'


def answers(tackOS: str = "", agents: str = "", installs: tuple[str, ...] = (), token: str = "secret", author: str = "",
            name: str = "", layers: tuple[str, ...] = (), read_only: tuple[str, ...] | None = None, projects: tuple[str, ...] = (),
            version: str | None = None) -> str:
    """The lines typed at each question, in the order the script asks them. An empty answer takes the default.
    version answers the tackOS version question, asked only when the repo has version tags.
    read_only answers the read-only question for tackOS (not asked when it is pinned to a tag), then for each layer."""
    pinned = version is not None and version != "main"
    read_only = ("",) * (len(layers) + (0 if pinned else 1)) if read_only is None else read_only
    lines = [tackOS, *([] if version is None else [version]), agents, *installs, token, author, name, *layers, "", *read_only, *projects, ""]
    return "".join(f"{line}\n" for line in lines)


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
        return self.tackOS / "loadouts/default/credentials"

    def loadout(self) -> str:
        return (self.tackOS / "loadouts/default/loadout.md").read_text()

    def author(self) -> str:
        return (self.tackOS / "author").read_text()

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

    def publish(self, url: str, readme: str) -> None:
        upstream = self.github / url.removeprefix("https://github.com/")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(upstream)], check=True)
        work = self.root / "work" / upstream.parent.name
        subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
        (work / "README.md").write_text(readme)
        for args in (["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "first"],
                     ["push", "-q", str(upstream), "main"]):
            subprocess.run(["git", "-C", str(work), *args], check=True)

    def tag(self, url: str, *tags: str) -> None:
        upstream = self.github / url.removeprefix("https://github.com/")
        work = self.root / "work" / upstream.parent.name
        """Each tag on a commit of its own, in the order given, so a checkout shows which one it is at."""
        identity = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "tag.gpgSign=false"]
        for tag in tags:
            subprocess.run(["git", "-C", str(work), *identity, "commit", "-q", "--allow-empty", "-m", tag], check=True)
            subprocess.run(["git", "-C", str(work), *identity, "tag", "-a", "-m", tag, tag], check=True)
        subprocess.run(["git", "-C", str(work), "push", "-q", str(upstream), "main", "--tags"], check=True)

    def env(self) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "PATH": f"{self.bin}:/usr/bin:/bin",
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.{self.github.as_uri()}/.insteadOf",
            "GIT_CONFIG_VALUE_0": "https://github.com/",
        }

    def run(self, typed: str = "") -> subprocess.CompletedProcess[str]:
        # No controlling terminal, so the script reads the answers from stdin.
        return subprocess.run(["bash", str(SCRIPT)], env=self.env(), input=typed, start_new_session=True,
                              check=False, capture_output=True, text=True, timeout=60)

    def run_in_terminal(self, typed: str) -> str:
        """As curl | bash runs it: stdin is a pipe, stdout and stderr are a terminal, and the answers are typed there."""
        terminal, device = pty.openpty()
        # subprocess forks safely in a multi-threaded runner (pytest-xdist), where os.forkpty may deadlock;
        # the wrapper makes the pty the child's controlling terminal, as forkpty did, then runs the script.
        wrapper = ("import fcntl, os, sys, termios; fcntl.ioctl(0, termios.TIOCSCTTY, 0); "
                   "os.execvp('bash', ['bash', '-c', 'true | bash \"' + sys.argv[1] + '\"'])")
        child = subprocess.Popen([sys.executable, "-c", wrapper, str(SCRIPT)], env=self.env(), start_new_session=True,
                                 stdin=device, stdout=device, stderr=device)
        os.close(device)
        os.write(terminal, typed.encode())
        output, deadline = b"", time.time() + 30
        while time.time() < deadline and child.poll() is None:
            if select.select([terminal], [], [], 0.2)[0]:
                try:
                    output += os.read(terminal, 4096)
                except OSError:
                    # Linux raises EIO on a pty whose child has closed it, where macOS reads end of file.
                    break
        while select.select([terminal], [], [], 0.2)[0]:
            try:
                chunk = os.read(terminal, 4096)
            except OSError:
                break
            if not chunk:
                break
            output += chunk
        os.close(terminal)
        return output.decode(errors="replace")


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    m = Machine(tmp_path)
    for folder in (m.home, m.bin):
        folder.mkdir()
    m.publish(DEFAULT_TACKOS, "tackOS\n")
    m.fake("uname", "echo Darwin")
    m.fake("node", "exit 0")
    for tool in ("brew", "uv", "claude"):
        m.logging_fake(tool)
    return m


def helpers(machine: Machine) -> list[str]:
    out = subprocess.run(["git", "-C", str(machine.clone), "config", "--local", "--get-all", "credential.helper"],
                         capture_output=True, text=True, check=True).stdout
    return out.split("\n")[:-1]


def origin(machine: Machine) -> str:
    return subprocess.run(["git", "-C", str(machine.clone), "remote", "get-url", "origin"],
                          capture_output=True, text=True, check=True).stdout.strip()


def test_a_blank_machine_ends_in_claude_running_sync_from_the_tackOS_clone(machine: Machine) -> None:
    result = machine.run(answers())

    assert result.returncode == 0, result.stderr
    assert machine.credentials.read_text() == "https://tackOS:secret@github.com\n"
    assert stat.S_IMODE(machine.credentials.stat().st_mode) == 0o600
    assert (machine.clone / "README.md").read_text() == "tackOS\n"
    assert origin(machine) == DEFAULT_TACKOS
    assert helpers(machine) == ["", "store --file ~/.tackOS/loadouts/default/credentials"]
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_a_fork_given_as_the_tackOS_repo_is_cloned_and_leads_the_loadout(machine: Machine) -> None:
    machine.publish(FORK, "fork\n")

    result = machine.run(answers(tackOS=FORK))

    assert result.returncode == 0, result.stderr
    assert (machine.clone / "README.md").read_text() == "fork\n"
    assert origin(machine) == FORK
    assert f"layers:\n  - url: {FORK}\n" in machine.loadout()


def test_piped_through_curl_claude_gets_the_terminal_device_not_dev_tty(machine: Machine) -> None:
    # Bun, which Claude Code runs on, fails with EINVAL on /dev/tty on macOS.
    machine.fake("claude", 'tty >> "$HOME/claude.log"')

    machine.run_in_terminal(answers())

    assert (machine.tackOS / "loadouts/default/loadout.md").exists()
    assert len(machine.log("claude")) == 1
    # The terminal's own device: /dev/ttysNNN on macOS, /dev/pts/N on Linux.
    assert machine.log("claude")[0].startswith(("/dev/tty", "/dev/pts/")) and machine.log("claude")[0] != "/dev/tty"


def test_a_second_run_keeps_the_token_and_the_clone_and_asks_for_nothing(machine: Machine) -> None:
    machine.run(answers())
    (machine.clone / "local-note").write_text("kept\n")

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.credentials.read_text() == "https://tackOS:secret@github.com\n"
    assert (machine.clone / "local-note").read_text() == "kept\n"
    assert helpers(machine) == ["", "store --file ~/.tackOS/loadouts/default/credentials"]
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

    result = machine.run(answers(installs=("",)))

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install node", "install uv"]
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_the_loadout_lists_tackOS_first_then_the_layers_and_Projects_asked_for(machine: Machine) -> None:
    typed = answers(author="Dave", layers=("https://github.com/someone/tackOS-layer-base", "https://github.com/other/tackOS-layer-x"),
                    projects=("https://github.com/someone/tackOS-project-p",))

    result = machine.run(typed)

    assert result.returncode == 0, result.stderr
    assert machine.author() == "Dave\n"
    assert machine.loadout() == f"""---
layers:
  - url: {DEFAULT_TACKOS}
  - url: https://github.com/someone/tackOS-layer-base
  - url: https://github.com/other/tackOS-layer-x
projects:
  - url: https://github.com/someone/tackOS-project-p
agents: [claude]
---
"""


def test_a_repo_given_without_its_url_is_refused(machine: Machine) -> None:
    result = machine.run(answers(layers=("tackOS-layer-base", "https://github.com/someone/tackOS-layer-base")))

    assert result.returncode == 0, result.stderr
    assert "Give the full URL" in result.stderr
    assert "\n  - url: https://github.com/someone/tackOS-layer-base\nprojects" in machine.loadout()
    assert "  - url: tackOS-layer-base" not in machine.loadout()


def test_each_layer_answered_read_only_is_marked_so_in_the_loadout(machine: Machine) -> None:
    typed = answers(layers=("https://github.com/someone/tackOS-layer-base",), read_only=("y", "n"))

    result = machine.run(typed)

    assert result.returncode == 0, result.stderr
    assert f"""layers:
  - url: {DEFAULT_TACKOS}
    read-only: true
  - url: https://github.com/someone/tackOS-layer-base
projects: []""" in machine.loadout()


def test_with_every_default_the_loadout_holds_tackOS_alone(machine: Machine) -> None:
    machine.run(answers())

    assert machine.author() == f"{getpass.getuser()}\n"
    assert machine.loadout() == f"""---
layers:
  - url: {DEFAULT_TACKOS}
projects: []
agents: [claude]
---
"""


def test_off_macOS_a_missing_tool_stops_the_run_with_its_install_hint(machine: Machine) -> None:
    machine.fake("uname", "echo Linux")
    (machine.bin / "uv").unlink()

    result = machine.run(answers())

    assert result.returncode == 1
    assert "missing: uv (https://docs.astral.sh/uv/)" in result.stderr
    assert machine.log("brew") == []
    assert not machine.clone.exists()


def test_choosing_opencode_wires_it_and_starts_it_on_sync(machine: Machine) -> None:
    machine.logging_fake("opencode")

    result = machine.run(answers(agents="opencode"))

    assert result.returncode == 0, result.stderr
    assert "agents: [opencode]" in machine.loadout()
    assert machine.log("opencode") == [f"{machine.clone} --prompt {OPENCODE_PROMPT}"]
    assert machine.log("claude") == []


def test_choosing_two_agents_installs_only_the_missing_one_and_starts_the_first(machine: Machine) -> None:
    machine.fake("brew", 'echo "$*" >> "$HOME/brew.log"')

    result = machine.run(answers(agents="claude opencode", installs=("",)))

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install opencode"]
    assert "agents: [claude, opencode]" in machine.loadout()
    assert machine.log("claude") == [f"{machine.clone} /tackOS-sync"]


def test_declining_to_install_the_agent_ends_with_the_command_to_run_later(machine: Machine) -> None:
    (machine.bin / "claude").unlink()
    machine.fake("curl", 'echo "$*" >> "$HOME/curl.log"')

    result = machine.run(answers(installs=("n",)))

    assert result.returncode == 0, result.stderr
    assert machine.log("curl") == []
    assert (machine.clone / "README.md").exists()
    assert "cd ~/.tackOS/layers/tackOS && claude /tackOS-sync" in result.stdout


def test_a_second_run_takes_the_tackOS_repo_and_the_agents_from_the_loadout(machine: Machine) -> None:
    machine.publish(FORK, "fork\n")
    machine.logging_fake("opencode")
    machine.run(answers(tackOS=FORK, agents="opencode"))

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert origin(machine) == FORK
    assert machine.log("opencode") == [f"{machine.clone} --prompt {OPENCODE_PROMPT}"] * 2


def test_a_first_run_makes_default_the_active_loadout_and_logs_it(machine: Machine) -> None:
    machine.run(answers())

    assert (machine.tackOS / "loadouts/active").read_text() == "default\n"
    log = (machine.tackOS / "loadouts/switches.log").read_text().splitlines()
    assert len(log) == 1 and log[0].endswith(" default")


def test_a_rerun_reads_a_default_loadout_whose_lists_are_not_indented(machine: Machine) -> None:
    machine.publish(FORK, "fork\n")
    default = machine.tackOS / "loadouts/default/loadout.md"
    default.parent.mkdir(parents=True)
    default.write_text(f"---\nlayers:\n- url: {FORK}\nprojects: []\nagents: [claude]\n---\n")
    machine.credentials.write_text("https://tackOS:secret@github.com\n")

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert origin(machine) == FORK


def test_the_first_loadout_takes_the_name_given_and_a_rerun_reads_it(machine: Machine) -> None:
    machine.publish(FORK, "fork\n")
    machine.logging_fake("opencode")
    machine.run(answers(tackOS=FORK, agents="opencode", name="dev"))

    assert (machine.tackOS / "loadouts/active").read_text() == "dev\n"
    assert (machine.tackOS / "loadouts/switches.log").read_text().endswith(" dev\n")
    assert f"layers:\n  - url: {FORK}\n" in (machine.tackOS / "loadouts/dev/loadout.md").read_text()
    assert not (machine.tackOS / "loadouts/default").exists()
    assert (machine.tackOS / "loadouts/dev/credentials").read_text() == "https://tackOS:secret@github.com\n"

    result = machine.run()

    assert result.returncode == 0, result.stderr
    assert machine.log("opencode") == [f"{machine.clone} --prompt {OPENCODE_PROMPT}"] * 2


def test_a_tackOS_with_version_tags_is_pinned_to_the_latest_by_default(machine: Machine) -> None:
    machine.tag(DEFAULT_TACKOS, "v1.9.0", "v1.10.0", "nightly")

    result = machine.run(answers(version=""))

    assert result.returncode == 0, result.stderr
    assert f"layers:\n  - url: {DEFAULT_TACKOS}\n    ref: refs/tags/v1.10.0\nprojects" in machine.loadout()
    at = lambda rev: subprocess.run(["git", "-C", str(machine.clone), "rev-parse", rev], check=False, capture_output=True, text=True).stdout.strip()
    assert at("HEAD") == at("v1.10.0^{commit}") != at("main")
    assert subprocess.run(["git", "-C", str(machine.clone), "symbolic-ref", "-q", "HEAD"], check=False).returncode != 0


def test_answering_main_follows_the_default_branch(machine: Machine) -> None:
    machine.tag(DEFAULT_TACKOS, "v1.0.0")

    result = machine.run(answers(version="main"))

    assert result.returncode == 0, result.stderr
    assert f"layers:\n  - url: {DEFAULT_TACKOS}\nprojects" in machine.loadout()
    assert subprocess.run(["git", "-C", str(machine.clone), "symbolic-ref", "--short", "HEAD"],
                          check=False, capture_output=True, text=True).stdout.strip() == "main"


def test_choosing_codex_installs_its_cask_and_starts_it_on_sync(machine: Machine) -> None:
    machine.logging_fake("codex")
    staged = (machine.bin / "codex").rename(machine.home / "codex.staged")
    machine.fake("brew", f'echo "$*" >> "$HOME/brew.log"; cp "{staged}" "{machine.bin / "codex"}"')

    result = machine.run(answers(agents="codex", installs=("",)))

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install --cask codex"]
    assert "agents: [codex]" in machine.loadout()
    assert machine.log("codex") == [f"{machine.clone} {OPENCODE_PROMPT}"]


def test_choosing_antigravity_installs_its_cli_and_starts_agy_on_sync(machine: Machine) -> None:
    machine.logging_fake("agy")
    staged = (machine.bin / "agy").rename(machine.home / "agy.staged")
    machine.fake("brew", f'echo "$*" >> "$HOME/brew.log"; cp "{staged}" "{machine.bin / "agy"}"')

    result = machine.run(answers(agents="antigravity", installs=("",)))

    assert result.returncode == 0, result.stderr
    assert machine.log("brew") == ["install --cask antigravity-cli"]
    assert "agents: [antigravity]" in machine.loadout()
    assert machine.log("agy") == [f"{machine.clone} -i {OPENCODE_PROMPT}"]


def test_an_unknown_agent_is_asked_again(machine: Machine) -> None:
    machine.logging_fake("codex")

    result = machine.run(answers(agents="cursor\ncodex"))

    assert result.returncode == 0, result.stderr
    assert "Answer with claude, opencode, codex or antigravity, separated by spaces." in result.stderr
    assert "agents: [codex]" in machine.loadout()
