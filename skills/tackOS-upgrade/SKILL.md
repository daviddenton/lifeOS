---
name: tackOS-upgrade
description: Upgrade the Active Loadout - every layer, tackOS included, to its latest release or its branch's latest commit, and every External Skillset to its upstream's latest release, one audited and approved change at a time.
disable-model-invocation: true
---

Bring the **Active Loadout** up to date: its layers and their **External Skillsets**. Every change is audited and approved on its own. Vocabulary: `GLOSSARY.md` in the tackOS layer.

A layer follows its Loadout entry's `ref`: a `refs/tags/v…` tag **pins** it to a release, a SHA pins it to one commit, and a branch (or no ref) **follows** that branch. A skillset is pinned by **tag** when each entry in its lock carries `"ref": "<tag>"`; one whose entries have no `ref` is **unpinned** and follows its upstream's default branch on every install, so there is nothing to upgrade.

## Steps

### 1. Survey

**Layers:** `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --refs` prints each repo of the Active Loadout with its ref; take the ones under `~/.tackOS/layers/` (Projects are not upgraded). In each, run `git fetch --tags origin`, then classify it:

- **Behind:** pinned to a `v*` tag older than the newest one, `git ls-remote --tags --refs --sort=-v:refname origin 'v*'`.
- **Incoming:** follows a branch that has commits it lacks (`git rev-list --count HEAD..@{upstream}` is above 0).
- **Current:** at the newest tag, or level with its branch.
- **Left alone:** pinned to a SHA or a non-`v*` tag, which the owner chose exactly; or it has uncommitted changes or unpushed commits.

**Skillsets:** find every `external/<skillset>/skills-lock.json` in each layer. For each, read its upstream (`source`), its current tag (`ref`) and its skill names, and look up the upstream's latest release with `gh api repos/<source>/releases/latest --jq .tag_name`. Classify it as **behind** (a newer release exists), **current**, **unpinned**, or **left alone** (its layer is pinned or has `read-only: true`, so its lock moves only with the layer).

Done when every layer and skillset is classified. Only behind and incoming ones go on to step 2.

### 2. Preview

For each behind or incoming layer, read what it would bring in: `git diff HEAD <newest tag>` for a behind layer, `git diff HEAD...@{upstream}` for an incoming one, plus `git log --oneline` of the same range. Run [sync's Audit](../tackOS-sync/SKILL.md#audit) on it.

For each behind skillset, in a scratch directory outside every layer, install the skillset's skills at the new tag:

```
npx skills add https://github.com/<source>/tree/<new-tag> --skill <each skill> -a opencode -y
```

Then compare with the skillset's installed `.agents/skills/`, and run the Audit on the difference:

- **Changed:** a skill whose folder differs. Keep the diff of its `SKILL.md`, and list any other changed files.
- **Gone:** a skill in the lock that the new tag no longer has.
- **New upstream:** skills at the new tag that are not in the lock, from `npx skills add https://github.com/<source>/tree/<new-tag> --list`.

Done when every behind or incoming layer and skillset has its summary and its audit result.

### 3. Approve

Show one change at a time, layers first:

- **A layer:** its name, old ref → new tag (or the count of incoming commits), the commit subjects, a one-line summary of what changes, and every audit finding. The full diff on request.
- **A skillset:** layer, skillset, old tag → new tag, a one-line summary per changed skill (the full diff on request), the gone and new-upstream lists, and every audit finding.

The owner answers **yes** or **no**; for a skillset, also yes with any new-upstream skills to add or gone skills to drop. An audit finding is never approved by default.

Done when every change shown has an answer.

### 4. Apply

Apply the tackOS layer last, so that this run finishes under the text it started with.

- **A behind layer:** in the Loadout file that lists it (the Active Loadout's `loadout.md` or a parent's), set the entry's `ref:` to `refs/tags/<new tag>`. Then `git checkout --detach <new tag>` in its clone. Loadout files are not in git, so there is nothing to commit.
- **An incoming layer:** `git merge --ff-only @{upstream}`.
- **A skillset:** inside `external/<skillset>/`, re-add every kept and newly chosen skill at the new tag, using the same command as step 2. Remove each dropped skill with `npx skills remove --skill <name> -y`, then delete its entry from `skills-lock.json` (`jq 'del(.skills["<name>"])'`), since `remove` leaves the entry and the next sync would install it again. Then check that the lock lists exactly the kept and newly chosen skills, each with the new `ref`. In a Local Layer, which has no repo, stop after the lock check. Otherwise commit only the lock, with message `Upgrade <skillset> External Skillset to <new-tag>`, then run the `tackOS-check` skill (Sources only) and push only if it reports `Check: ok`. A failed check leaves the commit local and goes in the report with its fixes.

A no leaves the layer or skillset untouched.

Done when every approved layer is at its new tag or level with its branch, every approved skillset in a git layer is level with its remote in `git status` (or its blocked push is recorded), and every approved skillset in a Local Layer has a lock that lists exactly its kept and newly chosen skills, each with the new `ref`.

### 5. Rewire and report

When an applied change altered a layer's **shape** (as the [recap](../tackOS-recap/SKILL.md) defines it: a skill folder or an `AGENTS.md` added or removed, a change under `config/` or `agents/`, or a `skills-lock.json`), or a skill was added or removed, run `/tackOS-sync` once.

Then list each layer and skillset as upgraded (old → new), declined, current, unpinned or left alone (with the reason), plus every audit finding and failure.

Done when sync, if it was needed, prints `Check: ok`, and the report is shown.

## Adding a skillset

Create `external/<skillset>/` in the owning layer (or Ruleset folder) and run, inside it:

```
npx skills add https://github.com/<source>/tree/<tag> --skill <name> ... -a opencode -y
```

Use the upstream's latest release as `<tag>`. If the upstream has no tags, use `npx skills add <source> --skill ...`: the skillset is then unpinned. Commit only `skills-lock.json`; `.agents/` is gitignored.
