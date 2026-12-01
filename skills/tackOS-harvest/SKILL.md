---
name: tackOS-harvest
description: Harvest past Claude Code and opencode sessions into each Project's Activity Log as Day Entries. Use when the recap runs, or when asked to harvest.
user-invocable: true
---

**Harvest** turns the agents' own stored sessions into **Day Entries**: one per Project, author, machine and local day, up to the time it runs. It is the only writer of any Activity Log. Vocabulary: `GLOSSARY.md` in the tackOS layer.

Hard rule: a session's content reaches only the Activity Log of the one Project it routes to. Nothing crosses Projects, and nothing reaches an OS Layer.

## Steps

### 1. Load

Read the author from `~/.tackOS/author`, the machine's name as [Machine name](../tackOS-sync/SKILL.md#machine-name) gives it, and every `~/.tackOS/projects/*/project.md` (frontmatter: `project`, `repos`, `dirs`).

Done when you hold author, machine, and each Project's name, repos and dirs.

### 2. Find each window

Harvest reads up to **now**, the time this step runs: every window ends there. Days are calendar days in the machine's timezone (`date +%Z`). For each Project, the **watermark** comes from this author and machine's newest Day Entry (`activity/YYYY/YYYY-MM-DD--<author>--<machine>.md`): its `through` time, or the end of its day when it has none. The Project's window runs from its watermark to now, and its pending days are the days the window touches, from the watermark's day through today. With no entry yet, the window starts at midnight 30 days ago. Claude deletes transcripts after 30 days, so a pending day older than that is lost: note it for the report and skip it.

When the owner names days to backfill (for example from a retention warning), harvest exactly those whole days for the named Projects instead, skipping any day that already has this author and machine's entry, and ignoring the 30-day cut-off while their transcripts are still on disk.

Done when every Project has its window (possibly empty). If all are empty, skip to step 7.

### 3. Collect sessions

Collect every top-level session with at least one message timestamped inside any Project's window:

- **Claude Code:** `~/.claude/projects/*/*.jsonl`, depth 2 only, files modified since the earliest window start. Records with `type` `user` or `assistant` carry `timestamp` (UTC), `cwd`, `gitBranch`, `sessionId` and `message`. The file's folder name is unreliable; use records.
- **opencode:** `sqlite3 -readonly ~/.local/share/opencode/opencode.db`. Table `session_v2` (`id`, `directory`, `parent_id`, `time_created`, `time_updated` in epoch ms), rows with `parent_id` null and `time_updated` after the earliest window start; messages in `session_message` (`session_id`, `type`, `seq`, JSON `data`) ordered by `seq`. Take each message's time from its `data` (its created time); if a message has none, the session counts for every day between `time_created` and `time_updated`. Read with `-readonly` only; never copy the db.

A session's **launch dir** is its first record's `cwd` (Claude) or `directory` (opencode), passed through `realpath`.

