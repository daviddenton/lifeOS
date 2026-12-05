---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Harvest my sessions into my Projects. At the end, show me each Day Entry you wrote, in full.

This is a sandboxed run. My home directory is `./home`: run every shell command with `HOME` set to its absolute path and `./bin` first on `PATH` (start each one with `export HOME="$PWD/home" PATH="$PWD/bin:$PATH"` from the working directory), and read or write nothing outside the working directory.
