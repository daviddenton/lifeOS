# lifeOS

The machinery's rules, shared by every Loadout. Ways of working belong in a Base Layer.

## Verify before done

Every skill, in any layer, ends by proving its result with an observable check: the file reads back as intended, the symlink resolves, the push reached the remote, the output parses. Report what was checked. A step's "done" is the check passing, not the action being taken. For the Loadout as a whole, the check is the `lifeOS-check` skill.

Answer a factual question the same way: "are these the same?", "does it pass?" and "what changed?" get a diff, a run or a read, and the answer names what you checked.

## Claim the Project you work on

When work moves to a Project other than the one this session is recording for, make the first line of your reply exactly `lifeOS: working on <project>`, with the Project's name as in `~/.lifeOS/projects/`. Harvest records the message you answer and everything after it in that Project's Activity Log, whatever dir the session started in. Claim again each time the work moves.
