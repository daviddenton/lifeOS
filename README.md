# tackOS

tackOS is a portable agent setup for Claude Code and opencode. It stacks layers of rules and skills, wires them into each agent the same way, and runs a daily loop: every morning it records yesterday's work and tells you where you left each piece of work. It is skills, a little config and one checking script, all in git.

tackOS is the machinery only: it holds no one's choices. Your ways of working go in your own **Base Layer**, and you add other layers and Projects when you need them. Vocabulary: [GLOSSARY.md](GLOSSARY.md).

For a short tour of the problem, the solution and the commands, open [docs/tackOS.html](docs/tackOS.html) in a browser. It is a slide deck: move through it with the arrow keys.

## How it fits together

### OS Layers

An **OS Layer** is a git repo of agent instructions and skills (or, for a Local Layer, a folder). Every layer is optional except tackOS, which is always first. Later layers stack on top of it:

```
tackOS                        the machinery, with no one's choices in it
  tackOS-layer-base           your Base Layer: your ways of working for every domain
  tackOS-layer-<name>         your own layer, for example how you build software
    tackOS-layer-<area>       a layer for one area, installed only where you list it
      tackOS-layer-<machine>  the Machine Layer: what is true of one machine only
        local                 a Local Layer: a folder on this machine, never pushed
```

A **Local Layer** holds what can go in no pushed layer: a setting that names a repo, person or client. List it last in the Loadout as `- folder: local`, and make its folder `~/.tackOS/layers/local` with a scope line that says it is never pushed. Nothing backs it up, so copy `~/.tackOS` across when you rebuild the machine.

A **read-only layer** is one this machine uses but does not change, such as a layer someone else owns. Give its Loadout entry `read-only: true`. Sync pulls and wires it like any other layer, but the Retro never proposes a change to it: a proposal that belongs there goes to the next writable layer after it in the Loadout, or to the For you list when none is left.

A layer can hold any of these:

| Path | What it is |
|---|---|
| `AGENTS.md` | The layer's rules. Every agent reads them in every session. Its first paragraph under the title is the layer's **scope line**: what the layer is for. A layer without rules puts its scope line in `README.md`. |
| `skills/<name>/SKILL.md` | **Personal Skills**: skills you write and change yourself. |
| `external/<set>/skills-lock.json` | An **External Set**: skills from one upstream, pinned to a tag. |
| `<ruleset>/skills/`, `<ruleset>/external/` | A **Ruleset**: one technology's skills, in a folder of its own. |
| `config/claude-settings.json` | Settings merged into Claude Code's `~/.claude/settings.json`. |
| `config/opencode.json` | Settings merged into opencode's config. |
| `config/mcp.json` | MCP servers, written once and installed into each agent in its own form. |

Skill names must be unique across all layers, because each agent sees every skill by name.

### The Loadout

A **Loadout** is what one machine carries: its layers, its Projects and the agents to wire. It is one file, `~/.tackOS/loadout.md`. Everything tackOS owns lives under `~/.tackOS/`, which holds no absolute paths, so you can zip it and unpack it on another machine:

```
~/.tackOS/
  loadout.md              the Loadout (private to this machine, never committed)
  credentials             the token that reaches your tackOS repos
  layers/<layer>/         one checkout per layer, the only working copy; <layer> is the repo name without tackOS-layer-, or a Local Layer's folder
  projects/<name>/        one folder per Project
  applied/                what sync wrote into each agent's config
```

Your development repos stay where you keep them. tackOS never clones, moves or edits them.

### Projects

A **Project** is a stream of work, such as one product or one client. It is a folder with two parts:

- `project.md`, its **Project Definition**: the repos and dirs its work happens in.
- `activity/`, its **Activity Log**: one **Day Entry** per author, machine and day.

A Project is usually its own git repo, `tackOS-project-<name>`, so that its members can share the log. It can also be a plain folder.

A session belongs to the Project whose repos or dirs contain the dir you started the agent in, until the agent writes a **claim**, `tackOS: working on <project>`. It does so when you pick an item from the morning brief, or when the work moves to another Project. From the message the claim answers, everything belongs to the claimed Project. **Harvest** reads the agents' own stored sessions and writes the Day Entries. It is the only thing that writes to an Activity Log. Each stretch of a session reaches only its own Project's log: nothing crosses Projects, and nothing reaches a layer. The brief itself is recorded in no log. Stretches that match no Project are not recorded.

### Wiring

`/tackOS-sync` builds the Loadout and connects each agent to it:

- **Claude Code:** a link per layer in `~/.claude/rules/` to its `AGENTS.md`, and a link per skill in `~/.claude/skills/`.
- **opencode:** each `AGENTS.md` in the `instructions` of `~/.config/opencode/opencode.json`, a link per skill in `~/.config/opencode/skills/`, and a command for each skill you invoke yourself.
- **Config:** each layer's fragments, merged into the agent's own files. Sync changes only the entries it owns and records them in `~/.tackOS/applied/`. It never overwrites an entry you changed: it reports it as a conflict.

