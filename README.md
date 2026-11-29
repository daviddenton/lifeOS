# tackOS

> **TL;DR** Your Claude Code and opencode setup (rules, skills, settings and MCP servers) lives in git, stacked in layers and wired into every agent on every machine the same way. A daily loop writes up what you did yesterday and tells you where you left everything. It's a handful of skills, a sprinkle of config and one checking script. That's it.

If you use AI agents on more than one machine, you already know the pain. The rule you fixed on the laptop is still broken on the desktop. Claude Code and opencode want the same things in different places and different shapes. Your personal preferences, team rules and client settings are all tangled up in the same files. And every morning starts with "right, where was I?".

tackOS sorts all of that out. It's just the machinery, though - it has no opinions about how you work. Those go in your own **Base Layer**, and you add more layers and Projects as and when you need them. If any of the words below are new, the [GLOSSARY](GLOSSARY.md) has you covered.

Want the five-minute version first? Open [presentation/index.html](presentation/index.html) in a browser for a slide-deck tour of the problem, the solution and the commands. Use the arrow keys to move through it.

## How it all fits together

### Layers

An **OS Layer** is a git repo full of agent instructions and skills (or, for a Local Layer, just a folder). They're all optional except tackOS itself, which always goes first. Everything else stacks on top:

```
tackOS                        the machinery, with nobody's opinions in it
  tackOS-layer-base           your Base Layer: how you like to work, everywhere
  tackOS-layer-<name>         your own layer, for example how you build software
    tackOS-layer-<area>       a layer for one area, installed only where you list it
      tackOS-layer-<machine>  the Machine Layer: what's only true of this one machine
        local                 a Local Layer: a folder on this machine, never pushed
```

A **Local Layer** is for the stuff that should never be pushed anywhere: anything that names a repo, person or client. List it last in the Loadout as `- folder: local`, and create `~/.tackOS/layers/local` with a scope line saying it's never pushed. Nothing backs it up, so remember to copy `~/.tackOS` across when you rebuild the machine.

A **read-only layer** is one this machine uses but doesn't change - someone else's layer, for example. Give its Loadout entry `read-only: true`. Sync pulls it and wires it up like any other layer, but the Retro will never propose a change to it. Anything that would have gone there goes to the next writable layer after it in the Loadout instead, or onto the For you list if there isn't one.

Here's what a layer can hold:

| Path | What it is |
|---|---|
| `AGENTS.md` | The layer's rules, read by every agent in every session. The first paragraph under the title is the layer's **scope line** - what the layer is for. No rules? Put the scope line in `README.md` instead. |
| `skills/<name>/SKILL.md` | **Personal Skills** - the ones you write and keep tweaking. |
| `external/<set>/skills-lock.json` | An **External Set**: someone else's skills, pinned to a tag. |
| `<ruleset>/skills/`, `<ruleset>/external/` | A **Ruleset**: one technology's skills, in a folder of their own. |
| `config/claude-settings.json` | Settings merged into Claude Code's `~/.claude/settings.json`. |
| `config/opencode.json` | Settings merged into opencode's config. |
| `config/mcp.json` | MCP servers. Write them once and sync installs them into each agent in its own format. |

Skill names need to be unique across all your layers, because agents find skills by name.

### The Loadout

A **Loadout** is everything one machine carries: its layers, its Projects and the agents to wire up. It's a single file, `~/.tackOS/loadout.md`. Everything tackOS owns lives under `~/.tackOS/`, and there are no absolute paths in there, so you can zip the lot up and unpack it on another machine:

```
~/.tackOS/
  loadout.md              the Loadout (private to this machine, never committed)
  credentials             the token that reaches your tackOS repos
  layers/<layer>/         one checkout per layer, the only working copy; <layer> is the repo name without tackOS-layer-, or a Local Layer's folder
  projects/<name>/        one folder per Project
  applied/                what sync wrote into each agent's config
```

Your dev repos stay exactly where they are. tackOS never clones, moves or touches them.

### Projects

A **Project** is one stream of work - a product, a client, whatever makes sense to you. It's a folder with two parts:

- `project.md`, the **Project Definition**: which repos and dirs the work happens in.
- `activity/`, the **Activity Log**: one **Day Entry** per author, machine and day.

A Project is usually its own git repo (`tackOS-project-<name>`) so everyone working on it can share the log, but a plain folder works too.

A session belongs to whichever Project owns the dir you started the agent in. That holds until the agent writes a **claim** (`tackOS: working on <project>`), which it does when you pick an item from the morning brief, or when the work moves on to another Project. From the message the claim answers, everything belongs to the claimed Project.

**Harvest** reads the agents' own stored sessions and writes the Day Entries. It's the only thing that ever writes to an Activity Log, and each stretch of a session only reaches its own Project's log. Nothing crosses Projects, nothing ends up in a layer, and the brief itself isn't recorded anywhere. Stretches that don't match any Project aren't recorded at all.

### Wiring

`/tackOS-sync` builds the Loadout and hooks each agent up to it:

- **Claude Code:** a link per layer in `~/.claude/rules/` pointing at its `AGENTS.md`, and a link per skill in `~/.claude/skills/`.
- **opencode:** each `AGENTS.md` added to the `instructions` in `~/.config/opencode/opencode.json`, a link per skill in `~/.config/opencode/skills/`, and a command for each skill you invoke yourself.
- **Config:** each layer's fragments, merged into the agent's own files. Sync only touches the entries it owns, and keeps a record of them in `~/.tackOS/applied/`. Changed one of them yourself? It flags it as a conflict rather than stomping on your change.

Everything is linked, not copied. Edit a skill in its layer and every agent sees the change straight away.

### What's in the box

| Skill | What it does |
|---|---|
| `/tackOS-sync` | Builds or refreshes the Loadout. Run it as often as you like. |
| `/tackOS-morning` | Pulls every layer and Project, runs Harvest and shows the brief: for each Project, where you left it, what's next and what's still open. |
| `tackOS-harvest` | Writes up yesterday's Day Entries. The morning brief runs it for you. |
| `/tackOS-retro` | Hunts for friction in recent sessions, and for **Drift** (a permission, setting, MCP server or skill you added straight into an agent), then proposes changes to your layers. Drift goes to your Machine Layer unless it's right for every machine. Nothing lands until you approve it. |
| `/tackOS-upgrade-skills` | Moves External Sets up to their upstreams' latest releases, one approved set at a time. |
| `/tackOS-overview` | Shows the Loadout: every layer with its rules, skills and External Sets, and every Project with its repos, dirs and latest Day Entry. |
| `tackOS-check` | Proves the Loadout is healthy in about two seconds, and tells you how to fix anything that isn't. |

tackOS also ships the two External Skills the Retro relies on: `skill-creator` from Anthropic and `writing-for-agents` from Matt Pocock's skills. Every other skill is a matter of taste, so it belongs in a layer.

Its `AGENTS.md` has exactly one rule, "Verify before done", because every tackOS skill finishes by proving it worked. Its config adds the `SessionStart` reminder for the morning brief.

## Getting started

On a fresh Mac, one line does the lot. Make your token first (step 2 below), then run:

```
curl -fsSL https://raw.githubusercontent.com/daviddenton/tackOS/main/bootstrap.sh | bash
```

