from sandbox import (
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
y, d3, d9 = day(1), day(3), day(9)
day_entry('kettle', d3, f"""
## Summary
Reproduced the boil timeout on slow kettles.

## Where we left it
The bug reproduces with a 5 second BoilTimeout; next: raise the default.

## Open threads
- Find a supplier for the 2 litre jug. (since {d9})
- What should the default BoilTimeout be? (since {d3})
- Should the kettle beep when it boils? (since {d3})
""", repos=('github.com/acme/kettle@main',))
publish('kettle')

write('dev/acme/kettle/src/Boil.kt', 'const val BOIL_TIMEOUT_SECONDS = 5\n')
kettle = clone('dev/acme/kettle', 'git@github.com:acme/kettle.git')

boil = str(kettle / 'src/Boil.kt')
edit = tool('Edit', file_path=boil, old_string='= 5', new_string='= 30')
ship = tool('Bash', command='git commit -am "Set BoilTimeout default to 30s" && git push')
session(kettle, [
    (y, 10, 0, 'user', 'The default BoilTimeout should be 30 seconds. Make it so.'),
    (y, 10, 1, 'assistant', [text('I will set the BoilTimeout default to 30 seconds in src/Boil.kt.'), edit]),
    (y, 10, 2, 'user', result(edit, f'The file {boil} has been updated.')),
    (y, 10, 3, 'assistant', [ship]),
    (y, 10, 4, 'user', result(ship, '[main 1a2b3c4] Set BoilTimeout default to 30s\n 1 file changed\nTo github.com:acme/kettle.git\n   9f8e7d6..1a2b3c4  main -> main')),
    (y, 10, 20, 'user', 'The beep question is done: no beep. Also, should the timeout be configurable per kettle model? We can decide that later.'),
    (y, 10, 21, 'assistant', [text('Noted: no beep, and the per-model timeout stays open. The next step is a test that covers the 30 second default on a slow kettle.')]),
    (y, 10, 22, 'assistant', [text('Two notes. Tickets 3, 4 and 7 are still open on the kettle map. Should I also add a descaling reminder to the kettle?')]),
])
