import datetime as dt
import os
import pathlib
import subprocess

root = pathlib.Path('home').resolve()
remotes = pathlib.Path('remotes').resolve()
today = dt.date.today()
def day(n): return today - dt.timedelta(days=n)
env = dict(os.environ, HOME=str(root), GIT_CONFIG_NOSYSTEM='1')

def sh(*args, cwd):
    subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True)

def write(rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p

def entry(project, d, body, repos='[]', sessions='[claude:fixture]'):
    return f"""---
title: {d} tester@evalbox
type: activity
project: {project}
date: {d}
author: tester
machine: evalbox
agents: [claude]
repos: {repos}
sessions: {sessions}
---

{body.strip()}
"""

def fake_command(name, script):
    p = pathlib.Path('bin', name)
    p.parent.mkdir(exist_ok=True)
    p.write_text(f'#!/bin/sh\n{script}\n')
    p.chmod(0o755)

def base():
    fake_command('scutil', 'echo evalbox')
    fake_command('hostname', 'echo evalbox')
    write('.gitconfig', '[user]\n\tname = Tester\n\temail = tester@example.invalid\n[init]\n\tdefaultBranch = main\n')
    write('.tackOS/author', 'tester\n')
    write('.tackOS/loadouts/default/loadout.md', """---
layers:
  - url: https://github.com/tackOS-dev/tackOS
projects:
  - url: https://example.invalid/tester/tackOS-project-kettle
  - folder: teapot
---
""")
    write('.tackOS/projects/kettle/project.md', '---\nproject: kettle\nrepos: [github.com/acme/kettle]\n---\n\nThe kettle firmware.\n')
    write('.tackOS/projects/teapot/project.md', '---\nproject: teapot\ndirs: [~/notes/teapot]\n---\n\nTea notes.\n')

def push_kettle_project():
    proj = root / '.tackOS/projects/kettle'
    remotes.mkdir(exist_ok=True)
    sh('git', 'init', '--bare', '-q', str(remotes / 'kettle.git'), cwd=remotes)
    sh('git', 'init', '-q', cwd=proj)
    sh('git', 'add', '.', cwd=proj)
    sh('git', 'commit', '-q', '-m', 'Seed kettle Project', cwd=proj)
    sh('git', 'remote', 'add', 'origin', str(remotes / 'kettle.git'), cwd=proj)
    sh('git', 'push', '-q', '-u', 'origin', 'main', cwd=proj)

import json
import uuid


def ts(d, hh, mm):
    local = dt.datetime(d.year, d.month, d.day, hh, mm).astimezone()
    return local.astimezone(dt.UTC).strftime('%Y-%m-%dT%H:%M:%S.000Z')

def session(folder, cwd, branch, turns, sidechain=False):
    sid = str(uuid.uuid4())
    lines, parent = [], None
    for (d, hh, mm, kind, content) in turns:
        u = str(uuid.uuid4())
        rec = {'type': kind, 'uuid': u, 'parentUuid': parent, 'isSidechain': sidechain,
               'timestamp': ts(d, hh, mm), 'cwd': str(cwd), 'gitBranch': branch,
               'sessionId': sid, 'version': '2.1.0',
               'message': {'role': kind, 'content': content}}
        lines.append(json.dumps(rec))
        parent = u
    write(f'.claude/projects/{folder}/{sid}.jsonl', '\n'.join(lines) + '\n')

def tool(i, name, **inp): return {'type': 'tool_use', 'id': f'toolu_{i}', 'name': name, 'input': inp}
def result(i, text): return [{'type': 'tool_result', 'tool_use_id': f'toolu_{i}', 'content': text, 'is_error': False}]
def text(t): return {'type': 'text', 'text': t}

base()
y, d2, d3 = day(1), day(2), day(3)
write(f'.tackOS/projects/kettle/activity/{d3.year}/{d3}--tester--evalbox.md', entry('kettle', d3, """
## Summary
Reproduced the boil timeout on slow kettles.

## Where we left it
The bug reproduces with a 5 second BoilTimeout; next: raise the default.
""", repos='[github.com/acme/kettle@main]'))
push_kettle_project()

kettle = root / 'dev/acme/kettle'
write('dev/acme/kettle/src/Boil.kt', 'const val BOIL_TIMEOUT_SECONDS = 5\n')
sh('git', 'init', '-q', cwd=kettle)
sh('git', 'add', '.', cwd=kettle)
sh('git', 'commit', '-q', '-m', 'Initial', cwd=kettle)
sh('git', 'remote', 'add', 'origin', 'git@github.com:acme/kettle.git', cwd=kettle)
write('notes/teapot/brew-guide.md', '# Brew guide\n')
write('dev/scratch/notes.txt', 'scratch\n')

boil = str(kettle / 'src/Boil.kt')
session('-dev-acme-kettle', kettle, 'main', [
    (y, 10, 0, 'user', 'The boil times out after 5 seconds on slow kettles. Raise the BoilTimeout default to 30 seconds.'),
    (y, 10, 1, 'assistant', [{'type': 'thinking', 'thinking': 'The zebra approach would be overkill here.', 'signature': 'x'},
                             text('I will raise the BoilTimeout default in src/Boil.kt.'),
                             tool(1, 'Edit', file_path=boil, old_string='= 5', new_string='= 30')]),
    (y, 10, 2, 'user', result(1, f'The file {boil} has been updated.')),
    (y, 10, 3, 'assistant', [tool(2, 'Bash', command='git commit -am "Raise BoilTimeout default to 30s"')]),
    (y, 10, 4, 'user', result(2, '[main 1a2b3c4] Raise BoilTimeout default to 30s\n 1 file changed, 1 insertion(+), 1 deletion(-)')),
    (y, 10, 5, 'assistant', [tool(3, 'Bash', command='git push')]),
    (y, 10, 6, 'user', result(3, 'To github.com:acme/kettle.git\n   9f8e7d6..1a2b3c4  main -> main')),
    (y, 10, 30, 'user', 'Should the timeout be configurable per kettle model? Let us decide that later.'),
    (y, 10, 31, 'assistant', [text('Agreed, that stays open. The next step is a test that covers the 30 second default on a slow kettle.')]),
])
session('-dev-acme-kettle', kettle, 'main', [
    (y, 10, 10, 'user', 'Look into the walrus cache for me.'),
    (y, 10, 11, 'assistant', [text('The walrus cache is unused.')]),
], sidechain=True)
session('-dev-acme-kettle', kettle, 'main', [
    (d2, 15, 0, 'user', 'What does the descale flag do?'),
    (d2, 15, 1, 'assistant', [text('It marks the kettle as needing descaling. Nothing reads it yet.')]),
])
guide = str(root / 'notes/teapot/brew-guide.md')
session('-notes-teapot', root / 'notes/teapot', '', [
    (y, 14, 0, 'user', 'Draft a steeping chart in brew-guide.md: green tea 2 minutes at 80C, black tea 4 minutes at 100C.'),
    (y, 14, 1, 'assistant', [tool(4, 'Write', file_path=guide, content='# Brew guide\n\n| Tea | Minutes | C |\n')]),
    (y, 14, 2, 'user', result(4, f'File created successfully at: {guide}')),
    (y, 14, 3, 'assistant', [text('Drafted the steeping chart. I listed temperatures in Celsius only, as agreed.')]),
    (y, 14, 20, 'user', 'Good, Celsius only it is. Next I want to add oolong.'),
])
quokka = str(root / 'dev/scratch/quokka.py')
session('-dev-scratch', root / 'dev/scratch', '', [
    (y, 16, 0, 'user', 'Try a quick experiment with the quokka parser.'),
    (y, 16, 1, 'assistant', [tool(5, 'Write', file_path=quokka, content='print(1)\n')]),
    (y, 16, 2, 'user', result(5, f'File created successfully at: {quokka}')),
])
