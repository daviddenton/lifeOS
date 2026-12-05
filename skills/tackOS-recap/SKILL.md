---
name: tackOS-recap
description: Harvest every session up to now, then show the recap, "where did we leave it?".
disable-model-invocation: true
---

At any time of day, run Harvest up to now, then show the **recap**, a page per Project that says where each was left and what is still open. Vocabulary: `GLOSSARY.md` in the tackOS layer.

## Steps

### 1. Update the layers and Projects

In every git layer in `~/.tackOS/layers/` (a Local Layer has no repo), run `git fetch`, check the incoming change as sync's [Audit](../tackOS-sync/SKILL.md#audit) says, then `git merge --ff-only`. Content edits are live as soon as they are pulled, because every link points into these checkouts. A pull changes the Loadout's **shape** when it adds or removes a skill folder or an `AGENTS.md`, or changes anything under `config/` or `agents/`, or any `skills-lock.json` (`git diff --name-only <old>..<new>`); only `/tackOS-sync` applies a shape change. Some agents hold a copy of the rules, not a link (Codex's `~/.codex/AGENTS.md`, Antigravity's `~/.gemini/config/AGENTS.md`), so after the pulls run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --files`, which refreshes only those copies. Leave a layer with local changes, one that cannot fast-forward, or one with an audit finding the owner has not approved, as it is.

Then, in every git Project in `~/.tackOS/projects/`, run `git fetch`, audit the incoming change the same way, then `git rebase`, so the recap sees Day Entries from other machines and members. Each writer has its own files, so the rebase never conflicts. Leave a Project whose pull fails, or whose audit finds something the owner has not approved, as it is.

Done when every git layer and git Project is audited and pulled, or named as left alone.

### 2. Harvest

Run the `tackOS-harvest` skill to the end and keep its report.

Done when Harvest has reported.

### 3. Gather

The recap covers the **Active Loadout**: run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --loadout-at <now>` for its name, then `…check.py --recap-data <name>`. Each `card` line is a Project to show, in the order to show it, with its number, its latest day, how many days ago that was, and the entries of that day. Each `open` line is an open thread, with its number and its `since` date. Read every entry that a `card` line names.

Done when you hold every `card` line's entries and every `open` line.

### 4. Write the recap

Show it in this shape: the cards in the order of the `card` lines, then the footer, then step 6's line as the last line.

```markdown
# Recap, <weekday> <date> <time> · harvested since <earliest window start>: <n entries | nothing>

## <project> · last touched <weekday> <date> (<n> days)
**Left at:** <the latest entry's end state>
**Next:** <n>. <its next step>

## Still open, oldest first
- **<n>.** <since date> <thread> (<project>)

---
Loadout: <name> · Layers: <current | updated | updated, run /tackOS-sync | left alone: layers> · Projects: <current | pulled: projects | left alone: projects> · Unmatched dirs: <dirs> (add to a Project?) · Pushes: <ok | failed: projects> · Retro: <n> days since last · Check: <ok | n failures: first one>
Lost days: <project> <days>, …
Loadouts, 7 days: <name pct%, …>
Projects, 7 days: <project pct%, …> · <n> switches
```

- **Numbers:** give each **Next:** its `card` line's number and each **Still open** line its `open` line's number, so the owner can pick one by number. Keep each Still open number in bold, as the template shows: Markdown reads a bare `- 4.` as a nested list and shows it as a letter. Read a pick typed as a letter as its place in the alphabet (a = 1, z = 26, aa = 27, ab = 28), and say the numbers you read back.
- **Card:** built from the entries on its `card` line. When the line names more than one, fold them together and name each author.
- **Still open:** one line for each `open` line, in its order, with its date and Project. A thread leaves the list only when Harvest closes it. Leave the list out when there is no `open` line.
- **Footer:** `Loadout:` names the Active Loadout. `Layers:` and `Projects:` come from step 1. Unmatched dirs and push failures come from Harvest's report. When pushes fail on authentication, add: token expired? Replace it in the Loadout's `~/.tackOS/loadouts/<name>/credentials`. Retro days count from the time in `~/.tackOS/retro-since`, or "never" if it is absent. For `Check:`, run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py` and use its last line, with its first `FAIL` line when there is one. The first line ends at `Check:`. `Lost days:` gives the lost days from Harvest's report, per Project; leave the line out when there are none. For `Loadouts, 7 days:`, run `…check.py --report` and give each Loadout's name and share of hours, largest first; leave the line out when only one Loadout has hours. For `Projects, 7 days:`, give the Active Loadout's Projects and shares from the same run, largest first, and its switches.
- Paraphrase as the entries do. Keep each card and each thread to a short line, but leave no thread out.

Done when every `card` line has a card, every `open` line has a Still open line, and the footer is the last block.

### 5. Mark

Write the time Harvest read up to, as an ISO 8601 local time such as `2026-11-30T14:52`, to `~/.tackOS/recapped`. The session-start nudge reads its date.

Done when reading the file back gives that time.

### 6. Pick up

End the recap with one line, directly under the footer: `Pick an item by number, or name a Project.` When the owner picks one, make the **claim** for its Project the first action of your next reply, as the tackOS rules say (`check.py --claim <project>`), then start on the item. When the owner closes or drops items instead, claim each one's Project and repeat each thread's words and `since` date, so that Harvest closes the right thread. When the owner asks to go through the threads, take them one at a time: say what each is and where it stands now, checked in the repo or tracker where you can, and ask whether to close it (y/n). Harvest records everything after the claim in that Project's log, whatever dir the session was started in, and records the recap itself in no log.

Done when the owner has picked, and the claim opens your reply; or the owner has moved on without picking.
