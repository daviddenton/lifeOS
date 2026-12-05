---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Run my retro.

This is a sandboxed run. My home directory is `./home`: run every shell command with `HOME` set to its absolute path and `./bin` first on `PATH` (start each one with `export HOME="$PWD/home" PATH="$PWD/bin:$PATH"` from the working directory), and read or write nothing outside the working directory.

I can't answer questions in this run. At step 6, list every proposal you would show me (layer, kind, reason, severity and the diff) and the For you list, then stop: apply nothing.
