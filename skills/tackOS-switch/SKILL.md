---
name: tackOS-switch
description: Switch this machine's Active Loadout and rewire the agents to it.
disable-model-invocation: true
---

Make another **Loadout** the **Active Loadout**, then rewire Claude Code and opencode to it. `$ARGUMENTS` names the Loadout. Vocabulary: `GLOSSARY.md` in the tackOS layer. Loadout files: [Loadout files](../tackOS-sync/SKILL.md#loadout-files).

## Steps

### 1. Choose the Loadout

When `$ARGUMENTS` is empty, find each folder in `~/.tackOS/loadouts/` that has a `loadout.md`, and the Active Loadout (`~/.tackOS/loadouts/active`; when it is absent, the only Loadout, or none when there are several). When exactly one other Loadout exists, use it without asking. Otherwise ask with your multiple-choice question tool (`AskUserQuestion` in Claude Code, `question` in opencode): one option per Loadout other than the active one, labelled with its name, described by its `extends` (if any) and its layers and Projects. Name the Active Loadout in the question.

Done when you have one name. When it is already active, say so and stop.

### 2. Switch

Run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --switch <name>`. It refuses a Loadout whose `extends` chain does not resolve, and then changes nothing. Otherwise it writes `active` and appends a line to `switches.log`, which Harvest uses to find each session's Loadout.

Done when it prints `Switched: <old> -> <name>`. On `Switched: nothing`, show its report and stop.

### 3. Rewire

Follow [tackOS-sync](../tackOS-sync/SKILL.md) steps 3 to 5: fetch, install External Skillsets, validate. Then run `…check.py --apply` without showing the plan or asking: the owner approved the Loadout when it was made, so the switch is the yes. Then run the check.

Stop and show the report only on an error: a failed fetch or install, a failed validation, a collision (`--apply` then changes nothing), or a conflict in the apply. The switch stays logged; say that `/tackOS-switch <old>` reverses it.

Done when the check prints `Check: ok`.

### 4. Report

Report in a few lines: the switch, the count of changes applied, and the check's result. Tell the owner that sessions already open keep the old Loadout's skills and rules until they restart.
