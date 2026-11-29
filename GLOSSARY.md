# lifeOS

A portable, self-improving agent setup that composes layered rules, skills and a daily loop, and runs the same way in Claude Code and opencode.

## Language

### Layers

**OS Layer**:
A version-controlled bundle of agent instructions and skills that stacks with other layers in a Loadout.
_Avoid_: config, dotfiles, harness

**lifeOS**:
The base OS Layer and the machinery: the daily loop, skill management, Loadout composition, agent portability, and domain-agnostic ways of working. Present in every Loadout, so it holds nothing private.
_Avoid_: core, base (as names)

**Area OS Layer**:
An OS Layer for one area of life or work, stacked on lifeOS, and listed only by the Loadouts that need it. The owner's are **lifeOS-layer-work** (how software gets built: base engineering rules plus Rulesets) and **lifeOS-layer-home** (life outside work: personal preferences, voice and skills; personally-owned machines only).

**Machine Layer**:
The OS Layer for one machine, named `lifeOS-layer-<machine>` after the name the machine reports, and last in that machine's Loadout. Holds only what would be wrong on any other machine.
_Avoid_: host layer, local config


**Ruleset**:
A technology-specific set of rules and skills, in its own folder within an OS Layer (e.g. Kotlin, http4k, TypeScript).
_Avoid_: profile, stack

### Skills

**External Skill**:
A skill authored upstream by someone else, pinned to a version and upgraded deliberately.
_Avoid_: third-party skill, vendored skill

**External Set**:
A group of External Skills from one upstream, installed and upgraded together as a unit.
_Avoid_: bundle, pack, vendor dir

**Personal Skill**:
A skill authored and iterated on by the owner as part of daily use.
_Avoid_: custom skill, local skill

### Projects

**Project**:
A named stream of work with its own members, definition and Activity Log; the unit the morning brief reports on, and the boundary nothing crosses. Uses zero or more Repositories.
_Avoid_: workspace, repo (when the stream is meant)

**Project Definition**:
A Project's statement of what it is and which Repositories and directories its work happens in; what routes a session to the Project.
_Avoid_: manifest, config

**Repository**:
A git repo of development work, used by at most one Project on a given machine, or by none. Not an OS Layer or a Project's own repo.
_Avoid_: project (when the repo is meant)

**Activity Log**:
A Project's record of what was done and where it was left, kept with its Project Definition and apart from all OS Layers.
_Avoid_: journal, history, notes

**Day Entry**:
One author's work in one Project on one machine over one day; the unit an Activity Log is made of, never rewritten once written.
_Avoid_: session note, log entry, journal entry

**Harvest**:
The daily step that reads the agents' own past sessions and turns each into an Activity Log entry in the one Project it belongs to. The only thing that writes to an Activity Log.
_Avoid_: capture, sync, import

**Retro**:
The step that reviews past sessions for friction and proposes changes to the OS Layers, each applied only once the owner approves it. Changes layers, never Projects.
_Avoid_: review, reflection

**Loadout**:
The OS Layers and Projects carried by one machine, and portable to another. A Project exists independently of any machine; a Loadout is what one machine carries.
_Avoid_: workspace, checkout, install, environment, setup
