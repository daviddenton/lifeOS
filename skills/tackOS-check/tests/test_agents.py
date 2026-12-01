"""The agent contract: what tackOS promises every agent it wires. Each agent passes it through its own driver."""
from __future__ import annotations

import json
import os
import sqlite3
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from test_check import LOADOUT, MCP_FRAGMENT, Machine, leave_session, skill

Server = dict[str, Any]


class Driver(ABC):
    """How a test reads one agent's wiring on a machine, and leaves things the agent would hold."""
    name: str
    skills: str
    fragment: str
    old_fragment: str

    @abstractmethod
    def rules(self, machine: Machine) -> set[Path]:
        """The AGENTS.md files the agent loads."""

    @abstractmethod
    def slash(self, machine: Machine) -> set[str]:
        """The names the agent offers after /."""

    @abstractmethod
    def server(self, machine: Machine, name: str) -> Server | None:
        """An MCP server the agent starts, in mcp.json's agent-neutral form."""

    @abstractmethod
    def setting(self, machine: Machine, key: str) -> Any:
        """A top-level value in the agent's main config file."""

    @abstractmethod
    def add_owner_setting(self, machine: Machine) -> str:
        """Adds a setting no layer declares, and gives the drift line that names it."""

    @abstractmethod
    def leave_session(self, machine: Machine, session: str, start: datetime, minutes: list[int]) -> None:
        """A session with a message at each minute after start."""

    def skill_links(self, machine: Machine) -> dict[str, Path]:
        folder = machine.home / self.skills
        return {entry.name: Path(os.path.realpath(entry)) for entry in folder.iterdir() if entry.is_symlink()} if folder.is_dir() else {}


def read(machine: Machine, relative: str) -> Any:
    path = machine.home / relative
    return json.loads(path.read_text()) if path.is_file() else {}


class Claude(Driver):
    name = "claude"
    skills = ".claude/skills"
    fragment = "agents/claude/settings.json"
    old_fragment = "config/claude-settings.json"

    def rules(self, machine: Machine) -> set[Path]:
        folder = machine.home / ".claude" / "rules"
        return {Path(os.path.realpath(link)) for link in folder.iterdir() if link.is_symlink()} if folder.is_dir() else set()

    def slash(self, machine: Machine) -> set[str]:
        return set(self.skill_links(machine))

    def server(self, machine: Machine, name: str) -> Server | None:
        entry = read(machine, ".claude.json").get("mcpServers", {}).get(name)
        if entry is None:
            return None
        return {key: value for key, value in entry.items() if key != "type"}

    def setting(self, machine: Machine, key: str) -> Any:
        return read(machine, ".claude/settings.json").get(key)

    def add_owner_setting(self, machine: Machine) -> str:
        machine.write_json(".claude/settings.json", {**read(machine, ".claude/settings.json"), "tui": "fullscreen"})
        return 'drift  ~/.claude/settings.json: tui "fullscreen"'

    def leave_session(self, machine: Machine, session: str, start: datetime, minutes: list[int]) -> None:
        leave_session(machine, session, start, minutes)


class Opencode(Driver):
    name = "opencode"
    skills = ".config/opencode/skills"
    fragment = "agents/opencode/opencode.json"
    old_fragment = "config/opencode.json"
    config = ".config/opencode/opencode.json"

    def rules(self, machine: Machine) -> set[Path]:
        return {Path(entry.replace("~", str(machine.home), 1)) for entry in read(machine, self.config).get("instructions", [])}

    def slash(self, machine: Machine) -> set[str]:
        return set(read(machine, self.config).get("commands", {}))

    def server(self, machine: Machine, name: str) -> Server | None:
        entry = read(machine, self.config).get("mcp", {}).get("servers", {}).get(name)
        if entry is None:
            return None
        if entry["type"] == "local":
            environment = {"env": entry["environment"]} if "environment" in entry else {}
            return {"command": entry["command"][0], "args": entry["command"][1:], **environment}
        return {key: value for key, value in entry.items() if key != "type"}

    def setting(self, machine: Machine, key: str) -> Any:
        return read(machine, self.config).get(key)

    def add_owner_setting(self, machine: Machine) -> str:
        machine.write_json(self.config, {**read(machine, self.config), "theme": "tokyonight"})
        return 'drift  ~/.config/opencode/opencode.json: theme "tokyonight"'

    def leave_session(self, machine: Machine, session: str, start: datetime, minutes: list[int]) -> None:
        path = machine.home / ".local" / "share" / "opencode" / "opencode.db"
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path) as db:
            db.execute("create table if not exists session_message (session_id text, type text, seq integer, data text)")
            db.executemany("insert into session_message values (?, ?, ?, ?)", [
                (session, "user", seq, json.dumps({"time": {"created": int((start + timedelta(minutes=minute)).timestamp() * 1000)}}))
                for seq, minute in enumerate(minutes)])


DRIVERS: list[Driver] = [Claude(), Opencode()]


def name_agents(machine: Machine, *names: str) -> None:
    machine.write(".tackOS/loadouts/default/loadout.md", LOADOUT.replace("agents: [claude, opencode]", f"agents: [{', '.join(names)}]"))


@pytest.fixture(params=DRIVERS, ids=[driver.name for driver in DRIVERS])
def agent(request: pytest.FixtureRequest) -> Driver:
    return request.param


