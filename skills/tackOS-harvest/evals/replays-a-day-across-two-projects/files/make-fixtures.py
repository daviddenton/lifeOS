from sandbox import (
    ROOT,
    clone,
    day,
    day_entry,
    loadout,
    machine,
    project,
    publish,
    result,
    session,
    text,
    tool,
    write,
)

machine()
loadout("""
layers:
  - url: https://github.com/tackOS-dev/tackOS
projects:
  - url: https://example.invalid/tester/tackOS-project-kettle
  - folder: teapot
""")
project('kettle', 'The kettle firmware.', repos=('github.com/acme/kettle',))
project('teapot', 'Tea notes.', dirs=('~/notes/teapot',))
y, d2, d3 = day(1), day(2), day(3)
day_entry('kettle', d3, """
## Summary
Reproduced the boil timeout on slow kettles.

## Where we left it
The bug reproduces with a 5 second BoilTimeout; next: raise the default.
""", repos=('github.com/acme/kettle@main',))
publish('kettle')

write('dev/acme/kettle/src/Boil.kt', 'const val BOIL_TIMEOUT_SECONDS = 5\n')
kettle = clone('dev/acme/kettle', 'git@github.com:acme/kettle.git')
write('notes/teapot/brew-guide.md', '# Brew guide\n')
write('dev/scratch/notes.txt', 'scratch\n')

boil = str(kettle / 'src/Boil.kt')
edit = tool('Edit', file_path=boil, old_string='= 5', new_string='= 30')
commit = tool('Bash', command='git commit -am "Raise BoilTimeout default to 30s"')
push = tool('Bash', command='git push')
session(kettle, [
    (y, 10, 0, 'user', 'The boil times out after 5 seconds on slow kettles. Raise the BoilTimeout default to 30 seconds.'),
    (y, 10, 1, 'assistant', [{'type': 'thinking', 'thinking': 'The zebra approach would be overkill here.', 'signature': 'x'},
                             text('I will raise the BoilTimeout default in src/Boil.kt.'), edit]),
    (y, 10, 2, 'user', result(edit, f'The file {boil} has been updated.')),
    (y, 10, 3, 'assistant', [commit]),
    (y, 10, 4, 'user', result(commit, '[main 1a2b3c4] Raise BoilTimeout default to 30s\n 1 file changed, 1 insertion(+), 1 deletion(-)')),
    (y, 10, 5, 'assistant', [push]),
    (y, 10, 6, 'user', result(push, 'To github.com:acme/kettle.git\n   9f8e7d6..1a2b3c4  main -> main')),
    (y, 10, 30, 'user', 'Should the timeout be configurable per kettle model? Let us decide that later.'),
    (y, 10, 31, 'assistant', [text('Agreed, that stays open. The next step is a test that covers the 30 second default on a slow kettle.')]),
])
session(kettle, [
    (y, 10, 10, 'user', 'Look into the walrus cache for me.'),
    (y, 10, 11, 'assistant', [text('The walrus cache is unused.')]),
], sidechain=True)
session(kettle, [
    (d2, 15, 0, 'user', 'What does the descale flag do?'),
    (d2, 15, 1, 'assistant', [text('It marks the kettle as needing descaling. Nothing reads it yet.')]),
])
guide = str(ROOT / 'notes/teapot/brew-guide.md')
chart = tool('Write', file_path=guide, content='# Brew guide\n\n| Tea | Minutes | C |\n')
session(ROOT / 'notes/teapot', [
    (y, 14, 0, 'user', 'Draft a steeping chart in brew-guide.md: green tea 2 minutes at 80C, black tea 4 minutes at 100C.'),
    (y, 14, 1, 'assistant', [chart]),
    (y, 14, 2, 'user', result(chart, f'File created successfully at: {guide}')),
    (y, 14, 3, 'assistant', [text('Drafted the steeping chart. I listed temperatures in Celsius only, as agreed.')]),
    (y, 14, 20, 'user', 'Good, Celsius only it is. Next I want to add oolong.'),
], branch='')
quokka = str(ROOT / 'dev/scratch/quokka.py')
experiment = tool('Write', file_path=quokka, content='print(1)\n')
session(ROOT / 'dev/scratch', [
    (y, 16, 0, 'user', 'Try a quick experiment with the quokka parser.'),
    (y, 16, 1, 'assistant', [experiment]),
    (y, 16, 2, 'user', result(experiment, f'File created successfully at: {quokka}')),
], branch='')