Content is linked, not copied. When you edit a skill in its layer, every agent sees the change at once.

### The skills tackOS gives you

| Skill | What it does |
|---|---|
| `/tackOS-sync` | Builds or refreshes the Loadout. Safe to run again at any time. |
| `/tackOS-morning` | Pulls every layer and Project, runs Harvest, and shows the brief: per Project, where you left it, the next step and what is still open. |
| `tackOS-harvest` | Writes yesterday's Day Entries. The morning brief runs it. |
| `/tackOS-retro` | Finds friction in recent sessions, and **Drift** (a permission, setting, MCP server or skill you added in the agent itself), and proposes changes to your layers. Drift goes to your Machine Layer unless it is right for every machine. Each change lands only when you approve it. |
| `/tackOS-upgrade-skills` | Moves External Sets to their upstreams' latest releases, one approved set at a time. |
| `/tackOS-overview` | Shows the Loadout: each layer with its rules, skills and External Sets, and each Project with its repos, dirs and latest Day Entry. |
| `tackOS-check` | Proves the Loadout is sound, in about two seconds, and gives the fix for each failure. |

tackOS also brings the two External Skills that the Retro loads: `skill-creator` from Anthropic, and `writing-for-agents` from Matt Pocock's skills. Every other skill is a choice, so it goes in a layer.

Its `AGENTS.md` holds one rule, "Verify before done", because every tackOS skill ends by proving its result. Its config adds the `SessionStart` reminder for the morning brief.

## Start with tackOS alone

On a new Mac, one line does it all. First make your token (step 2 below), then run this:

```
curl -fsSL https://raw.githubusercontent.com/daviddenton/tackOS/main/bootstrap.sh | bash
```

