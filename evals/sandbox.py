"""The machine a tackOS eval runs on: a home under ./home, its fake commands under ./bin and its remotes under ./remotes.

A case's make-fixtures.py imports this and writes only its scenario. Days count back from today, or from SANDBOX_TODAY when it is set,
and session and tool ids follow from the scenario, so the same scenario on the same day gives the same files."""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import subprocess
import uuid
from itertools import count
from typing import Any

ROOT = pathlib.Path('home').resolve()
REMOTES = pathlib.Path('remotes').resolve()
AUTHOR, MACHINE = 'tester', 'evalbox'
PROJECTS_URL = 'https://example.invalid/tester/tackOS-project-'
LAYERS_URL = 'https://github.com/tackOS-dev/'
CREDENTIALS = '.tackOS/loadouts/default/credentials'
TODAY = dt.date.fromisoformat(os.environ['SANDBOX_TODAY']) if os.environ.get('SANDBOX_TODAY') else dt.date.today()
ENV = dict(os.environ, HOME=str(ROOT), GIT_CONFIG_NOSYSTEM='1', PATH=f"{pathlib.Path('bin').resolve()}{os.pathsep}{os.environ['PATH']}")

Turn = tuple[dt.date, int, int, str, Any]


def day(n: int) -> dt.date:
    """The day n days before today."""
    return TODAY - dt.timedelta(days=n)


def write(relative: str, text: str) -> pathlib.Path:
    """A file under the sandbox's home."""
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def git(*args: str, cwd: pathlib.Path) -> None:
    subprocess.run(['git', *args], cwd=cwd, env=ENV, check=True, capture_output=True)


def machine() -> None:
    """The machine's name, its git identity, the tackOS author, the Loadout's credentials and the shell profile.

    git reaches a published Project's or layer's https origin in ./remotes."""
    for name in ('scutil', 'hostname'):
        command = pathlib.Path('bin', name)
        command.parent.mkdir(exist_ok=True)
        command.write_text(f'#!/bin/sh\necho {MACHINE}\n')
        command.chmod(0o755)
    write('.gitconfig', '[user]\n\tname = Tester\n\temail = tester@example.invalid\n[init]\n\tdefaultBranch = main\n'
                        f'[url "file://{REMOTES}/"]\n\tinsteadOf = {PROJECTS_URL}\n\tinsteadOf = {LAYERS_URL}\n')
    write('.tackOS/author', f'{AUTHOR}\n')
    write(CREDENTIALS, '').chmod(0o600)
    write('.zshrc', 'export OPENCODE_DISABLE_CLAUDE_CODE=1\n')


def loadout(body: str, name: str = 'default') -> None:
    """A Loadout file, from the YAML between its frontmatter fences."""
    write(f'.tackOS/loadouts/{name}/loadout.md', f'---\n{body.strip()}\n---\n')


def layer(name: str, rules: str) -> None:
    """A layer folder with its AGENTS.md."""
    write(f'.tackOS/layers/{name}/AGENTS.md', rules)


def project(name: str, about: str, repos: tuple[str, ...] = (), dirs: tuple[str, ...] = (), empty_log: bool = False) -> pathlib.Path:
    """A Project folder with its definition; an empty log holds only activity/.keep."""
    lines = [*([f'repos: [{", ".join(repos)}]'] if repos else []), *([f'dirs: [{", ".join(dirs)}]'] if dirs else [])]
    path = write(f'.tackOS/projects/{name}/project.md', f'---\nproject: {name}\n' + ''.join(f'{line}\n' for line in lines) + f'---\n\n{about}\n')
    if empty_log:
        write(f'.tackOS/projects/{name}/activity/.keep', '')
    return path.parent


def day_entry(name: str, on: dt.date, body: str, repos: tuple[str, ...] = (), sessions: tuple[str, ...] = ('claude:fixture',)) -> pathlib.Path:
    """This author and machine's Day Entry for a day of a Project."""
    return write(f'.tackOS/projects/{name}/activity/{on.year}/{on}--{AUTHOR}--{MACHINE}.md', f"""---
title: {on} {AUTHOR}@{MACHINE}
type: activity
project: {name}
date: {on}
author: {AUTHOR}
machine: {MACHINE}
agents: [claude]
repos: [{', '.join(repos)}]
sessions: [{', '.join(sessions)}]
---

{body.strip()}
""")


