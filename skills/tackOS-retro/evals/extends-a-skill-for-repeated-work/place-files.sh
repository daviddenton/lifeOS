#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
tackos="$(cd "$here/../../../.." && pwd)"
layer=home/.tackOS/layers/tackOS
cp -R "$here/files/." .
python3 make-fixtures.py
rm make-fixtures.py

skills=(tackOS-retro tackOS-harvest tackOS-sync tackOS-upgrade tackOS-check)
for skill in "${skills[@]}"; do
  mkdir -p "$layer/skills/$skill"
  cp "$tackos/skills/$skill/SKILL.md" "$layer/skills/$skill/"
done
mkdir -p "$layer/skills/tackOS-sync/agents"
cp "$tackos/skills/tackOS-sync/agents/"*.md "$layer/skills/tackOS-sync/agents/"
cp "$tackos/skills/tackOS-check/check.py" "$layer/skills/tackOS-check/"
cp "$tackos/GLOSSARY.md" "$layer/"

# The sandbox has no network: fill uv's cache under the sandbox HOME now, then keep uv offline there.
HOME="$PWD/home" uv run --script "$layer/skills/tackOS-check/check.py" --loadout-at 2026-01-01T00:00:00Z > /dev/null
mkdir -p home/.config/uv
echo 'offline = true' > home/.config/uv/uv.toml

# The sandbox has no git, so make the repos here: each origin's account differs from the layers' account.
for repo in acme/kettle globex/toaster; do
  git -C "home/dev/$repo" init -q
  git -C "home/dev/$repo" remote add origin "https://github.com/$repo"
done
