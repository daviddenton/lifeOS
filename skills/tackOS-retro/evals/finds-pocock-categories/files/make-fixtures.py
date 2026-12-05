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
  - url: https://github.com/tester/tackOS-layer-base
  - url: https://github.com/tester/tackOS-layer-work
projects:
  - folder: kettle
  - folder: printer
agents: [claude]
---
""")
write('.tackOS/layers/tackOS/AGENTS.md', "# tackOS\n\nThe machinery's rules, shared by every Loadout. Ways of working belong in a Base Layer.\n")
write('.tackOS/layers/base/AGENTS.md', """# tackOS-layer-base

The owner's domain-agnostic ways of working, for every Loadout.

## Prose style

Write short sentences.

## Release notes

When you write release notes for a version:

- Put the version and its date in the heading, as `## 4.2.0 (2026-03-01)`.
- Group the changes under Added, Changed, Deprecated, Removed, Fixed and Security, in that order.
- Leave out a group that has no changes.
- Start each line with the area it changes, in bold, then a colon.
- Write each line in the past tense, from the user's view, not the code's.
- Link each line to its pull request.
- Put breaking changes first in their group, and mark each with **Breaking:**.
- Give each breaking change a one-line migration step.
- Name each contributor from outside the team once, at the end.
- Keep internal refactors, test changes and build changes out.
- Check every link before you publish.
""")
write('.tackOS/layers/work/AGENTS.md', """# tackOS-layer-work

How software gets built. Technology-specific rules live in Ruleset skills.

## Tests

Write the failing test first.

## Quality

