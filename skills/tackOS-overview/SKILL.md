---
name: tackOS-overview
description: Show this machine's Loadout - each layer with its rules, Personal Skills and External Skillsets, and each Project with its repos, dirs and latest Day Entry.
disable-model-invocation: true
---

Show the **Loadout** at a glance. Vocabulary: `GLOSSARY.md` in the tackOS layer.

Run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --overview` and show its output as it prints it, as Markdown and not in a code block, so that its two tables render. It only reads. The Layers table has one row per layer: its source, `writable` or **read-only**, a tick when it has rules, its Personal Skills, and each External Skillset with its upstream, its tag (or **unpinned**) and the skills it imports. Each Ruleset has its own row, `<layer> › <folder>`, under its layer. The Projects table has each Project's repos, dirs and latest Day Entry.

When it prints a check report instead of the overview, the Loadout itself is unsound: show the report with its fixes.

Done when the output is shown.
