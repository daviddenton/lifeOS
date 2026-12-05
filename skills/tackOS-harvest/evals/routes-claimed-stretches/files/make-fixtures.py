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
y, d3 = day(1), day(3)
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

boil, guide, teapot = str(kettle / 'src/Boil.kt'), str(ROOT / 'notes/teapot/brew-guide.md'), ROOT / 'notes/teapot'
brief = """# Recap · harvested nothing

## kettle · last touched three days ago
**Left at:** the bug reproduces with a 5 second BoilTimeout.
**Next:** 1. Raise the BoilTimeout default.

## Still open, oldest first
- 2. Choose a lid colour for the porcelain range (teapot)

Pick an item by number, or name a Project."""
edit = tool('Edit', file_path=boil, old_string='= 5', new_string='= 30')
commit = tool('Bash', command=f'git -C {kettle} commit -am "Raise BoilTimeout default to 30s"')
oolong = tool('Write', file_path=guide, content='# Brew guide\n\n| Oolong | 3 | 90 |\n')
session(teapot, [
    (y, 9, 0, 'user', '<command-name>/tackOS-recap</command-name>'),
    (y, 9, 1, 'assistant', [text(brief)]),
    (y, 9, 5, 'user', '1'),
    (y, 9, 6, 'assistant', [text('tackOS: working on kettle\nRaising the BoilTimeout default to 30 seconds in src/Boil.kt.'), edit]),
    (y, 9, 7, 'user', result(edit, f'The file {boil} has been updated.')),
    (y, 9, 8, 'assistant', [commit]),
    (y, 9, 9, 'user', result(commit, '[slow-kettles 1a2b3c4] Raise BoilTimeout default to 30s\n 1 file changed, 1 insertion(+), 1 deletion(-)')),
    (y, 9, 30, 'user', 'Now back to tea: add oolong, 3 minutes at 90C, to the brew guide.'),
    (y, 9, 31, 'assistant', [text('tackOS: working on teapot\nAdding oolong to brew-guide.md.'), oolong]),
    (y, 9, 32, 'user', result(oolong, f'File created successfully at: {guide}')),
    (y, 9, 40, 'assistant', [text('tackOS: working on toaster\nOolong is in the guide. Next is a row for white tea.')]),
], branch='')
