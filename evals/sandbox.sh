#!/usr/bin/env bash
# Builds a tackOS eval's sandbox in the current dir, from the case dir given: this adds the tackOS layer, then the
# case's files/make-fixtures.py writes the scenario with sandbox.py, then this adds the tools the sandbox needs.
set -eu
evals="$(cd "$(dirname "$0")" && pwd)"
tackos="$(cd "$evals/.." && pwd)"
layer=home/.tackOS/layers/tackOS

for skill in "$tackos"/skills/tackOS-*/; do
  mkdir -p "$layer/skills/$(basename "$skill")"
  cp "$skill/SKILL.md" "$layer/skills/$(basename "$skill")/"
done
mkdir -p "$layer/skills/tackOS-sync/agents"
cp "$tackos/skills/tackOS-sync/agents/"*.md "$layer/skills/tackOS-sync/agents/"
cp "$tackos/skills/tackOS-check/check.py" "$layer/skills/tackOS-check/"
cp "$tackos/GLOSSARY.md" "$layer/"

cp -R "$1/files/." .
PYTHONPATH="$evals" python3 -B make-fixtures.py
rm make-fixtures.py

# The sandbox has no network, and its XDG folders override HOME for uv. So fill a cache under the sandbox HOME
# now, and put a uv first on PATH that names that cache and stays offline.
UV_CACHE_DIR="$PWD/home/.cache/uv" uv run --script "$layer/skills/tackOS-check/check.py" --loadout-at 2026-01-01T00:00:00Z > /dev/null
mkdir -p bin
# shellcheck disable=SC2016 # the wrapper expands $HOME and $@ when it runs
printf '#!/bin/sh\nUV_CACHE_DIR="$HOME/.cache/uv" UV_OFFLINE=1 exec %s "$@"\n' "$(command -v uv)" > bin/uv
chmod +x bin/uv

# The sandbox cannot write xcrun's cache, so /usr/bin/git fails there, and so do the pack commands a fetch or a push
# to a local remote runs. Put each first on PATH, calling the Command Line Tools copy directly. Other ways to reach
# the helpers measured worse in the evals.
for command in git git-upload-pack git-receive-pack; do
  printf '#!/bin/sh\nexec %s "$@"\n' "$(xcrun -f "$command" 2>/dev/null || command -v "$command")" > "bin/$command"
  chmod +x "bin/$command"
done
