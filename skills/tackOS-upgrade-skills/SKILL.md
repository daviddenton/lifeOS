---
name: tackOS-upgrade-skills
description: Upgrade the Loadout's External Skillsets to their upstreams' latest releases, one approved skillset at a time.
disable-model-invocation: true
---

Move each **External Skillset** in the Loadout to its upstream's latest release. Every skillset is reviewed and approved on its own. Vocabulary: `GLOSSARY.md` in the tackOS layer.

A skillset is pinned by **tag**: each entry in its lock carries `"ref": "<tag>"`. A skillset whose entries have no `ref` is **unpinned** and follows its upstream's default branch on every install, so there is nothing to upgrade.

## Steps

### 1. Survey

Find every `external/<skillset>/skills-lock.json` under each layer in `~/.tackOS/layers/`. For each skillset, read its upstream (`source`), its current tag (`ref`) and its skill names. Look up the upstream's latest release with `gh api repos/<source>/releases/latest --jq .tag_name`.

Classify each skillset as **read-only** (its layer's Loadout entry has `read-only: true` or a tag or SHA `ref`, so the skillset is left as it is), **current** (its tag is the latest release), **behind** (it has a newer release), or **unpinned**. Only a behind skillset goes on to step 2.

Done when every skillset is classified.

### 2. Preview

For each behind skillset, in a scratch directory outside every layer, install the skillset's skills at the new tag:

```
npx skills add https://github.com/<source>/tree/<new-tag> --skill <each skill> -a opencode -y
```

Then compare with the skillset's installed `.agents/skills/`:

- **Changed:** a skill whose folder differs. Keep the diff of its `SKILL.md`, and list any other changed files.
- **Gone:** a skill in the lock that the new tag no longer has.
- **New upstream:** skills at the new tag that are not in the lock, from `npx skills add https://github.com/<source>/tree/<new-tag> --list`.

Done when every behind skillset has its changed, gone and new-upstream lists.

### 3. Approve

Show one skillset at a time: layer, skillset, old tag → new tag, a one-line summary per changed skill (the full diff on request), and the gone and new-upstream lists. The owner answers **yes**, **no**, or yes with any new-upstream skills to add or gone skills to drop.

Done when every behind skillset has an answer.

### 4. Apply

For each yes, inside `external/<skillset>/`, re-add every kept and newly chosen skill at the new tag, using the same command as step 2. Remove each dropped skill with `npx skills remove --skill <name> -y`, then delete its entry from `skills-lock.json` (`jq 'del(.skills["<name>"])'`), since `remove` leaves the entry and the next sync would install it again. Then check that the lock lists exactly the kept and newly chosen skills, each with the new `ref`.

In a Local Layer, which has no repo, stop after the lock check. Otherwise commit only the lock, with message `Upgrade <skillset> External Skillset to <new-tag>`, then run the `tackOS-check` skill (Sources only) and push only if it reports `Check: ok`. A failed check leaves the commit local and goes in the report with its fixes. A no leaves the skillset untouched.

Done when every yes in a git layer shows that layer level with the remote in `git status`, or its blocked push is recorded, and every yes in a Local Layer has a lock that lists exactly its kept and newly chosen skills, each with the new `ref`.

### 5. Report

List each skillset as upgraded, declined, current, unpinned or read-only (with its upstream's latest tag), plus any failures. If any skill was added or removed, tell the owner to run `/tackOS-sync` so that every agent picks up the change.

Done when the report is shown.

## Adding a skillset

Create `external/<skillset>/` in the owning layer (or Ruleset folder) and run, inside it:

```
npx skills add https://github.com/<source>/tree/<tag> --skill <name> ... -a opencode -y
```

Use the upstream's latest release as `<tag>`. If the upstream has no tags, use `npx skills add <source> --skill ...`: the skillset is then unpinned. Commit only `skills-lock.json`; `.agents/` is gitignored.