`bootstrap.sh` installs each missing tool (Homebrew, git, Node and uv). It asks for the tackOS repo to use (`https://github.com/daviddenton/tackOS` unless you give your own fork) and which agents you use (Claude Code, opencode or both), and offers to install each one that is missing. It asks for your token, your name and the full URLs of your layer and Project repos, then whether each layer is read-only (tackOS included: say yes for a tackOS you can't push to), and writes the Loadout. The one token serves every repo it clones. Then it clones tackOS and starts your agent on sync, or tells you how to once an agent is installed. On other systems it installs nothing: it names each missing tool and stops. It skips each step that is already done, so you can run it again.

To set up by hand:

You need: git, Node 22.20 or later, [uv](https://docs.astral.sh/uv/) (`brew install uv`), and Claude Code, opencode or both.

1. **Host tackOS.** Put tackOS in a GitHub repo you can push to, for example your own copy named `tackOS`. The Retro and your own edits push to it.
2. **Make a token.** Create a GitHub fine-grained token: owner is the account that holds your tackOS repos, access to those repos only (`tackOS`, your other layers and your `tackOS-project-*` repos), permission Contents read and write. Add each new tackOS repo to the token when you create it.
3. **Clone tackOS.** Git asks for a username (anything) and a password (the token), and keeps the token in `~/.tackOS/credentials`:
   ```
   git -c credential.helper= -c credential.helper='store --file ~/.tackOS/credentials' \
     clone https://github.com/<owner>/tackOS ~/.tackOS/layers/tackOS
   ```
4. **Prepare opencode** (if you use it). Add `export OPENCODE_DISABLE_CLAUDE_CODE=1` to your shell profile and open a new terminal, so that opencode reads only what tackOS wires and ignores `~/.claude`.
5. **Sync.** Run `cd ~/.tackOS/layers/tackOS` and start your agent. In Claude Code, type `/tackOS-sync`. In opencode, send `Read skills/tackOS-sync/SKILL.md and follow it.` (opencode offers only global commands after `/`, and sync is what creates them). Sync asks for your name, your layers (just tackOS for now), your Projects (none yet) and the agents to wire. It takes the machine's name from the machine ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). It writes the Loadout, shows you a plan, and changes nothing until you say yes. It ends with `Check: ok`.
6. **Start each day** with `/tackOS-morning`. Claude Code reminds you when the brief has not run today.
7. **Start your Base Layer** when you have a rule or skill of your own: see [Add your Base Layer](#add-your-base-layer).

If something seems wrong at any time, ask your agent to check tackOS: that runs `tackOS-check`.

## Grow from there

Each step below ends the same way: change the Loadout or a layer, then run `/tackOS-sync`.

### Add a Project

1. Create a private repo named `tackOS-project-<name>`, and add it to your token.
2. Add `- url: <its URL>` under `projects:` in `~/.tackOS/loadout.md`. For a Project without git, add `- folder: <name>` instead.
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

From the next morning, Harvest records the Project's sessions, and the brief shows it. Each machine and member writes its own Day Entries, so several can share a Project: the morning brief pulls every Project and shows all of them. Start the agent inside one of the Project's repos or dirs, or pick the Project's item from the brief, or its work is not recorded.

### Add your Base Layer

Your **Base Layer** holds your ways of working for every domain: rules such as how you like prose written, the External Skills you use everywhere, your statusline. Each owner has their own, so you never carry someone else's choices. To start from another owner's, copy their repo and change what you disagree with.

1. Create a repo, and add it to your token. Any name works; `tackOS-layer-base` is the convention, and its checkout is then `~/.tackOS/layers/base`.
2. Give it an `AGENTS.md` whose scope line says it is for every domain, then `skills/`, `config/` fragments or External Sets, as in the table above.
3. Add `- url: <its URL>` under `layers:` in the Loadout, straight after tackOS.
4. Run `/tackOS-sync`.

### Add your own layer

1. Create a repo named `tackOS-layer-<name>`, for example `tackOS-layer-work`, and add it to your token. Its checkout is `~/.tackOS/layers/<name>`.
2. Give it an `AGENTS.md` whose scope line names its area, then `skills/`, `config/` fragments or External Sets, as in the table above. Put only what that area needs in it.
3. Add `- url: <its URL>` under `layers:` in the Loadout, after your Base Layer. Order matters: when two layers set the same config value, the later layer wins.
4. Run `/tackOS-sync`.

tackOS holds nothing private, so that every Loadout can carry it. Keep personal and client matters in your own layers, and keep work records in Projects.

### Add a Machine Layer

A **Machine Layer** holds what is true of one machine only: a local tool's permission, a setting for its hardware, a rule such as "no Docker here". Every Loadout can have one.

1. Find the machine's name: `scutil --get LocalHostName` on macOS, `hostname -s` elsewhere.
2. Create a private repo, and add it to your token. Any name works; `tackOS-layer-<machine>`, for example `tackOS-layer-dirtyM2`, is the convention.
3. Give it a `README.md` (or an `AGENTS.md`, if it has rules) whose scope line says it is for this machine only.
4. Add `- url: <its URL>` as the last entry under `layers:`, so that its settings win.
5. Run `/tackOS-sync`.

Put a setting here only when it would be wrong on another machine. Anything that every machine needs belongs in the layer for its domain.

### Add a Ruleset

A Ruleset is a folder inside a layer, for example `tackOS-layer-work/rulesets/kotlin/`, with its own `skills/` and `external/`. Sync finds its skills like any other.

### Add External Skills

Create `external/<set>/` in the layer (or Ruleset) that should own the skills, and follow "Adding a set" in [the upgrade skill](skills/tackOS-upgrade-skills/SKILL.md). Commit only `skills-lock.json`. Sync installs the skills from it on every machine. To use your own version of an External Skill, write a Personal Skill that wraps it.

### Add MCP servers

Add an entry to the layer's `config/mcp.json`: `command`, `args` and `env` for a local server, or `url` and `headers` for a remote one. Sync writes it into each agent. Never put a secret in a layer.

## Change tackOS

Edit a layer in its checkout, `~/.tackOS/layers/<layer>`. This is the only working copy, so link to it from elsewhere if you want. Then commit and push. Every machine picks the change up at its next `/tackOS-morning`, which pulls every layer:

- A content edit is live at once, because every link points into the checkout.
- A change of shape (a skill or an `AGENTS.md` added or removed, a config fragment, an External Set) shows in the brief's footer as `run /tackOS-sync`.

The Retro does the same from your sessions: it proposes edits, and it commits and pushes each one you approve.

If you change `skills/tackOS-check/check.py`, change the check list in its skill to match, and run its tests: `uv run --with pytest --with pyyaml pytest skills/tackOS-check/tests`. If you change `bootstrap.sh`, run its tests: `uv run --with pytest pytest tests`. If you add, remove or rename a tackOS skill, or change what one does, update the tour in `docs/tackOS.html` to match.

## Naming standard

| Thing | Repo name | Hosted on | Example |
|---|---|---|---|
| The machinery | `tackOS` | your GitHub | `tackOS` |
| Base Layer | `tackOS-layer-base` | your GitHub | `tackOS-layer-base` |
| Shared OS Layer | `tackOS-layer-<name>` | your GitHub | `tackOS-layer-work` |
| Area OS Layer (installed only where a Loadout lists it) | `tackOS-layer-<area>` | wherever that area's people are | `tackOS-layer-home`, `tackOS-layer-acme` |
| Machine Layer (one machine only) | `tackOS-layer-<machine>` | your GitHub | `tackOS-layer-dirtyM2` |
| Local Layer (one machine, never pushed) | no repo: a folder | this machine only | `local` |
| Project | `tackOS-project-<name>` | wherever that Project's members are | `tackOS-project-http4k` |

`<name>` is the Project's lowercase slug, and its folder is `~/.tackOS/projects/<name>/`. A layer's folder is `~/.tackOS/layers/<name>/`, its repo name without `tackOS-layer-`. `<machine>` is the machine's name exactly as it reports it ([Machine name](skills/tackOS-sync/SKILL.md#machine-name)). Layer names are conventions: the machinery finds a layer's role by its scope line, never by its name.