@pytest.fixture
def wired(machine: Machine, agent: Driver) -> Machine:
    """The sound machine with only this agent in the Loadout, synced."""
    name_agents(machine, agent.name)
    assert machine.run("--apply")[0] == 0
    return machine


def test_a_wired_agent_passes_the_check(wired: Machine) -> None:
    code, lines = wired.run()
    assert (code, lines[-2:]) == (0, ["ok    Wiring", "Check: ok"])


def test_every_skill_in_every_layer_reaches_the_agent(wired: Machine, agent: Driver) -> None:
    tackos, work = wired.life / "layers" / "tackOS", wired.life / "layers" / "work"
    wired.write(".tackOS/layers/work/skills/beta/SKILL.md", skill("beta"))

    assert wired.run("--apply")[0] == 0

    assert agent.skill_links(wired) == {
        "alpha": tackos / "skills" / "alpha",
        "recap": tackos / "skills" / "recap",
        "ext": work / "external" / "acme" / ".agents" / "skills" / "ext",
        "beta": work / "skills" / "beta",
    }


def test_every_layers_rules_reach_the_agent_and_leave_with_the_file(wired: Machine, agent: Driver) -> None:
    tackos, work = wired.life / "layers" / "tackOS", wired.life / "layers" / "work"
    assert agent.rules(wired) == {tackos / "AGENTS.md", work / "AGENTS.md"}

    (work / "AGENTS.md").unlink()
    assert wired.run("--apply")[0] == 0

    assert agent.rules(wired) == {tackos / "AGENTS.md"}


def test_a_user_invoked_skill_runs_with_a_slash(wired: Machine, agent: Driver) -> None:
    wired.write(".tackOS/layers/tackOS/skills/check/SKILL.md", skill("check", "user-invocable: true\n"))
    wired.write(".tackOS/layers/tackOS/skills/go/SKILL.md", skill("go", "disable-model-invocation: true\n"))

    assert wired.run("--apply")[0] == 0

    assert {"check", "go", "recap"} <= agent.slash(wired)


LOCAL = {"command": "npx", "args": ["@acme/mcp"], "env": {"MODE": "ro"}}
REMOTE = {"url": "https://example.com/mcp", "headers": {"X-Team": "core"}}


def add_servers(machine: Machine) -> None:
    machine.write_json(".tackOS/layers/work/config/mcp.json", {**MCP_FRAGMENT, "local": LOCAL, "remote": REMOTE})
    assert machine.run("--apply")[0] == 0


def test_a_setting_in_a_layers_agent_fragment_reaches_the_agent(wired: Machine, agent: Driver) -> None:
    wired.write_json(f".tackOS/layers/work/{agent.fragment}", {"tackosProbe": "on"})

    assert wired.run("--apply")[0] == 0

    assert agent.setting(wired, "tackosProbe") == "on"


def test_a_fragment_in_the_old_config_folder_still_applies_and_warns(wired: Machine, agent: Driver) -> None:
    wired.write_json(f".tackOS/layers/work/{agent.old_fragment}", {"tackosProbe": "old"})

    assert wired.run("--apply")[0] == 0
    code, lines = wired.run()

    assert agent.setting(wired, "tackosProbe") == "old"
    assert code == 0
    assert f"warn  Config: ~/.tackOS/layers/work/{agent.old_fragment} is in the old place · fix: move it to {agent.fragment}" in lines


def test_each_mcp_server_reaches_the_agent(wired: Machine, agent: Driver) -> None:
    add_servers(wired)

    assert (agent.server(wired, "local"), agent.server(wired, "remote")) == (LOCAL, REMOTE)

    wired.write_json(".tackOS/layers/work/config/mcp.json", {**MCP_FRAGMENT, "remote": REMOTE})
    assert wired.run("--apply")[0] == 0

    assert (agent.server(wired, "local"), agent.server(wired, "remote")) == (None, REMOTE)


def test_an_agent_dropped_from_the_loadout_is_unwired(wired: Machine, agent: Driver) -> None:
    wired.write(".tackOS/layers/tackOS/skills/go/SKILL.md", skill("go", "disable-model-invocation: true\n"))
    add_servers(wired)
    name_agents(wired, *(driver.name for driver in DRIVERS if driver is not agent))

    assert wired.run("--apply")[0] == 0

    assert (agent.skill_links(wired), agent.rules(wired), agent.server(wired, "local")) == ({}, set(), None)
    assert "go" not in agent.slash(wired)
    assert wired.run("--plan") == (0, ["Plan: nothing to do"])


def test_what_the_owner_adds_to_the_agent_is_drift(wired: Machine, agent: Driver) -> None:
    setting = agent.add_owner_setting(wired)
    (wired.home / agent.skills / "scratch").mkdir()

    code, lines = wired.run("--drift")

    assert code == 0
    assert {setting, f"drift  ~/{agent.skills}/scratch: unmanaged skill"} <= set(lines)


def test_the_report_counts_the_agents_sessions(wired: Machine, agent: Driver) -> None:
    start = datetime.now().astimezone().replace(hour=9, minute=0, second=0, microsecond=0)
    agent.leave_session(wired, "s1", start, [0, 10, 20, 30])
    wired.write(f".tackOS/projects/demo/activity/{start:%Y}/{start.date()}--ann--box.md",
                f"---\ntitle: x\ndate: {start.date()}\nsessions: [{agent.name}:s1]\n---\n")

    assert wired.run("--report") == (0, ["default  1 session   0.5h  100%", "Report: 7 days, 1 session, 0.5h"])
