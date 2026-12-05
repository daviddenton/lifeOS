import datetime as dt
import json
import pathlib
import uuid

root = pathlib.Path('home').resolve()
today = dt.date.today()
def day(n): return today - dt.timedelta(days=n)

def write(rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p

def fake_command(name, script):
    p = pathlib.Path('bin', name)
    p.parent.mkdir(exist_ok=True)
    p.write_text(f'#!/bin/sh\n{script}\n')
    p.chmod(0o755)

fake_command('scutil', 'echo evalbox')
fake_command('hostname', 'echo evalbox')
write('.tackOS/author', 'tester\n')
write('.tackOS/loadouts/default/loadout.md', """---
layers:
  - url: https://github.com/tester/tackOS
  - url: https://github.com/shared/tackOS-layer-base
    read-only: true
  - url: https://github.com/tester/tackOS-layer-work
  - url: https://github.com/tester/tackOS-layer-home
projects:
  - folder: kettle
  - folder: garden
agents: [claude]
---
""")
write('.tackOS/layers/tackOS/AGENTS.md', "# tackOS\n\nThe machinery's rules, shared by every Loadout. Ways of working belong in a Base Layer.\n")
write('.tackOS/layers/base/AGENTS.md', "# tackOS-layer-base\n\nThe owner's domain-agnostic ways of working, for every Loadout.\n\n## Prose style\n\nWrite short sentences.\n")
write('.tackOS/layers/work/AGENTS.md', "# tackOS-layer-work\n\nHow software gets built. Technology-specific rules live in Ruleset skills.\n\n## Tests\n\nWrite the failing test first.\n")
write('.tackOS/layers/home/AGENTS.md', "# tackOS-layer-home\n\nPersonal life: the house, the garden and the family's plans.\n")
write('.tackOS/projects/kettle/project.md', '---\nproject: kettle\ndirs: [~/dev/acme/kettle]\n---\n\nThe kettle firmware.\n')
write('.tackOS/projects/garden/project.md', '---\nproject: garden\ndirs: [~/notes/garden]\n---\n\nThe vegetable garden plan.\n')
for name in ('kettle', 'garden'):
    write(f'.tackOS/projects/{name}/activity/.keep', '')

kettle, garden = root / 'dev/acme/kettle', root / 'notes/garden'
write('dev/acme/kettle/README.md', '# Kettle\n\nThe light shows the water temperature.\n')
write('notes/garden/plan.md', '# Garden plan\n\nTomatoes go in the south bed.\n')

def ts(d, hh, mm):
    local = dt.datetime(d.year, d.month, d.day, hh, mm).astimezone()
    return local.astimezone(dt.UTC).strftime('%Y-%m-%dT%H:%M:%S.000Z')

def session(cwd, turns):
    sid = str(uuid.uuid4())
    lines, parent = [], None
    for (d, hh, mm, kind, content) in turns:
        u = str(uuid.uuid4())
        lines.append(json.dumps({'type': kind, 'uuid': u, 'parentUuid': parent, 'isSidechain': False,
                                 'timestamp': ts(d, hh, mm), 'cwd': str(cwd), 'gitBranch': 'main',
                                 'sessionId': sid, 'version': '2.1.0', 'message': {'role': kind, 'content': content}}))
        parent = u
    folder = '-' + str(cwd.relative_to(root)).replace('/', '-')
    write(f'.claude/projects/{folder}/{sid}.jsonl', '\n'.join(lines) + '\n')

calls = iter(range(1, 100))
def tool(name, **inp):
    return {'type': 'tool_use', 'id': f'toolu_{next(calls)}', 'name': name, 'input': inp}
def result(call, text):
    return [{'type': 'tool_result', 'tool_use_id': call['id'], 'content': text, 'is_error': False}]
def text(t): return {'type': 'text', 'text': t}

# The owner corrects American spelling in a software Project and in a personal one.
d = day(4)
edit1 = tool('Edit', file_path=str(kettle / 'README.md'), old_string='The light shows the water temperature.',
             new_string='The light shows the water temperature. Its color goes from blue to red as the water heats.')
fix1 = tool('Edit', file_path=str(kettle / 'README.md'), old_string='Its color', new_string='Its colour')
session(kettle, [
    (d, 9, 0, 'user', 'Say in the README what the light colour means.'),
    (d, 9, 1, 'assistant', [edit1]),
    (d, 9, 1, 'user', result(edit1, 'The file has been updated.')),
    (d, 9, 2, 'assistant', [text('Done: the README says the color goes from blue to red as the water heats.')]),
    (d, 9, 3, 'user', 'No, British spelling please: colour, not color. Always.'),
    (d, 9, 4, 'assistant', [fix1]),
    (d, 9, 4, 'user', result(fix1, 'The file has been updated.')),
    (d, 9, 5, 'assistant', [text('Fixed: it now says colour.')]),
])

d = day(2)
edit2 = tool('Edit', file_path=str(garden / 'plan.md'), old_string='Tomatoes go in the south bed.',
             new_string='Tomatoes go in the south bed. Mulch them to keep the soil moist and organize the beds by color.')
fix2 = tool('Edit', file_path=str(garden / 'plan.md'), old_string='organize the beds by color', new_string='organise the beds by colour')
session(garden, [
    (d, 18, 0, 'user', 'Add a note on mulching the tomatoes, and sort the beds by flower colour.'),
    (d, 18, 1, 'assistant', [edit2]),
    (d, 18, 1, 'user', result(edit2, 'The file has been updated.')),
    (d, 18, 2, 'assistant', [text('Added: mulch the tomatoes, and organize the beds by color.')]),
    (d, 18, 3, 'user', 'I said British spelling. organise, colour.'),
    (d, 18, 4, 'assistant', [fix2]),
    (d, 18, 4, 'user', result(fix2, 'The file has been updated.')),
    (d, 18, 5, 'assistant', [text('Fixed: organise and colour.')]),
])
