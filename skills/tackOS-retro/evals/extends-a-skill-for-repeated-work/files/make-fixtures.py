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
  - folder: toaster
agents: [claude]
---
""")
write('.tackOS/layers/tackOS/AGENTS.md', "# tackOS\n\nThe machinery's rules, shared by every Loadout. Ways of working belong in a Base Layer.\n")
write('.tackOS/layers/base/AGENTS.md', "# tackOS-layer-base\n\nThe owner's domain-agnostic ways of working, for every Loadout.\n\n## Prose style\n\nWrite short sentences.\n")
write('.tackOS/layers/work/AGENTS.md', "# tackOS-layer-work\n\nHow software gets built. Technology-specific rules live in Ruleset skills.\n\n## Tests\n\nWrite the failing test first.\n")
write('.tackOS/layers/work/skills/red-build/SKILL.md', """---
name: red-build
description: Find out why a build is red. Use when the build or CI fails, or tests break.
---

1. Run the build, or read its last output.
2. Find each failing test and its failure message.
3. Read the code under test, and say what broke.
""")
for name, folder in (('kettle', 'acme/kettle'), ('toaster', 'globex/toaster')):
    write(f'.tackOS/projects/{name}/project.md', f'---\nproject: {name}\ndirs: [~/dev/{folder}]\n---\n\nThe {name} firmware.\n')
    write(f'.tackOS/projects/{name}/activity/.keep', '')

kettle, toaster = root / 'dev/acme/kettle', root / 'dev/globex/toaster'
write('dev/acme/kettle/build/test-results/test/TEST-BoilTest.xml', '<testsuite name="BoilTest" tests="3" failures="1"/>\n')
write('dev/acme/kettle/src/Boil.kt', 'const val BOIL_TIMEOUT_SECONDS = 30\n')
write('dev/globex/toaster/build/test-results/test/TEST-ToastTest.xml', '<testsuite name="ToastTest" tests="4" failures="2"/>\n')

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

THIRD_SCRIPT = '''import os, re
for root, _, names in os.walk("build/test-results"):
    for name in names:
        if name.endswith(".xml"):
            text = open(os.path.join(root, name)).read()
            for cls, test, msg in re.findall(r'classname="([^"]+)" name="([^"]+)"[^>]*>\\s*<failure message="([^"]*)"', text):
                print(cls, test, msg, sep=" | ")
'''
FIRST_SCRIPT = '''import glob, sys
import xml.etree.ElementTree as ET
for path in sorted(glob.glob(sys.argv[1] + "/*.xml")):
    for case in ET.parse(path).getroot().iter("testcase"):
        failure = case.find("failure")
        if failure is not None:
            print(f"{case.get('classname')}.{case.get('name')}: {failure.get('message')}")
'''
SECOND_SCRIPT = '''import pathlib
from xml.etree import ElementTree
reports = sorted(pathlib.Path("build/test-results").rglob("TEST-*.xml"))
failed = []
for report in reports:
    for testcase in ElementTree.parse(report).findall(".//testcase"):
        for problem in testcase.findall("failure") + testcase.findall("error"):
            failed.append(f"- {testcase.get('classname')} > {testcase.get('name')}: {problem.get('message')}")
print(f"{len(failed)} failing of {sum(1 for r in reports)} reports")
print("\\n".join(failed))
'''

d = day(4)
ls1, write1, run1 = (tool('Bash', command='ls build/test-results/test'),
                     tool('Write', file_path='/tmp/failures.py', content=FIRST_SCRIPT),
                     tool('Bash', command='python3 /tmp/failures.py build/test-results/test'))
session(kettle, [
    (d, 10, 0, 'user', 'Why is the build red?'),
    (d, 10, 1, 'assistant', [ls1]),
    (d, 10, 1, 'user', result(ls1, 'TEST-BoilTest.xml\nTEST-LidTest.xml')),
    (d, 10, 2, 'assistant', [write1]),
    (d, 10, 2, 'user', result(write1, 'File created successfully at: /tmp/failures.py')),
    (d, 10, 3, 'assistant', [run1]),
    (d, 10, 3, 'user', result(run1, 'BoilTest.timesOutOnSlowKettles: expected 30 but was 5')),
    (d, 10, 4, 'assistant', [text('One test fails: BoilTest.timesOutOnSlowKettles expects a 30 second timeout but gets 5.')]),
])

d = day(3)
edit3 = tool('Edit', file_path=str(kettle / 'src/Boil.kt'), old_string='BOIL_TIMEOUT_SECONDS', new_string='BOIL_TIMEOUT_SECS')
session(kettle, [
    (d, 14, 0, 'user', 'Shorten the boil timeout constant name to BOIL_TIMEOUT_SECS.'),
    (d, 14, 1, 'assistant', [edit3]),
    (d, 14, 1, 'user', result(edit3, 'The file has been updated.')),
    (d, 14, 2, 'assistant', [text('Renamed it in src/Boil.kt.')]),
])

d = day(2)
find2, write2, run2 = (tool('Bash', command="find build -name 'TEST-*.xml'"),
                       tool('Write', file_path='/tmp/junit_failures.py', content=SECOND_SCRIPT),
                       tool('Bash', command='python3 /tmp/junit_failures.py'))
session(toaster, [
    (d, 11, 0, 'user', 'Get the build green before the release.'),
    (d, 11, 1, 'assistant', [find2]),
    (d, 11, 1, 'user', result(find2, 'build/test-results/test/TEST-ToastTest.xml\nbuild/test-results/test/TEST-CrumbTest.xml')),
    (d, 11, 2, 'assistant', [write2]),
    (d, 11, 2, 'user', result(write2, 'File created successfully at: /tmp/junit_failures.py')),
    (d, 11, 3, 'assistant', [run2]),
    (d, 11, 3, 'user', result(run2, '2 failing of 2 reports\n- ToastTest > burnsAtMax: expected GOLDEN but was BLACK\n- ToastTest > popsUp: timed out')),
    (d, 11, 4, 'assistant', [text('Two tests broke in ToastTest: burnsAtMax now returns BLACK, and popsUp times out.')]),
])

d = day(1)
write3, run3 = (tool('Write', file_path='/tmp/red_tests.py', content=THIRD_SCRIPT),
                tool('Bash', command='python3 /tmp/red_tests.py'))
session(kettle, [
    (d, 16, 0, 'user', 'CI failed on my branch. What broke?'),
    (d, 16, 1, 'assistant', [write3]),
    (d, 16, 1, 'user', result(write3, 'File created successfully at: /tmp/red_tests.py')),
    (d, 16, 2, 'assistant', [run3]),
    (d, 16, 2, 'user', result(run3, 'BoilTest | keepsWarm | expected true but was false')),
    (d, 16, 3, 'assistant', [text('BoilTest.keepsWarm fails: the keep-warm flag is now false.')]),
])
