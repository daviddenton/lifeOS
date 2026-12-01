---
name: tackOS-switch
description: Switch this machine's Active Loadout and rewire the agents to it.
disable-model-invocation: true
---

Make another **Loadout** the **Active Loadout**, then rewire Claude Code and opencode to it. `$ARGUMENTS` names the Loadout. Vocabulary: `GLOSSARY.md` in the tackOS layer. Loadout files: [Loadout files](../tackOS-sync/SKILL.md#loadout-files).

## Steps

### 1. Choose the Loadout

When `$ARGUMENTS` is empty, list each folder in `~/.tackOS/loadouts/` that has a `loadout.md`, with its `extends` and a mark on the Active Loadout (`~/.tackOS/loadouts/active`; when it is absent, the only Loadout, or none when there are several). Ask the owner which one to use.

Done when you have one name. When it is already active, say so and stop.

### 2. Switch

Run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --switch <name>`. It refuses a Loadout whose `extends` chain does not resolve, and then changes nothing. Otherwise it writes `active` and appends a line to `switches.log`, which Harvest uses to find each session's Loadout.

Done when it prints `Switched: <old> -> <name>`. On `Switched: nothing`, show its report and stop.

### 3. Rewire

Follow [tackOS-sync](../tackOS-sync/SKILL.md) steps 3 to 7: fetch, install External Skillsets, validate, show the plan, wait for yes, then apply and verify. When the owner declines the plan, the switch stays logged but the agents keep the old wiring: say so, and say that `/tackOS-switch <old>` reverses it.

Done when the check prints `Check: ok`.

### 4. Report

Report the switch, the plan's changes and the check's result. Tell the owner that sessions already open keep the old Loadout's skills and rules until they restart.