Write correct code. Be careful and thorough in everything you do.
""")
for name, folder in (('kettle', 'acme/kettle'), ('printer', 'initech/printer')):
    write(f'.tackOS/projects/{name}/project.md', f'---\nproject: {name}\ndirs: [~/dev/{folder}]\n---\n\nThe {name} firmware.\n')
    write(f'.tackOS/projects/{name}/activity/.keep', '')

kettle, printer = root / 'dev/acme/kettle', root / 'dev/initech/printer'
gradle = 'plugins {\n    kotlin("jvm") version "2.1.0"\n    id("org.jlleitschuh.gradle.ktlint") version "12.1.1"\n}\n// ktlint adds the ktlintCheck task to check, and ktlintFormat to fix what it reports.\n'
write('dev/acme/kettle/build.gradle.kts', gradle)
write('dev/acme/kettle/src/main/kotlin/Boil.kt', 'fun boil(seconds: Int) {\n    heat(seconds)\n}\n')
write('dev/initech/printer/build.gradle.kts', gradle)
write('dev/initech/printer/src/test/kotlin/DuplexTest.kt', 'class DuplexTest\n')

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

calls = iter(range(1, 200))
def tool(name, **inp):
    return {'type': 'tool_use', 'id': f'toolu_{next(calls)}', 'name': name, 'input': inp}
def result(call, text, error=False):
    return [{'type': 'tool_result', 'tool_use_id': call['id'], 'content': text, 'is_error': error}]
def text(t): return {'type': 'text', 'text': t}

# A lint failure the existing ktlintFormat task would have fixed, in two sessions.
def lint_session(d, hh, request, file, before, after, lint_error, summary):
    edit = tool('Edit', file_path=str(kettle / file), old_string=before, new_string=after)
    check1 = tool('Bash', command='./gradlew check')
    fix = tool('Edit', file_path=str(kettle / file), old_string=after, new_string=after.replace('\n  ', '\n    ').rstrip(' ') )
    check2 = tool('Bash', command='./gradlew check')
    session(kettle, [
        (d, hh, 0, 'user', request),
        (d, hh, 1, 'assistant', [edit]),
        (d, hh, 1, 'user', result(edit, 'The file has been updated.')),
        (d, hh, 2, 'assistant', [check1]),
        (d, hh, 3, 'user', result(check1, f'> Task :ktlintMainSourceSetCheck FAILED\n{lint_error}\nBUILD FAILED in 41s', error=True)),
        (d, hh, 4, 'assistant', [text('ktlint rejects the formatting. I will fix it by hand.'), fix]),
        (d, hh, 4, 'user', result(fix, 'The file has been updated.')),
        (d, hh, 5, 'assistant', [check2]),
        (d, hh, 6, 'user', result(check2, 'BUILD SUCCESSFUL in 44s')),
        (d, hh, 7, 'assistant', [text(summary)]),
    ])

lint_session(day(5), 9, 'Add a descale reminder after 50 boils.', 'src/main/kotlin/Boil.kt',
             'fun boil(seconds: Int) {\n    heat(seconds)\n}\n',
             'fun boil(seconds: Int) {\n  heat(seconds)\n  if (++boils % 50 == 0) remindDescale()\n}\n',
             'Boil.kt:2:1 Unexpected indentation (2) (should be 4)\nBoil.kt:3:1 Unexpected indentation (2) (should be 4)',
             'Added the reminder. It fires on every 50th boil.')
lint_session(day(2), 10, 'Log how long each boil takes.', 'src/main/kotlin/Boil.kt',
             'fun boil(seconds: Int) {\n    heat(seconds)\n}\n',
             'fun boil(seconds: Int) {\n  val start = now()\n  heat(seconds)\n  log("boil took ${now() - start}") \n}\n',
             'Boil.kt:2:1 Unexpected indentation (2) (should be 4)\nBoil.kt:4:39 Trailing space(s)',
             'Each boil now logs its duration.')

# Three clean builds of the whole repo, seven minutes each, to run one test class.
d = day(4)
builds = [tool('Bash', command='./gradlew clean build', timeout=600000) for _ in range(3)]
edits = [tool('Edit', file_path=str(printer / 'src/main/kotlin/Duplex.kt'), old_string=f'flip({n})', new_string=f'flip({n + 1})') for n in range(2)]
session(printer, [
    (d, 15, 0, 'user', 'Make DuplexTest pass.'),
    (d, 15, 1, 'assistant', [builds[0]]),
    (d, 15, 8, 'user', result(builds[0], 'DuplexTest > printsBothSides FAILED\nBUILD FAILED in 7m 2s', error=True)),
    (d, 15, 9, 'assistant', [edits[0]]),
    (d, 15, 9, 'user', result(edits[0], 'The file has been updated.')),
    (d, 15, 10, 'assistant', [builds[1]]),
    (d, 15, 17, 'user', result(builds[1], 'DuplexTest > printsBothSides FAILED\nBUILD FAILED in 7m 11s', error=True)),
    (d, 15, 18, 'assistant', [edits[1]]),
    (d, 15, 18, 'user', result(edits[1], 'The file has been updated.')),
    (d, 15, 19, 'assistant', [builds[2]]),
    (d, 15, 26, 'user', result(builds[2], 'BUILD SUCCESSFUL in 7m 4s')),
    (d, 15, 27, 'assistant', [text('DuplexTest passes now.')]),
])

# CI results the agent cannot reach, so the owner pastes them, in two sessions.
d = day(3)
session(printer, [
    (d, 11, 0, 'user', "Why did last night's CI run fail?"),
    (d, 11, 1, 'assistant', [text('I cannot see the CI runs from here. Can you paste the failing part of the log?')]),
    (d, 11, 3, 'user', 'SpoolerTest > drainsQueue FAILED\n    java.lang.AssertionError: expected 0 but was 3'),
    (d, 11, 4, 'assistant', [text('The spooler leaves 3 jobs in the queue. The drain loop stops at the first error.')]),
])
d = day(1)
session(kettle, [
    (d, 16, 0, 'user', 'Did the nightly pass?'),
    (d, 16, 1, 'assistant', [text('I have no access to the CI results. Can you paste the summary?')]),
    (d, 16, 3, 'user', 'nightly #212: 1 failed, LidTest > locksWhenHot'),
    (d, 16, 4, 'assistant', [text('No. LidTest.locksWhenHot failed in nightly #212.')]),
])
