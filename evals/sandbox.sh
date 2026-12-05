#!/usr/bin/env bash
# Completes a tackOS eval's sandbox after its fixtures are written. Run it from the sandbox root, with each
# fixture repo under home/dev as an argument (<account>/<repo>): it becomes a clone whose origin is that account.
set -eu
tackos="$(cd "$(dirname "$0")/.." && pwd)"
layer=home/.tackOS/layers/tackOS

skills=(tackOS-retro tackOS-harvest tackOS-sync tackOS-upgrade tackOS-check)
for skill in "${skills[@]}"; do
  mkdir -p "$layer/skills/$skill"
  cp "$tackos/skills/$skill/SKILL.md" "$layer/skills/$skill/"
done
mkdir -p "$layer/skills/tackOS-sync/agents"
cp "$tackos/skills/tackOS-sync/agents/"*.md "$layer/skills/tackOS-sync/agents/"
cp "$tackos/skills/tackOS-check/check.py" "$layer/skills/tackOS-check/"
cp "$tackos/GLOSSARY.md" "$layer/"

# The sandbox has no network, and its XDG folders override HOME for uv. So fill a cache under the sandbox HOME
# now, and put a uv first on PATH that names that cache and stays offline.
UV_CACHE_DIR="$PWD/home/.cache/uv" uv run --script "$layer/skills/tackOS-check/check.py" --loadout-at 2026-01-01T00:00:00Z > /dev/null
mkdir -p bin
printf '#!/bin/sh\nUV_CACHE_DIR="$HOME/.cache/uv" UV_OFFLINE=1 exec %s "$@"\n' "$(command -v uv)" > bin/uv
chmod +x bin/uv

# The sandbox cannot write xcrun's cache, so /usr/bin/git and its helpers fail there. Put the real git's folder
# first, so that git also finds the real git-upload-pack and git-receive-pack.
real_git="$(xcrun -f git 2>/dev/null || command -v git)"
printf '#!/bin/sh\nPATH="%s:$PATH" exec %s "$@"\n' "$(dirname "$real_git")" "$real_git" > bin/git
chmod +x bin/git

# Make the clones here, outside the sandbox.
for repo in "$@"; do
  git -C "home/dev/$repo" init -q
  git -C "home/dev/$repo" remote add origin "https://github.com/$repo"
done