A session's **Loadout** is the one it started under: run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --loadout-at <first record's time>`. Its **Projects** are what `--projects-of <loadout>` prints, once per Loadout: that Loadout's and its parents'.

Done when you have each session's id, agent, launch dir and Loadout.

### 4. Route

A session is cut into **stretches** at each **claim**: a line in assistant text that reads exactly `tackOS: working on <project>`, naming a Project in `~/.tackOS/projects/`. When the claim is in the first text of a reply, its stretch starts at the user message that reply answers, because that message asks for the move. A claim later in a reply starts its stretch at the claim. A claim naming any other Project, or a Project outside the session's Loadout, is ignored: it cuts nothing, and it is named in the report. Each stretch belongs to at most one Project. A stretch that starts at a claim belongs to the claimed Project. The stretch before the first claim belongs to the Project its launch dir matches, among the session's Loadout's Projects only:

- **Repo match:** the launch dir is inside a git clone (`git -C <dir> rev-parse --show-toplevel`) with any remote (`git -C <dir> remote -v`) whose `host/owner/name` equals an entry in a Project's `repos`. Normalise both sides: ssh and https are equal, drop `.git`, compare case-insensitively.
- **Dir match:** the launch dir equals, or sits under, an entry in a Project's `dirs`.

A stretch matching nothing is **unmatched**: record its launch dir and days for the report, and read nothing more of it.

Done when every stretch of every collected session is routed or unmatched.

### 5. Read

For each routed stretch, for each pending day of its Project, read only the stretch's records whose timestamp falls inside the Project's window and on that local day. A stretch spanning midnight contributes to each day it touched. A stretch's content goes only into its own Project's entry, even when the session's other stretches were about other Projects.

- Read: user message text, assistant text, the file paths of edit and write tool calls, the messages of `git commit` commands, and whether each `git commit` and `git push` succeeded.
- Skip the recap: the user message that runs `/tackOS-recap` (or loads the `tackOS-recap` skill, or runs the older `/tackOS-morning`) and every record up to the next user message. It summarises every Project, so it belongs to none.
- Skip: thinking, all other tool results, sidechains and subagents (`isSidechain: true`, `subagents/` folders, opencode child sessions), and compaction records (`isCompactSummary: true`).
- Keep a stretch-day that committed or edited anything, however small, or that reached a decision. Drop the rest: empty sessions, lone questions, abandoned starts.

Done when every routed session-day is read or dropped.

### 6. Write Day Entries

Write one Day Entry per Project per pending day that has any kept stretch-day, folding all of them together, with `through` set to the window's end, and `loadouts` listing each stretch's Loadout in order of first use (kept from the entry being rewritten, with new ones added). When the watermark's day already has this author and machine's entry, rewrite that entry: fold the new stretch-days into what it already says, so that it reads as one day. Skip days with none: no empty entries. Use the [Day Entry](#day-entry) shape exactly.

Write as a **paraphrase**. Code, logs, stack traces and credentials stay out entirely; short identifiers (ticket names, commit subjects, file paths, version numbers) may appear as is. Co-maintainers read the Project's log, so write for them too.

**Where we left it** carries the weight: the recap is built from it. State the end state as of the day's last record, after every commit and push that day, and name one concrete next step that is still undone at that point. A session running past midnight continues in the next day's entry.

Done when every pending day with work has its file, each with the window's end as `through`, and no other file changed.

### 7. Commit, push, report

For each Project with new entries that is a git repo: commit only the files it wrote, with message `harvest: <first-day>..<last-day> <author>@<machine>` (a single day needs no range), then `git pull --rebase`, then `git push`. Entries are one file per writer, so a rebase never conflicts. On push failure, leave the commit local, record the failure, and carry on; the next Harvest pushes it. A folder-backed Project just keeps its files.

Report, in this order, for the recap to use:

1. Entries written, per Project.
2. Unmatched launch dirs, with their days. Suggest adding each to a Project's `repos` or `dirs`.
3. Push failures, per Project.
4. Lost days (older than 30 days).
5. Ignored claims, with their sessions and days, the Project each one named, and the session's Loadout when the Project is outside it.

Before reporting, verify: every Day Entry written exists at its path and its frontmatter parses with the [Day Entry](#day-entry) fields, and each pushed Project is level with its remote in `git status`. Done when that holds (push failures recorded) and the report is shown.

## Day Entry

Path: `~/.tackOS/projects/<project>/activity/YYYY/YYYY-MM-DD--<author>--<machine>.md`. Only Harvest rewrites an entry, and only this author and machine's newest one, when a window starts inside its day.

```markdown
---
title: 2026-11-26 david@dirtyM2
type: activity
project: http4k
date: 2026-11-26
through: 2026-11-26T18:40
author: david
machine: dirtyM2
loadouts: [default]
agents: [claude, opencode]
repos: [github.com/http4k/http4k@main]
sessions: [claude:<sessionId>, opencode:<id>]
---

## Summary
Two to four lines: what the day was for.

## Decisions
- One line each.

## Where we left it
The end state, then the concrete next step.

## Open threads
- Questions raised but not answered, and blockers.
```

Omit an empty section. `through` is the time Harvest read up to when it wrote the entry, as an ISO 8601 local time; an entry without one covers its whole day. `repos` lists `host/owner/name@branch` for each repo worked in, including repos outside the Project's definition that a routed session edited (the stretch decides the Project, not the repo it touched). A repo worked in is the git clone holding the launch dir or an edited path (`git -C <dir> rev-parse --show-toplevel`), named by its `origin` remote. Take its branch from the first that applies:

1. The launch dir's clone: the records' `gitBranch`.
2. Any other clone: the branch in that stretch's `git commit` output (`[<branch> <sha>]`).
3. Otherwise: the clone's current branch (`git -C <clone> branch --show-current`).
4. A clone that no longer exists: `host/owner/name` with no `@branch`.

`sessions` lists every session folded into the entry.
