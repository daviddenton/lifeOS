<h1><picture><source media="(prefers-color-scheme: dark)" srcset="https://tackos.dev/lockup-dark.png"><img src="https://tackos.dev/lockup.png" width="320" alt="tackOS"></picture></h1>

> **TL;DR** tackOS composes your agent setup (rules, skills, settings and MCP servers) from layers in git, for any coding agent. Today it supports Claude Code, opencode, Codex and Antigravity CLI. Each machine stacks the layers it needs, and tackOS wires them into every agent in the same way, so a fix reaches everywhere it should, and nowhere it shouldn't. The loop also records what you work on, on every machine, and catches you up on where you left each piece of work.

tackOS is the machinery: a set of skills, a little config and one checking script. It has no opinions about how you work. Those go in your own layers.

## Get started

Make a GitHub token first, as [Set up your first machine](https://tackos.dev/docs/tutorials/first-machine/) shows. Then, on a Mac, run:

```
curl -fsSL https://tackOS.dev/bootstrap.sh | bash
```

Bootstrap installs what is missing, asks for your token, your layers and your Projects, then starts your agent on `/tackOS-sync`. Run it again at any time: it skips each step that is already done. On another system, [set up the machine by hand](https://tackos.dev/docs/how-to/set-up-by-hand/).

## Docs

The docs are at [tackos.dev/docs](https://tackos.dev/docs/):

- **[Tutorials](https://tackos.dev/docs/tutorials/first-machine/):** set up your first machine.
- **[Concepts](https://tackos.dev/docs/concepts/how-tackos-works/):** layers, Loadouts, Projects and the loop.
- **[How-to guides](https://tackos.dev/docs/how-to/):** add a Project, a layer, a Loadout, External Skills or MCP servers.
- **[Skill references](https://tackos.dev/docs/skills/):** each skill. The [Loadout file](https://tackos.dev/docs/reference/loadout-file/) and [layers](https://tackos.dev/docs/reference/layers/) references cover the rest.

The [GLOSSARY](GLOSSARY.md) defines every term. The [tour](https://tackos.dev/tour/) tells the story as a slide deck.

## Contributing

- If you change `skills/tackOS-check/check.py`, update the check list in its `SKILL.md` to match, then run its tests: `uv run --with pytest --with pytest-xdist --with pyyaml pytest -n auto skills/tackOS-check/tests`.
- If you change `bootstrap.sh`, run its tests: `uv run --with pytest --with pytest-xdist pytest -n auto tests`.
- A skill eval builds its sandbox with `evals/sandbox.sh`, which runs the case's `files/make-fixtures.py`. Write a scenario with the calls in `evals/sandbox.py`. Each case's `expected-plan.txt` holds the Harvest plan of its sandbox. If you change a scenario, run `TACKOS_APPROVE=1 uv run --with pytest pytest tests/test_evals.py`, and read the new plans before you commit them.
- The [glossary page](https://tackos.dev/docs/reference/glossary/) and the licence page on tackos.dev load `GLOSSARY.md` and `LICENSE` when the site builds, so a change to either shows after the site's next build.
- If you add, remove or rename a skill, or change what one does, update its page in the [skill references](https://tackos.dev/docs/skills/), and the landing page and tour on [tackos.dev](https://tackos.dev).

The Build workflow runs ruff and shellcheck, then the test suites, on every push to another branch and every pull request.

## Licence

[Apache License 2.0](LICENSE).
