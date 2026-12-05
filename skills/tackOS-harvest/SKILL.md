---
name: tackOS-harvest
description: Harvest past agent sessions into each Project's Activity Log as Day Entries. Use when the recap runs, or when asked to harvest.
user-invocable: true
---

**Harvest** turns the agents' own stored sessions into **Day Entries**: one per Project, author, machine and local day, up to the time it runs. It is the only writer of any Activity Log. Vocabulary: `GLOSSARY.md` in the tackOS layer.

Hard rule: a session's content reaches only the Activity Log of the one Project it routes to. Nothing crosses Projects, and nothing reaches an OS Layer.

## Steps

### 1. Load

Read the author from `~/.tackOS/author`, the machine's name as [Machine name](../tackOS-sync/SKILL.md#machine-name) gives it, and every `~/.tackOS/projects/*/project.md` (frontmatter: `project`, `repos`, `dirs`).

Done when you hold author, machine, and each Project's name, repos and dirs.

### 2. Find each window

Harvest reads up to **now**, the time this step runs: every window ends there. Days are calendar days in the machine's timezone (`date +%Z`). For each Project, the **watermark** comes from this author and machine's newest Day Entry (`activity/YYYY/YYYY-MM-DD--<author>--<machine>.md`): its `through` time, or the end of its day when it has none. The Project's window runs from its watermark to now, and its pending days are the days the window touches, from the watermark's day through today. With no entry yet, the window starts at midnight 30 days ago. An agent that deletes its sessions (its Sessions section in [Agents](../tackOS-sync/SKILL.md#agents)) loses the days older than it keeps them: note each lost day for the report and skip it.

When the owner names days to backfill (for example from a retention warning), harvest exactly those whole days for the named Projects instead, skipping any day that already has this author and machine's entry, and ignoring the 30-day cut-off while their transcripts are still on disk.

Done when every Project has its window (possibly empty). If all are empty, skip to step 6.

### 3. Collect and route

Run `uv run --script ~/.tackOS/layers/tackOS/skills/tackOS-check/check.py --stretches <earliest window start>`. It reads every agent's top-level sessions, cuts each into stretches at its claims, and routes each stretch as [Routing](#routing) says. Each line is one stretch: `<agent>:<session>  <loadout>  <project>  <first>  <last>  <launch dir>`, with `unmatched` for a stretch that matches no Project. Each `ignored` line is a claim that named no Project of its session's Loadout.

Keep each stretch whose times overlap its Project's window. Note for the report each `unmatched` stretch's launch dir and days, and each `ignored` line.

Done when you hold each kept stretch's session, Loadout and Project, and the unmatched dirs and ignored claims.

### 4. Read

For each Project with a kept stretch, run `…check.py --extract <project> <its window start>`. For a backfill, give the first named day's midnight and read only the named days. The extract prints each local day as `## <date>`, then each of the Project's stretches that day (`<agent>:<session>  <launch dir>  <branch>`) with its owner and agent messages, edited files, and `git commit` and `git push` results. The recap run, thinking, other tool results, compaction records and sub-agents' sessions are already gone from it.

Keep a stretch-day that committed or edited anything, however small, or that reached a decision. Drop the rest: empty sessions, lone questions, abandoned starts.

Done when every stretch-day in every extract is kept or dropped.

### 5. Write Day Entries

Write one Day Entry per Project per pending day that has any kept stretch-day, folding all of them together, with `through` set to the window's end, and `loadouts` listing each stretch's Loadout in order of first use (kept from the entry being rewritten, with new ones added). When the watermark's day already has this author and machine's entry, rewrite that entry: fold the new stretch-days into what it already says, so that it reads as one day. Skip days with none: no empty entries. Use the [Day Entry](#day-entry) shape exactly.

Write as a **paraphrase**. Code, logs, stack traces and credentials stay out entirely; short identifiers (ticket names, commit subjects, file paths, version numbers) may appear as is. Co-maintainers read the Project's log, so write for them too.

**Where we left it** carries the weight: the recap is built from it. State the end state as of the day's last record, after every commit and push that day, and name one concrete next step that is still undone at that point. A session running past midnight continues in the next day's entry.

**Open threads** is the Project's whole list of [open threads](../../GLOSSARY.md), not only the day's, so the newest entry is the one place to find them. When you rewrite an entry, start from its own Open threads. For a new entry, start from the Project's newest Day Entry, from any author or machine (fold together the entries that share that day):

- Copy each thread forward word for word, with its `(since YYYY-MM-DD)` date. A thread without a date takes the date of the entry it is in.
- Take a thread off the list only when the day's work settled it, or the owner closed or dropped it. Then add `Closed: <its words> (since <its date>)` to Decisions, followed by how it ended.
- Add each new question or blocker with the day's date. When the day's next step replaces an earlier entry's next step that was neither done nor dropped, add the earlier step as a thread with that entry's date.
- Put one thread in each bullet. Split a bullet that holds two threads, and give both parts its date.

Done when every pending day with work has its file, each with the window's end as `through`, and no other file changed.

### 6. Commit, push, report

For each Project with new entries that is a git repo: commit only the files it wrote, with message `harvest: <first-day>..<last-day> <author>@<machine>` (a single day needs no range), then `git pull --rebase`, then `git push`. Entries are one file per writer, so a rebase never conflicts. On push failure, leave the commit local, record the failure, and carry on; the next Harvest pushes it. A folder-backed Project just keeps its files.

Report, in this order, for the recap to use:

1. Entries written, per Project.
2. Unmatched launch dirs, with their days. Suggest adding each to a Project's `repos` or `dirs`.
3. Push failures, per Project.
4. Lost days (older than their agent keeps sessions).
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
sessions: [claude:<sessionId>, opencode:<id>]  # as each agent's Sessions section names one
---

## Summary
Two to four lines: what the day was for.

## Decisions
- One line each.
- Closed: Should the release script fail on a Slack error? (since 2026-11-24): yes, it now does.

## Where we left it
The end state, then the concrete next step.

## Open threads
- Every thread still open in the Project, one per bullet: Is ticket 9 still needed? (since 2026-11-20)
```

Omit an empty section. `through` is the time Harvest read up to when it wrote the entry, as an ISO 8601 local time; an entry without one covers its whole day. `repos` lists `host/owner/name@branch` for each repo worked in, including repos outside the Project's definition that a routed session edited (the stretch decides the Project, not the repo it touched). A repo worked in is the git clone holding the launch dir or an edited path (`git -C <dir> rev-parse --show-toplevel`), named by its `origin` remote. Take its branch from the first that applies:

1. The launch dir's clone: the branch on the stretch's line in the extract.
2. Any other clone: the branch of that stretch's `git commit` (`commit ok on <branch>`).
3. Otherwise: the clone's current branch (`git -C <clone> branch --show-current`).
4. A clone that no longer exists: `host/owner/name` with no `@branch`.

`sessions` lists every session folded into the entry.

## Routing

`check.py --stretches` applies these rules. Read them to explain a result.

A **claim** is a line in agent text that reads exactly `tackOS: working on <project>`, naming a Project in `~/.tackOS/projects/`. Each claim starts a stretch. A claim in the first text of a reply starts its stretch at the owner message that reply answers, because that message asks for the move. A later claim starts its stretch at the claim. A claim naming a Project outside the session's Loadout (that Loadout's and its parents' Projects, from `check.py --loadout-at` at the session's first message) is ignored: it cuts nothing.

A stretch that starts at a claim belongs to the claimed Project. The stretch before the first claim belongs to the Project, among the Loadout's, that its launch dir (through `realpath`) matches:

- **Repo match:** the launch dir is inside a git clone with any remote whose `host/owner/name` equals an entry in the Project's `repos`. Ssh and https are equal, `.git` is dropped, and case is ignored.
- **Dir match:** the launch dir equals, or sits under, an entry in the Project's `dirs`.

A stretch that matches nothing is `unmatched`.
