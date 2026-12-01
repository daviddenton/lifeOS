<p><picture><source media="(prefers-color-scheme: dark)" srcset="https://tackos.dev/logo-dark.svg"><img src="https://tackos.dev/logo.svg" width="96" height="96" alt="The tackOS logo: three layers pinned together"></picture></p>

# tackOS

> **TL;DR** tackOS composes your Claude Code and opencode setup (rules, skills, settings and MCP servers) from layers in git. Each machine stacks the layers it needs, and tackOS wires them into every agent in the same way, so a fix reaches everywhere it should, and nowhere it shouldn't. The loop also records what you work on, on every machine, and catches you up on where you left each piece of work.

Using AI agents on more than one machine gets messy quickly. A rule fixed on the laptop is still wrong on the desktop. Claude Code and opencode want the same things in different files and different shapes. Personal preferences, your employer's rules and machine settings end up tangled together in the same files. And when you sit down at a different machine, you have to work out where you left everything.

tackOS is the machinery that deals with this: a set of skills, a little config and one checking script. It has no opinions about how you work. Those go in your own **Base Layer**, along with any other layers and Projects you add later. The [GLOSSARY](GLOSSARY.md) defines the terms used below.

For a quicker overview, [tackos.dev](https://tackos.dev) shows the problem, how layers solve it and the loop. [tackos.dev/tour](https://tackos.dev/tour/) is a slide-deck tour of the same story, with the commands. Use the arrow keys to move through it.

## How it all fits together

### Layers

An **OS Layer** is a git repo of agent instructions and skills (or, for a Local Layer, just a folder). Every layer is optional except tackOS itself, which always goes first, and the rest stack on top of it:

```
tackOS                        the machinery, with nobody's opinions in it
  tackOS-layer-base           your Base Layer: how you like to work, everywhere
  tackOS-layer-<name>         your own layer, for example how you build software
    tackOS-layer-<area>       a layer for one area, installed only where you list it
      tackOS-layer-<machine>  the Machine Layer: what's only true of this one machine
        local                 a Local Layer: a folder on this machine, never pushed
```

A **Local Layer** is for anything that should never be pushed, such as a setting that names a repo, person or client. List it in your Loadout as `- folder: local`, and create `~/.tackOS/layers/local` with a scope line saying it's never pushed. Nothing backs it up, so copy `~/.tackOS` across when you rebuild the machine.

A **read-only layer** is one that this machine uses but doesn't change, such as a layer someone else owns. Give its Loadout entry `read-only: true`. Sync pulls and wires it like any other layer, but the Retro never proposes a change to it. A proposal that belongs there goes to the next writable layer after it in the Loadout instead, or onto the For you list if there isn't one. To run a definite version of a layer, give its entry a `ref:` such as `refs/tags/v1.2.0`: a tag or commit pins it, and a pinned layer is read-only without the flag. A branch (`refs/heads/stable`) is followed and stays writable.

A layer can hold any of these:

| Path | What it is |
|---|---|
| `AGENTS.md` | The layer's rules, read by every agent in every session. The first paragraph under the title is the layer's **scope line**, which says what the layer is for. A layer without rules puts its scope line in `README.md` instead. |
| `skills/<name>/SKILL.md` | **Personal Skills**: the ones you write and change yourself. |
| `external/<skillset>/skills-lock.json` | An **External Skillset**: skills from one upstream, pinned to a tag. |
| `<ruleset>/skills/`, `<ruleset>/external/` | A **Ruleset**: one technology's skills, in a folder of their own. |
| `config/claude-settings.json` | Settings merged into Claude Code's `~/.claude/settings.json`. |
| `config/opencode.json` | Settings merged into opencode's config. |
| `config/mcp.json` | MCP servers, written once and installed into each agent in its own format. |

Skill names must be unique across all your layers, because agents find skills by name.

### The Loadout

A **Loadout** is a named set of layers, Projects and agents for one kind of work, such as developing or managing people. A machine holds one or more. Bootstrap names the first one, `default` unless you choose another name. One is the **Active Loadout**: the one your agents are wired to now. `/tackOS-switch <name>` changes it and rewires the agents. A Loadout can `extend` another and add to it, so `manager` can take everything in `default` and add a layer of its own.

Each Loadout lists its own Machine Layer and Local Layer, usually last in the root Loadout. Everything tackOS owns lives under `~/.tackOS/`, with no absolute paths:

```
~/.tackOS/
  loadouts/<name>/loadout.md  one Loadout (private to this machine, never committed)
  loadouts/active         the Active Loadout's name
  loadouts/switches.log   when each Loadout became active, so Harvest knows which one a session ran under
  author                  your name, for Day Entries
  loadouts/<name>/credentials  the token that reaches that Loadout's repos (a child without one uses its parent's)
  layers/<layer>/         one checkout per layer, shared by every Loadout that lists it, the only working copy; <layer> is the repo name without tackOS-layer-, or a Local Layer's folder
  projects/<name>/        one folder per Project
  applied/                what sync wrote into each agent's config
```

Your dev repos stay where they are. tackOS never clones, moves or edits them.

### Projects

A **Project** is one stream of work, such as a product or a client. It's a folder with two parts:

- `project.md`, the **Project Definition**: the repos and dirs where the work happens.
- `activity/`, the **Activity Log**: one **Day Entry** per author, machine and day.

A Project is usually its own git repo (`tackOS-project-<name>`) so that everyone working on it can share the log, but a plain folder works too.

A session belongs to whichever Project owns the dir you started the agent in, until the agent writes a **claim** (`tackOS: working on <project>`). It does that when you pick an item from the recap, or when the work moves to another Project. From the message the claim answers, everything belongs to the claimed Project.

**Harvest** reads the agents' own stored sessions and writes the Day Entries. Nothing else writes to an Activity Log, and each stretch of a session only reaches its own Project's log: nothing crosses Projects, nothing ends up in a layer, and the recap itself isn't recorded. Stretches that don't match any Project aren't recorded at all.

### The loop

The skills below run as one loop, on whichever machine you sit down at:

1. **Start:** `/tackOS-recap` pulls your layers and Projects, harvests your sessions and catches you up.
2. **Work:** the agent claims the Project you're working on.
3. **Record:** Harvest writes your sessions into each Project's Activity Log.
4. **Improve:** `/tackOS-retro` proposes changes to your layers, and each one lands once you approve it.

Approved changes reach every machine at its next recap. In practice you type one command: the recap harvests first, and you run the Retro when you want it.

### Wiring

`/tackOS-sync` builds the Loadout and wires each agent to it:

- **Claude Code:** a link per layer in `~/.claude/rules/` to its `AGENTS.md`, and a link per skill in `~/.claude/skills/`.
- **opencode:** each `AGENTS.md` in the `instructions` of `~/.config/opencode/opencode.json`, a link per skill in `~/.config/opencode/skills/`, and a command for each skill you invoke yourself.
- **Config:** each layer's fragments, merged into the agent's own files. Sync only changes the entries it owns, and records them in `~/.tackOS/applied/`. If you've changed one of those entries yourself, it reports a conflict and leaves your change alone.

Because the agents get links into the checkouts, editing a skill in its layer changes it for every agent straight away.

### What's in the box

| Skill | What it does |
|---|---|
| `/tackOS-sync` | Builds or refreshes the Loadout. It's safe to run again at any time. |
| `/tackOS-switch` | Makes another Loadout the Active Loadout and rewires the agents to it. With no name, it asks which one, unless there's only one other. |
| `/tackOS-manage` | Reshapes tackOS with you: a new Loadout, a skill moved to another layer, a layer split in two, a Project moved between Loadouts. It shows the exact change and makes it only once you approve it. |
| `/tackOS-recap` | Pulls every layer and Project, runs Harvest and shows the recap: for each Project, where you left it, the next step and what's still open. |
| `/tackOS-harvest` | Writes the Day Entries for everything since its last run, today included. The recap runs it. |
| `/tackOS-retro` | Looks for friction in recent sessions, and for **Drift** (a permission, setting, MCP server or skill you added in the agent itself), then proposes changes to your layers. Drift goes to your Machine Layer unless it's right for every machine. Each change only lands once you approve it. |
| `/tackOS-upgrade-skills` | Moves External Skillsets to their upstreams' latest releases, one approved skillset at a time. |
| `/tackOS-overview` | Shows the Loadout: every layer with its rules, skills and External Skillsets, and every Project with its repos, dirs and latest Day Entry. |
| `tackOS-check` | Proves the Loadout is sound in about two seconds, with a fix for each failure. |

Each skill has a reference page at [tackos.dev/docs/skills](https://tackos.dev/docs/skills/).

tackOS also brings the two External Skills that the Retro uses: `skill-creator` from Anthropic and `writing-for-agents` from Matt Pocock's skills. Every other skill is a matter of taste, so it belongs in a layer.

Its `AGENTS.md` has one rule, "Verify before done", because every tackOS skill finishes by proving its result. Its config adds the `SessionStart` reminder for the recap.

## Getting started

On a new Mac, one line does the lot. Make your token first (step 2 below), then run:

```
curl -fsSL https://tackOS.dev/bootstrap.sh | bash
```

`bootstrap.sh` installs whatever's missing (Homebrew, git, Node and uv). It asks which tackOS repo to use (`https://github.com/tackOS-dev/tackOS`, unless you have your own fork), and when that repo has version tags, which version to run (the latest by default; `main` follows its default branch) and which agents you use (Claude Code, opencode or both), and offers to install any that are missing. Then it asks for your token, your name and the full URLs of your layer and Project repos, asks whether each layer is read-only (including tackOS: say yes if you can't push to it), and writes the Loadout. The one token covers every repo it clones. Finally, it clones tackOS and starts your agent on sync, or tells you how to once an agent is installed. On anything other than a Mac it installs nothing: it lists what's missing and stops. It skips any step that's already done, so you can run it again.

### Doing it by hand

You'll need git, Node 22.20 or later, [uv](https://docs.astral.sh/uv/) (`brew install uv`), and Claude Code, opencode or both.

1. **Host tackOS.** Put tackOS in a GitHub repo you can push to, such as your own copy called `tackOS`. The Retro and your own edits push to it.
2. **Make a token.** Create a GitHub fine-grained token, owned by the account that holds your tackOS repos, with access to those repos only (`tackOS`, your other layers and your `tackOS-project-*` repos) and Contents read and write. Add each new tackOS repo to the token when you create it. If your repos sit under more than one owner, such as your own account and your company's organisation, a fine-grained token won't reach them all, because each one belongs to a single owner. Use a classic token with the `repo` scope instead. Bear in mind it reaches every repo your account can, so it's a bigger key to lose.
3. **Clone tackOS.** Git asks for a username (anything will do) and a password (the token), and stores the token with your first Loadout, `default`:
   ```
   git -c credential.helper= -c credential.helper='store --file ~/.tackOS/loadouts/default/credentials' \
     clone https://github.com/<owner>/tackOS ~/.tackOS/layers/tackOS
   ```
4. **Prepare opencode** (if you use it). Add `export OPENCODE_DISABLE_CLAUDE_CODE=1` to your shell profile and open a new terminal, so that opencode only reads what tackOS wires up and ignores `~/.claude`.
5. **Sync.** Run `cd ~/.tackOS/layers/tackOS` and start your agent. In Claude Code, type `/tackOS-sync`. In opencode, send `Read skills/tackOS-sync/SKILL.md and follow it.` (opencode only offers global commands after `/`, and sync is what creates them). Sync asks for your name, your layers (just tackOS for now), your Projects (none yet) and the agents to wire up, and takes the machine's name from the machine itself ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). It writes the Loadout, shows you a plan and changes nothing until you say yes. It finishes with `Check: ok`.
6. **Get a recap** with `/tackOS-recap` whenever you sit down to work. Claude Code reminds you if it hasn't run today.
7. **Start your Base Layer** once you have a rule or skill of your own: see [Add your Base Layer](#add-your-base-layer).

If anything looks wrong, ask your agent to check tackOS. That runs `tackOS-check`.

## Growing from there

Each step below ends the same way: change a Loadout or a layer, then run `/tackOS-sync`.

### Add a Project

1. Create a private repo called `tackOS-project-<name>`, and add it to your token.
2. Add `- url: <its URL>` under `projects:` in the Loadout's `~/.tackOS/loadouts/<name>/loadout.md`. For a Project without git, add `- folder: <name>` instead.
3. Run `/tackOS-sync`. It clones the repo to `~/.tackOS/projects/<name>/`.
4. Write `project.md` there, then commit and push it:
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
   `repos` match any clone of that repo, over https or ssh. `dirs` match that dir and everything under it. Give each repo and dir to one Project only.

From the next recap, Harvest records the Project's sessions and the recap shows it. Each machine and member writes their own Day Entries, so several people can share a Project, and the recap pulls and shows every Project. To get the work recorded, start the agent inside one of the Project's repos or dirs, or pick the Project's item from the recap.

### Add your Base Layer

Your **Base Layer** holds your ways of working for everything you do: how you like prose written, the External Skills you use everywhere, your statusline. Everyone has their own, so nobody ends up carrying someone else's opinions around. To start from someone else's, copy their repo and change whatever you disagree with.

1. Create a repo and add it to your token. Any name works, but `tackOS-layer-base` is the convention, which gives you a checkout at `~/.tackOS/layers/base`.
2. Give it an `AGENTS.md` whose scope line says it's for every domain, then add `skills/`, `config/` fragments or External Skillsets, as in the table above.
3. Add `- url: <its URL>` under `layers:` in the Loadout, straight after tackOS.
4. Run `/tackOS-sync`.

### Add your own layer

1. Create a repo called `tackOS-layer-<name>` (`tackOS-layer-work`, for example) and add it to your token. Its checkout is `~/.tackOS/layers/<name>`.
2. Give it an `AGENTS.md` whose scope line names its area, then `skills/`, `config/` fragments or External Skillsets, as in the table above. Only put in what that area needs.
3. Add `- url: <its URL>` under `layers:` in the Loadout, after your Base Layer. Order matters here: when two layers set the same config value, the later one wins.
4. Run `/tackOS-sync`.

tackOS itself holds nothing private, which is what lets every Loadout carry it. Keep personal and client matters in your own layers, and work records in Projects.

### Add a Machine Layer

A **Machine Layer** holds what's only true of one machine: a permission for a local tool, a setting for its hardware, or a rule like "no Docker here". Every Loadout can have one.

1. Find the machine's name: `scutil --get LocalHostName` on macOS, `hostname -s` everywhere else.
2. Create a private repo and add it to your token. Any name works, but the convention is `tackOS-layer-<machine>`, such as `tackOS-layer-dirtyM2`.
3. Give it a `README.md` (or an `AGENTS.md`, if it has rules) whose scope line says it's for this machine only.
4. Add `- url: <its URL>` as the last entry under `layers:`, so its settings win.
5. Run `/tackOS-sync`.

Only put something here if it would be wrong on any other machine. Anything every machine needs belongs in the layer for its domain.

### Add a Ruleset

A Ruleset is a folder inside a layer, such as `tackOS-layer-work/rulesets/kotlin/`, with its own `skills/` and `external/`. Sync finds its skills like any others.

### Add External Skills

Create `external/<skillset>/` in the layer (or Ruleset) that should own the skills, then follow "Adding a skillset" in [the upgrade skill](skills/tackOS-upgrade-skills/SKILL.md). Only commit `skills-lock.json`: sync installs the skills from it on every machine. To customise an External Skill, write a Personal Skill that wraps it.

### Add MCP servers

Add an entry to the layer's `config/mcp.json`: `command`, `args` and `env` for a local server, or `url` and `headers` for a remote one. Sync writes it into each agent. Never put a secret in a layer.

## Changing tackOS

Edit a layer in its checkout, `~/.tackOS/layers/<layer>`. That's the only working copy, so link to it from elsewhere if that's handier. Then commit and push. Every machine picks the change up at its next `/tackOS-recap`, which pulls every layer:

- Content edits are live straight away, because every link points into the checkout.
- Changes of shape (adding or removing a skill or an `AGENTS.md`, a config fragment, an External Skillset) show up in the recap's footer as `run /tackOS-sync`.

The Retro works the same way from your sessions: it proposes edits, then commits and pushes each one you approve.

If you change `skills/tackOS-check/check.py`, update the check list in its skill to match and run its tests: `uv run --with pytest --with pyyaml pytest skills/tackOS-check/tests`. If you change `bootstrap.sh`, run its tests: `uv run --with pytest pytest tests`. If you add, remove or rename a tackOS skill, or change what one does, update the landing page and the tour on [tackos.dev](https://tackos.dev) to match.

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

`<name>` is the Project's lowercase slug, and its folder is `~/.tackOS/projects/<name>/`. A layer's folder is `~/.tackOS/layers/<name>/`, which is its repo name without the `tackOS-layer-` prefix. `<machine>` is the machine's name, exactly as it reports it ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). Layer names are only conventions, though: the machinery works out a layer's role from its scope line, never from its name.

Happy coding!
