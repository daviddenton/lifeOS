# lifeOS

The machinery's one rule, shared by every Loadout. Ways of working belong in a Base Layer.

## Verify before done

Every skill, in any layer, ends by proving its result with an observable check: the file reads back as intended, the symlink resolves, the push reached the remote, the output parses. Report what was checked. A step's "done" is the check passing, not the action being taken. For the Loadout as a whole, the check is the `lifeOS-check` skill.

Answer a factual question the same way: "are these the same?", "does it pass?" and "what changed?" get a diff, a run or a read, and the answer names what you checked.
