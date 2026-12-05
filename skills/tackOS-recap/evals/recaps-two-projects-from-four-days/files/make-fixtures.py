from sandbox import (
    day,
    day_entry,
    loadout,
    machine,
    project,
    publish,
    publish_layer,
    wire,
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
d1, d2, d3, d4, d20 = day(1), day(2), day(3), day(4), day(20)
def k(d, body): day_entry('kettle', d, body, repos=('github.com/acme/kettle@main',))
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
day_entry('teapot', d3, f"""
## Summary
Drafted the brew guide.

## Where we left it
The steeping chart covers green and black tea; next: add oolong.

## Open threads
- Find a source for standard cup sizes. (since {d20})
""")
publish('kettle')
publish_layer()
wire()
