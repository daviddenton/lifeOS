from sandbox import (
             ROOT,
             clone,
             day,
             layer,
             loadout,
             machine,
             project,
             result,
             session,
             text,
             tool,
             write,
)

machine()
loadout("""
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
""")
layer('tackOS', "# tackOS\n\nThe machinery's rules, shared by every Loadout. Ways of working belong in a Base Layer.\n")
layer('base', "# tackOS-layer-base\n\nThe owner's domain-agnostic ways of working, for every Loadout.\n\n## Prose style\n\nWrite short sentences.\n")
layer('work', "# tackOS-layer-work\n\nHow software gets built. Technology-specific rules live in Ruleset skills.\n\n## Tests\n\nWrite the failing test first.\n")
layer('home', "# tackOS-layer-home\n\nPersonal life: the house, the garden and the family's plans.\n")
project('kettle', 'The kettle firmware.', dirs=('~/dev/acme/kettle',), empty_log=True)
project('garden', 'The vegetable garden plan.', dirs=('~/notes/garden',), empty_log=True)

kettle, garden = ROOT / 'dev/acme/kettle', ROOT / 'notes/garden'
write('dev/acme/kettle/README.md', '# Kettle\n\nThe light shows the water temperature.\n')
write('notes/garden/plan.md', '# Garden plan\n\nTomatoes go in the south bed.\n')
clone('dev/acme/kettle', 'https://github.com/acme/kettle', commit=False)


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
