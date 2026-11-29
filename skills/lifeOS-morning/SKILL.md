---
name: lifeOS-morning
description: Harvest yesterday's sessions, then show the morning brief, "where did we leave it?".
disable-model-invocation: true
---

Start the day: run Harvest, then show the **brief**, a page per Project that says where each was left and what is still open. Vocabulary: `GLOSSARY.md` in the lifeOS layer.

## Steps

### 1. Update the layers and Projects

Run `git pull --ff-only` in every git layer in `~/.lifeOS/layers/` (a Local Layer has no repo). Content edits are live as soon as they are pulled, because every link points into these checkouts. A pull changes the Loadout's **shape** when it adds or removes a skill folder or an `AGENTS.md`, or changes anything under `config/` or any `skills-lock.json` (`git diff --name-only <old>..<new>`); only `/lifeOS-bootstrap` applies a shape change. Leave a layer with local changes, or one that cannot fast-forward, as it is.

Then run `git pull --rebase` in every git Project in `~/.lifeOS/projects/`, so the brief sees Day Entries from other machines and members. Each writer has its own files, so the rebase never conflicts. Leave a Project whose pull fails as it is.

Done when every git layer and git Project is pulled or named as left alone.

### 2. Harvest

Run the `lifeOS-harvest` skill to the end and keep its report.

Done when Harvest has reported.

### 3. Gather

Read the Day Entries dated within the last 14 days from every `~/.lifeOS/projects/*/activity/`, from all authors and machines. A Project with none drops out of the brief.

Done when you hold every such entry, grouped by Project.

### 4. Write the brief

Show it in this shape, Projects with the most recent activity first:

```markdown
# Morning, <today> · harvested <days>: <n entries | nothing>

## <project> · last touched <weekday> <date> (<n> days)
**Left at:** <the latest entry's end state>
**Next:** <n>. <its next step>
**Open:** <its open threads, separated by ·>

## Still open, oldest first
- <n>. <date> <thread or untaken next step> (<project>)

---
Layers: <current | updated | updated, run /lifeOS-bootstrap | left alone: layers> · Projects: <current | pulled: projects | left alone: projects> · Unmatched dirs: <dirs> (add to a Project?) · Pushes: <ok | failed: projects> · Retro: <n> days since last · Check: <ok | n failures: first one>
```

- **Numbers:** number every **Next:** and every **Still open** line 1, 2, 3… down the page, so the owner can pick one by number.
- **Card:** built from the Project's latest Day Entry. When entries from more than one author or machine share the latest day, fold them together and name each author. Leave out the **Open:** line when that entry has no open threads.
- **Still open:** threads and next steps from older entries that no later entry has resolved. Judge resolution from what the later entries say was done. Leave the list out when it is empty.
- **Footer:** `Layers:` and `Projects:` come from step 1. Unmatched dirs and push failures come from Harvest's report. When pushes fail on authentication, add: token expired? Replace it in `~/.lifeOS/credentials`. Retro days count from the date in `~/.lifeOS/retro-since`, or "never" if it is absent. For `Check:`, run `uv run --script ~/.lifeOS/layers/lifeOS/skills/lifeOS-check/check.py` and use its last line, with its first `FAIL` line when there is one. Lost days from Harvest's report go here too.
- Paraphrase as the entries do. Keep the whole brief to one screen; for an older thread, a short line beats completeness.

Done when every gathered Project has a card and every older unresolved thread is listed.

### 5. Mark

Write today's date to `~/.lifeOS/morning-ran`. The session-start nudge reads it.

Done when reading the file back gives today's date.

### 6. Pick up

End the brief with one line: `Pick an item by number, or name a Project.` When the owner picks one, make the first line of your next reply the **claim** for its Project, exactly `lifeOS: working on <project>`, then start on the item. Harvest records everything after the claim in that Project's log, whatever dir the session was started in, and records the brief itself in no log.

Done when the owner has picked, and the claim line opens your reply; or the owner has moved on without picking.