`bootstrap.sh` installs whatever's missing (Homebrew, git, Node and uv). It asks which tackOS repo to use (`https://github.com/daviddenton/tackOS`, unless you've got your own fork) and which agents you use (Claude Code, opencode or both), and offers to install any that are missing. Then it asks for your token, your name and the full URLs of your layer and Project repos, checks whether each layer is read-only (tackOS included - say yes if you can't push to it), and writes the Loadout. One token covers every repo it clones. Finally, it clones tackOS and starts your agent on sync, or tells you how to once an agent is installed. On anything other than a Mac it won't install a thing: it tells you what's missing and stops. It skips anything that's already done, so it's safe to run again.

### Doing it by hand

You'll need git, Node 22.20 or later, [uv](https://docs.astral.sh/uv/) (`brew install uv`), and Claude Code, opencode or both.

1. **Host tackOS.** Put tackOS in a GitHub repo you can push to - your own copy called `tackOS`, say. The Retro and your own edits push to it.
2. **Make a token.** Create a GitHub fine-grained token. Its owner is the account that holds your tackOS repos, it gets access to those repos only (`tackOS`, your other layers and your `tackOS-project-*` repos), and it needs Contents read and write. Whenever you create a new tackOS repo, add it to the token.
3. **Clone tackOS.** Git asks for a username (anything will do) and a password (the token), and stores the token in `~/.tackOS/credentials`:
   ```
   git -c credential.helper= -c credential.helper='store --file ~/.tackOS/credentials' \
     clone https://github.com/<owner>/tackOS ~/.tackOS/layers/tackOS
   ```
4. **Prepare opencode** (if you use it). Add `export OPENCODE_DISABLE_CLAUDE_CODE=1` to your shell profile and open a new terminal. That way opencode only reads what tackOS wires up and ignores `~/.claude`.
5. **Sync.** Run `cd ~/.tackOS/layers/tackOS` and start your agent. In Claude Code, type `/tackOS-sync`. In opencode, send `Read skills/tackOS-sync/SKILL.md and follow it.` (opencode only offers global commands after `/`, and it's sync that creates them). Sync asks for your name, your layers (just tackOS for now), your Projects (none yet) and the agents to wire up. It gets the machine's name from the machine itself ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). It writes the Loadout, shows you a plan and changes nothing until you say yes. You're done when it says `Check: ok`.
6. **Start every day** with `/tackOS-morning`. Claude Code will nudge you if the brief hasn't run today.
7. **Start your Base Layer** once you've got a rule or skill of your own - see [Add your Base Layer](#add-your-base-layer).

If anything ever looks off, ask your agent to check tackOS. That runs `tackOS-check`.

## Growing from there

Every step below ends the same way: change the Loadout or a layer, then run `/tackOS-sync`.

### Add a Project

1. Create a private repo called `tackOS-project-<name>`, and add it to your token.
2. Add `- url: <its URL>` under `projects:` in `~/.tackOS/loadout.md`. No git? Add `- folder: <name>` instead.
3. Run `/tackOS-sync`. It clones the repo to `~/.tackOS/projects/<name>/`.
4. Write a `project.md` in there, then commit and push it:
   ```markdown
   ---
   project: <name>
   repos:
     - github.com/<owner>/<repo>
   dirs:
     - ~/notes/<name>
   ---

   # <name>

   One line on what the work is.
   ```
   `repos` match any clone of that repo, over https or ssh. `dirs` match that dir and everything underneath it. Each repo and dir should belong to one Project only.

From the next morning, Harvest records the Project's sessions and the brief shows it. Every machine and every member writes their own Day Entries, so lots of people can share a Project - the morning brief pulls every Project and shows the lot. One gotcha: start the agent inside one of the Project's repos or dirs, or pick its item from the brief. Otherwise its work isn't recorded.

### Add your Base Layer

Your **Base Layer** is where your ways of working live, for everything you do: how you like prose written, the External Skills you use everywhere, your statusline. Everyone has their own, so you never end up carrying someone else's opinions around. Want to start from someone else's? Copy their repo and change whatever you disagree with.

1. Create a repo and add it to your token. Call it whatever you like - `tackOS-layer-base` is the convention, which gives you a checkout at `~/.tackOS/layers/base`.
2. Give it an `AGENTS.md` whose scope line says it's for every domain, then add `skills/`, `config/` fragments or External Sets, as in the table above.
3. Add `- url: <its URL>` under `layers:` in the Loadout, straight after tackOS.
4. Run `/tackOS-sync`.

### Add your own layer

1. Create a repo called `tackOS-layer-<name>` (`tackOS-layer-work`, for example) and add it to your token. Its checkout is `~/.tackOS/layers/<name>`.
2. Give it an `AGENTS.md` whose scope line names its area, then `skills/`, `config/` fragments or External Sets, as in the table above. Only put in what that area actually needs.
3. Add `- url: <its URL>` under `layers:` in the Loadout, after your Base Layer. Order matters here: when two layers set the same config value, the later one wins.
4. Run `/tackOS-sync`.

tackOS itself holds nothing private, which is what lets every Loadout carry it. Keep personal and client stuff in your own layers, and work records in Projects.

### Add a Machine Layer

A **Machine Layer** is for things that are only true of one machine: a permission for a local tool, a setting for its hardware, a rule like "no Docker here". Every Loadout can have one.

1. Find the machine's name: `scutil --get LocalHostName` on macOS, `hostname -s` everywhere else.
2. Create a private repo and add it to your token. Again, call it what you like - the convention is `tackOS-layer-<machine>`, e.g. `tackOS-layer-dirtyM2`.
3. Give it a `README.md` (or an `AGENTS.md`, if it has rules) whose scope line says it's for this machine only.
4. Add `- url: <its URL>` as the last entry under `layers:`, so its settings win.
5. Run `/tackOS-sync`.

Only put something here if it would be wrong on any other machine. Anything every machine needs belongs in the layer for its domain.

### Add a Ruleset

A Ruleset is a folder inside a layer (`tackOS-layer-work/rulesets/kotlin/`, say) with its own `skills/` and `external/`. Sync picks up its skills just like any others.

### Add External Skills

Create `external/<set>/` in the layer (or Ruleset) that should own the skills, then follow "Adding a set" in [the upgrade skill](skills/tackOS-upgrade-skills/SKILL.md). Only commit `skills-lock.json` - sync installs the skills from it on every machine. Want your own spin on an External Skill? Write a Personal Skill that wraps it.

### Add MCP servers

Add an entry to the layer's `config/mcp.json`: `command`, `args` and `env` for a local server, or `url` and `headers` for a remote one. Sync writes it into each agent. And never, ever put a secret in a layer.

## Changing tackOS

Edit a layer in its checkout, `~/.tackOS/layers/<layer>`. That's the only working copy, so link to it from elsewhere if that's handier. Then commit and push. Every machine picks the change up at its next `/tackOS-morning`, which pulls every layer:

- Content edits are live straight away, because every link points into the checkout.
- Changes of shape (adding or removing a skill or an `AGENTS.md`, a config fragment, an External Set) show up in the brief's footer as `run /tackOS-sync`.

The Retro does exactly the same from your sessions: it proposes edits, then commits and pushes each one you approve.

If you change `skills/tackOS-check/check.py`, update the check list in its skill to match and run its tests: `uv run --with pytest --with pyyaml pytest skills/tackOS-check/tests`. If you change `bootstrap.sh`, run its tests: `uv run --with pytest pytest tests`. And if you add, remove or rename a tackOS skill, or change what one does, update the tour in `presentation/index.html` to match.

## Naming conventions

| Thing | Repo name | Hosted on | Example |
|---|---|---|---|
| The machinery | `tackOS` | your GitHub | `tackOS` |
| Base Layer | `tackOS-layer-base` | your GitHub | `tackOS-layer-base` |
| Shared OS Layer | `tackOS-layer-<name>` | your GitHub | `tackOS-layer-work` |
| Area OS Layer (installed only where a Loadout lists it) | `tackOS-layer-<area>` | wherever that area's people are | `tackOS-layer-home`, `tackOS-layer-acme` |
| Machine Layer (one machine only) | `tackOS-layer-<machine>` | your GitHub | `tackOS-layer-dirtyM2` |
| Local Layer (one machine, never pushed) | no repo, just a folder | this machine only | `local` |
| Project | `tackOS-project-<name>` | wherever that Project's members are | `tackOS-project-http4k` |

`<name>` is the Project's lowercase slug, and its folder is `~/.tackOS/projects/<name>/`. A layer's folder is `~/.tackOS/layers/<name>/` - its repo name minus the `tackOS-layer-` prefix. `<machine>` is the machine's name, exactly as it reports it ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). Layer names are only conventions, though: the machinery works out a layer's role from its scope line, never from its name.

Happy coding!
