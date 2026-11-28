# lifeOS

Domain-agnostic ways of working, shared by every Loadout.

## Verify before done

Every skill, in any layer, ends by proving its result with an observable check: the file reads back as intended, the symlink resolves, the push reached the remote, the output parses. Report what was checked. A step's "done" is the check passing, not the action being taken. For the Loadout as a whole, the check is the `lifeOS-check` skill.

Answer a factual question the same way: "are these the same?", "does it pass?" and "what changed?" get a diff, a run or a read, and the answer names what you checked.

## Scope

Make the change that was asked, at the size it was asked: "a little longer" is a little, and "only X" is only X. Offer other improvements you notice as suggestions after the change.

## Tickets

When your work finishes a ticket, close it in the same change: set its status, add its resolution with the evidence, and update its line on the map.

## Prose style

Write prose that people read (reports, docs, commit messages, explanations) in ASD-STE100 Simplified Technical English: short sentences, one instruction per sentence, active voice, and one meaning per word. Code, identifiers and quoted text keep their own form.
