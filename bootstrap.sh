#!/usr/bin/env bash
# Takes a blank machine to Claude Code running /tackOS-sync: the tools, the token, the Loadout, the tackOS clone.
# Run it with: curl -fsSL https://raw.githubusercontent.com/<owner>/tackOS/main/bootstrap.sh | bash -s -- <owner>
# Without <owner>, it asks for the GitHub account that holds your tackOS repos.
# Safe to run again: each step that is already done is skipped.
set -euo pipefail

ROOT="$HOME/.tackOS"
CLONE="$ROOT/layers/tackOS"
CREDENTIALS="$ROOT/credentials"
LOADOUT="$ROOT/loadout.md"
HELPER='store --file ~/.tackOS/credentials'

has() { command -v "$1" >/dev/null; }

install_tools() {
  [[ "$(uname -s)" == Darwin ]] || return 0
  if ! has brew; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"
  fi
  local tool
  for tool in git node uv; do has "$tool" || brew install "$tool"; done
  has claude || curl -fsSL https://claude.ai/install.sh | bash
}

check_tools() {
  local missing=0 tool hint
  for tool in "git https://git-scm.com/downloads" "node https://nodejs.org (22.20 or later)" \
              "uv https://docs.astral.sh/uv/" "claude curl -fsSL https://claude.ai/install.sh | bash"; do
    hint=${tool#* }
    tool=${tool%% *}
    has "$tool" || { echo "missing: $tool ($hint)" >&2; missing=1; }
  done
  return "$missing"
}

store_token() {
  local owner=$1 token
  [[ -s "$CREDENTIALS" ]] && return
  read -rsp "GitHub token for your tackOS repos: " token
  echo >&2
  (umask 077 && printf 'https://%s:%s@github.com\n' "$owner" "$token" > "$CREDENTIALS")
}

# A bare repo name is one of the owner's GitHub repos.
repo_url() {
  local owner=$1 entry=$2
  if [[ "$entry" == *://* ]]; then echo "$entry"; else echo "https://github.com/$owner/$entry"; fi
}

# Reads repos until an empty line, and prints each as a YAML list item.
repo_list() {
  local owner=$1 entry
  while read -r entry && [[ -n "$entry" ]]; do printf '  - url: %s\n' "$(repo_url "$owner" "$entry")"; done
}

write_loadout() {
  local owner=$1 author layers projects
  [[ -f "$LOADOUT" ]] && return
  read -rp "Your name, for Day Entries [$owner]: " author || true
  echo "Layer repos after tackOS, one per line (a repo name or a URL), then an empty line:" >&2
  layers=$(repo_list "$owner")
  echo "Project repos, one per line, then an empty line:" >&2
  projects=$(repo_list "$owner")
  {
    printf -- '---\nauthor: %s\nlayers:\n  - url: https://github.com/%s/tackOS\n' "${author:-$owner}" "$owner"
    if [[ -n "$layers" ]]; then printf '%s\n' "$layers"; fi
    if [[ -n "$projects" ]]; then printf 'projects:\n%s\n' "$projects"; else echo 'projects: []'; fi
    printf 'agents: [claude]\n---\n'
  } > "$LOADOUT"
}

clone_tackOS() {
  local owner=$1
  [[ -d "$CLONE/.git" ]] || git -c credential.helper= -c credential.helper="$HELPER" \
    clone -q "https://github.com/$owner/tackOS" "$CLONE"
  git -C "$CLONE" config --replace-all credential.helper ''
  git -C "$CLONE" config --add credential.helper "$HELPER"
}

main() {
  local owner=${1:-}
  # Piped in through curl, stdin is the script: read the answers and run the agent from the terminal.
  # Reuse stderr's terminal device when there is one: Claude Code runs on Bun, which fails on /dev/tty on macOS.
  if [[ ! -t 0 ]]; then
    if [[ -t 2 ]]; then exec 0<&2; elif (: </dev/tty) 2>/dev/null; then exec </dev/tty; fi
  fi
  [[ -n "$owner" ]] || read -rp "GitHub account that holds your tackOS repos: " owner || true
  [[ -n "$owner" ]] || { echo "usage: bootstrap.sh <github-owner>" >&2; exit 1; }
  install_tools
  # Claude Code's installer puts it here, and a new shell would find it on PATH.
  PATH="$HOME/.local/bin:$PATH"
  check_tools
  mkdir -p "$ROOT"
  store_token "$owner"
  chmod 600 "$CREDENTIALS"
  write_loadout "$owner"
  clone_tackOS "$owner"
  cd "$CLONE"
  exec claude /tackOS-sync
}

main "$@"