def publish(name: str) -> None:
    """Commits a Project's folder and pushes it to its bare remote, ./remotes/<name>.git, as sync sets a Project up."""
    _push(ROOT / '.tackOS/projects' / name, f'{PROJECTS_URL}{name}', name)


def publish_layer() -> None:
    """Commits the tackOS layer and pushes it to its bare remote, ./remotes/tackOS.git, as the Loadout lists it."""
    _push(ROOT / '.tackOS/layers/tackOS', f'{LAYERS_URL}tackOS', 'tackOS')


def _push(folder: pathlib.Path, origin: str, name: str) -> None:
    REMOTES.mkdir(exist_ok=True)
    git('init', '--bare', '-q', str(REMOTES / f'{name}.git'), cwd=REMOTES)
    git('init', '-q', cwd=folder)
    git('add', '.', cwd=folder)
    git('commit', '-q', '-m', f'Seed {name}', cwd=folder)
    git('remote', 'add', 'origin', origin, cwd=folder)
    git('config', '--local', '--add', 'credential.helper', '', cwd=folder)
    git('config', '--local', '--add', 'credential.helper', f'store --file ~/{CREDENTIALS}', cwd=folder)
    git('push', '-q', '-u', 'origin', 'main', cwd=folder)


def wire() -> None:
    """Links the Loadout's skills and rules into each agent, and writes their config, as sync does."""
    subprocess.run(['uv', 'run', '-q', '--script', str(ROOT / '.tackOS/layers/tackOS/skills/tackOS-check/check.py'), '--apply'],
                   cwd=ROOT, env=ENV, check=True, capture_output=True)


def clone(relative: str, origin: str, commit: bool = True) -> pathlib.Path:
    """A git clone of the files already under that folder, with that origin; commit makes its first commit."""
    folder = ROOT / relative
    folder.mkdir(parents=True, exist_ok=True)
    git('init', '-q', cwd=folder)
    if commit:
        git('add', '.', cwd=folder)
        git('commit', '-q', '-m', 'Initial', cwd=folder)
    git('remote', 'add', 'origin', origin, cwd=folder)
    return folder


_calls = count(1)


def tool(name: str, **given: Any) -> dict[str, Any]:
    """A Claude tool call, with the next id."""
    return {'type': 'tool_use', 'id': f'toolu_{next(_calls)}', 'name': name, 'input': given}


def result(call: dict[str, Any], text: str, error: bool = False) -> list[dict[str, Any]]:
    """The result of a tool call, as the next user record's content."""
    return [{'type': 'tool_result', 'tool_use_id': call['id'], 'content': text, 'is_error': error}]


def text(words: str) -> dict[str, Any]:
    return {'type': 'text', 'text': words}


def _instant(on: dt.date, hour: int, minute: int) -> str:
    return dt.datetime(on.year, on.month, on.day, hour, minute).astimezone().astimezone(dt.UTC).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def session(cwd: pathlib.Path, turns: list[Turn], branch: str = 'main', sidechain: bool = False) -> str:
    """A Claude transcript launched in a dir, one record per (day, hour, minute, user or assistant, content) turn; gives its id."""
    folder = '-' + str(cwd.relative_to(ROOT)).replace('/', '-')
    sid = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{folder}|{_instant(*turns[0][:3])}|{sidechain}'))
    ids = [str(uuid.uuid5(uuid.UUID(sid), str(index))) for index in range(len(turns))]
    records = [{'type': kind, 'uuid': ids[index], 'parentUuid': ids[index - 1] if index else None, 'isSidechain': sidechain,
                'timestamp': _instant(on, hour, minute), 'cwd': str(cwd), 'gitBranch': branch, 'sessionId': sid, 'version': '2.1.0',
                'message': {'role': kind, 'content': content}}
               for index, (on, hour, minute, kind, content) in enumerate(turns)]
    write(f'.claude/projects/{folder}/{sid}.jsonl', '\n'.join(map(json.dumps, records)) + '\n')
    return sid
