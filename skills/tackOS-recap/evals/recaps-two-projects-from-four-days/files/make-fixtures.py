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

base()
d1, d2, d3, d4, d20 = day(1), day(2), day(3), day(4), day(20)
kr = '[github.com/acme/kettle@main]'
def k(d, body): write(f'.tackOS/projects/kettle/activity/{d.year}/{d}--tester--evalbox.md', entry('kettle', d, body, repos=kr))
k(d4, f"""
## Summary
Reproduced the boil timeout on slow kettles.

## Where we left it
The bug reproduces with a 5 second timeout; next: pick a default BoilTimeout.

## Open threads
- What should the default BoilTimeout be? (since {d4})
- Should the kettle beep when it boils? (since {d4})
""")
k(d2, f"""
## Summary
Settled the timeout and started on descaling.

## Decisions
- The BoilTimeout default is 30 seconds.
- Closed: What should the default BoilTimeout be? (since {d4})
- Closed: Should the kettle beep when it boils? (since {d4})

## Where we left it
The 30 second default is committed and pushed; next: add a descaling reminder.

## Open threads
- How often should the descaling reminder fire? (since {d2})
""")
k(d1, f"""
## Summary
Started the descaling reminder.

## Where we left it
The reminder model is sketched in src/Descale.kt but not wired to the UI; next: wire the reminder into the status screen.

## Open threads
- How often should the descaling reminder fire? (since {d2})
""")
write(f'.tackOS/projects/teapot/activity/{d3.year}/{d3}--tester--evalbox.md', entry('teapot', d3, f"""
## Summary
Drafted the brew guide.

## Where we left it
The steeping chart covers green and black tea; next: add oolong.

## Open threads
- Find a source for standard cup sizes. (since {d20})
"""))
push_kettle_project()
