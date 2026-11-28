---
name: update-plugin
description: Pull the latest version of one or all installed Claude Code plugins from their marketplaces and re-pin them in installed_plugins.json. Use when the user says "update the X plugin/skill", "update all plugins", "there's a new version of X", "refresh X", or notices stale skill content.
---

# Update a Plugin to the Latest Marketplace Version

Claude Code caches each installed plugin at a versioned path and pins that version in `~/.claude/plugins/installed_plugins.json`. `git pull` on the marketplace alone does **not** activate a new version — you must also re-stage the plugin into a new cache slot and update the pin.

## Single plugin vs. all plugins

If the user names a specific plugin, run the procedure below once for that plugin. If the user says "all" / "all of them" / "every plugin", enumerate every entry in `installed_plugins.json` and run the procedure for each. When updating all:

- Group pulls by marketplace so each marketplace is fetched only once.
- For non-git marketplaces (see Gotchas), skip with a note rather than aborting the whole run.
- For plugins whose new version equals the pinned version, skip silently — don't re-stage.
- Report a per-plugin summary at the end: `updated`, `up-to-date`, or `skipped (reason)`.

## Files involved

- `~/.claude/plugins/marketplaces/<marketplace>/` — git checkout of the marketplace
- `~/.claude/plugins/marketplaces/<marketplace>/.claude-plugin/marketplace.json` — declares `metadata.version`
- `~/.claude/plugins/marketplaces/<marketplace>/plugins/<plugin>/` — the source the cache mirrors
- `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/` — the version actually loaded
- `~/.claude/plugins/installed_plugins.json` — pins `installPath`, `version`, `gitCommitSha` per plugin

The loader reads from the cache slot named in `installed_plugins.json`. Touch nothing else and the old version stays active.

## Procedure

1. **Identify the plugin entry.** Read `~/.claude/plugins/installed_plugins.json`. Find the key like `"<plugin>@<marketplace>"`. Note current `installPath` and `version`.

2. **Pull the marketplace.**
   ```bash
   cd ~/.claude/plugins/marketplaces/<marketplace>
   git fetch origin
   git pull --ff-only
   ```
   If it isn't a fast-forward, stop and surface the conflict — don't force.

3. **Read the new version.** Get `metadata.version` from `<marketplace>/.claude-plugin/marketplace.json`. Get the commit SHA with `git rev-parse HEAD` in the marketplace dir. If the new version equals the pinned version, stop — nothing to do.

4. **Stage the new cache slot.** Copy the plugin source into a new versioned cache directory:
   ```bash
   cp -R ~/.claude/plugins/marketplaces/<marketplace>/plugins/<plugin> \
         ~/.claude/plugins/cache/<marketplace>/<plugin>/<new-version>
   ```
   Do **not** mutate the existing slot — keep it until step 6 in case you need to roll back.

5. **Re-pin in `installed_plugins.json`.** Edit the entry for `<plugin>@<marketplace>`:
   - `installPath` → the new cache slot path
   - `version` → new version string
   - `gitCommitSha` → new SHA
   - `lastUpdated` → today's ISO timestamp (leave `installedAt` alone)

6. **Remove the stale cache slot.** Only after the pin update succeeds:
   ```bash
   rm -rf ~/.claude/plugins/cache/<marketplace>/<plugin>/<old-version>
   ```

7. **Tell the user to restart.** The skill/plugin content already loaded into the current Claude Code session is the OLD copy. They must restart the session before the update is active. Say this explicitly — don't claim the update "took effect."

## Verifying

After step 5, a fresh `installed_plugins.json` read should show the new version, and `ls ~/.claude/plugins/cache/<marketplace>/<plugin>/` should show only the new slot once step 6 runs. If the user wants to confirm the content changed, diff a known file between the old and new cache directories *before* step 6.

## Gotchas

- **Multiple scopes.** A plugin can appear more than once under the same key (one per `scope`: `user`, `local`, etc.). Update the entry whose `scope`/`projectPath` matches the user's current context — usually `user` for global plugins.
- **Non-git marketplaces.** This procedure assumes a git-backed marketplace. If the marketplace dir isn't a git repo, ask the user how they want to source the update rather than guessing.
- **Version string ≠ tag.** Use `metadata.version` from `marketplace.json` as the authoritative version. Don't infer from `git describe` — tags may not match the declared version.
- **Don't `git pull` inside the cache.** The cache is a plain copy, not a working tree. Always pull in the marketplace dir and re-stage.
- **Active session blindness.** Even after a successful update, *this* conversation still sees the old skill content. Don't try to verify the new content by invoking the skill in the same session.
