---
name: tackOS-overview
description: Show this machine's Loadout - each layer with its rules, Personal Skills and External Skillsets, and each Project with its repos, dirs and latest Day Entry.
disable-model-invocation: true
---

Show the **Loadout** at a glance. Vocabulary: `GLOSSARY.md` in the tackOS layer.

Run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --overview` and show its output as it prints it, in a code block. It only reads. Each layer shows its source, `writable` or `read-only`, its rules, its Personal Skills, and each External Skillset with its upstream, its tag (or "unpinned") and the skills it imports; a Ruleset's skills and sets are grouped under it. Each Project shows its repos, its dirs and its latest Day Entry.

When it prints a check report instead of the overview, the Loadout itself is unsound: show the report with its fixes.

Done when the output is shown.
