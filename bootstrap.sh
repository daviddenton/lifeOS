#!/usr/bin/env bash
# Takes a blank machine to an agent running /tackOS-sync: the tools, the agents you choose, the token, your first Loadout, the tackOS clone.
# Run it with: curl -fsSL https://raw.githubusercontent.com/tackOS-dev/tackOS/main/bootstrap.sh | bash
# Safe to run again: each step that is already done is skipped.
set -euo pipefail

ROOT="$HOME/.tackOS"
CLONE="$ROOT/layers/tackOS"
LOADOUTS="$ROOT/loadouts"
DEFAULT_TACKOS=https://github.com/tackOS-dev/tackOS
# opencode offers only global commands after /, and sync is what creates them.
OPENCODE_PROMPT='Read skills/tackOS-sync/SKILL.md and follow it.'

has() { command -v "$1" >/dev/null; }

install_tools() {
  [[ "$(uname -s)" == Darwin ]] || return 0
  if ! has brew; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"
  fi
  local tool
  for tool in git node uv; do has "$tool" || brew install "$tool"; done
}

is_url() { [[ "$1" == https://* ]]; }

# The Loadout a re-run reads: the one active names, else the only one.
existing_loadout() {
  local active="" files=()
  [[ -f "$LOADOUTS/active" ]] && active=$(<"$LOADOUTS/active")
  if [[ -n "$active" && -f "$LOADOUTS/$active/loadout.md" ]]; then echo "$LOADOUTS/$active/loadout.md"; return; fi
  shopt -s nullglob
  files=("$LOADOUTS"/*/loadout.md)
  shopt -u nullglob
  if [[ ${#files[@]} -eq 1 ]]; then echo "${files[0]}"; fi
}

# The tackOS repo: the Loadout's first layer, or the owner's choice on a first run.
choose_tackOS() {
  local url loadout
  loadout=$(existing_loadout)
  if [[ -n "$loadout" ]]; then
    sed -n '/^layers:/,/^[a-z]/s/^ *- url: *//p' "$loadout" | head -1
    return
  fi
  while true; do
    read -rp "tackOS repo to use [$DEFAULT_TACKOS]: " url || url=""
    url=${url:-$DEFAULT_TACKOS}
    if is_url "$url"; then echo "$url"; return; fi
    echo "Give the full URL, such as $DEFAULT_TACKOS." >&2
  done
}

# The agents the Loadout names (both when it names none), or the owner's choice on a first run.
choose_agents() {
  local answer agents loadout
  loadout=$(existing_loadout)
  if [[ -n "$loadout" ]]; then
    agents=$(sed -n 's/^agents: *\[\(.*\)\]$/\1/p' "$loadout" | tr -d ',')
    echo "${agents:-claude opencode}"
    return
  fi
  while true; do
    read -rp "Agents to use (claude, opencode or both) [claude]: " answer || answer=""
    case "${answer:-claude}" in
      claude | opencode) echo "${answer:-claude}"; return ;;
      both) echo "claude opencode"; return ;;
    esac
    echo "Answer claude, opencode or both." >&2
  done
}

# How to install each agent, and how to start it on sync, as shell commands.
install_command() {
  case $1 in
    claude) echo 'curl -fsSL https://claude.ai/install.sh | bash' ;;
    opencode) echo 'brew install opencode' ;;
  esac
}

sync_command() {
  case $1 in
    claude) echo 'claude /tackOS-sync' ;;
    opencode) echo "opencode --prompt '$OPENCODE_PROMPT'" ;;
  esac
}

# On macOS, offers to install each chosen agent that is missing.
install_agents() {
  local agent answer
  [[ "$(uname -s)" == Darwin ]] || return 0
  for agent in "$@"; do
    has "$agent" && continue
    read -rp "Install $agent now? [Y/n] " answer || answer=""
    [[ "$answer" == [Nn]* ]] || bash -c "$(install_command "$agent")"
  done
}

check_tools() {
  local missing=0 tool hint
  for tool in "git https://git-scm.com/downloads" "node https://nodejs.org (22.20 or later)" \
              "uv https://docs.astral.sh/uv/"; do
    hint=${tool#* }
    tool=${tool%% *}
    has "$tool" || { echo "missing: $tool ($hint)" >&2; missing=1; }
  done
  return "$missing"
}

# The token lives with the Loadout. A first run asks for it before the Loadout has a folder, so it is held until then.
ask_token() {
  local token loadout
  loadout=$(existing_loadout)
  [[ -n "$loadout" && -s "$(dirname "$loadout")/credentials" ]] && return
  read -rsp "GitHub token that reaches your tackOS, layer and Project repos: " token
  echo >&2
  echo "$token"
}

# GitHub ignores the user name in a token login, so one fixed name serves every repo the token reaches.
store_token() {
  local token=$1 credentials
  credentials="$(dirname "$(existing_loadout)")/credentials"
  if [[ -n "$token" ]]; then (umask 077 && printf 'https://tackOS:%s@github.com\n' "$token" > "$credentials"); fi
  chmod 600 "$credentials"
}

# Reads repo URLs until an empty line, and prints them one per line.
repo_urls() {
  local entry
  while read -r entry && [[ -n "$entry" ]]; do
    if is_url "$entry"; then echo "$entry"; else echo "Give the full URL, such as https://github.com/<owner>/<repo>." >&2; fi
  done
}

# A layer's Loadout entry, read-only when the owner says so: the Retro then proposes nothing to it.
layer_entry() {
  local url=$1 answer
  read -rp "Is $url read-only? [y/N] " answer || answer=""
  printf '  - url: %s\n' "$url"
  if [[ "$answer" == [Yy]* ]]; then printf '    read-only: true\n'; fi
}

write_loadout() {
  local tackOS=$1 agents=$2 author name file layer_urls layers projects url
  [[ -n "$(existing_loadout)" ]] && return
  read -rp "Your name, for Day Entries [$(id -un)]: " author || true
  read -rp "Name for your first Loadout [default]: " name || true
  name=${name:-default}
  file="$LOADOUTS/$name/loadout.md"
  echo "Layer repo URLs after tackOS, one per line, then an empty line:" >&2
  layer_urls=$(repo_urls)
  # shellcheck disable=SC2086 # one URL per word
  layers=$(for url in "$tackOS" $layer_urls; do layer_entry "$url"; done)
  echo "Project repo URLs, one per line, then an empty line:" >&2
  projects=$(repo_urls | sed 's/^/  - url: /')
  mkdir -p "$(dirname "$file")"
  {
    printf -- '---\nlayers:\n%s\n' "$layers"
    if [[ -n "$projects" ]]; then printf 'projects:\n%s\n' "$projects"; else echo 'projects: []'; fi
    printf 'agents: [%s]\n---\n' "${agents// /, }"
  } > "$file"
  echo "${author:-$(id -un)}" > "$ROOT/author"
  echo "$name" > "$LOADOUTS/active"
  # One line per switch, as check.py --switch writes it: an ISO time with its offset, then the name.
  echo "$(date +%Y-%m-%dT%H:%M:%S%z | sed 's/\(..\)$/:\1/') $name" > "$LOADOUTS/switches.log"
}

clone_tackOS() {
  local url=$1 helper
  helper="store --file ~/.tackOS/loadouts/$(basename "$(dirname "$(existing_loadout)")")/credentials"
  [[ -d "$CLONE/.git" ]] || git -c credential.helper= -c credential.helper="$helper" clone -q "$url" "$CLONE"
  git -C "$CLONE" config --replace-all credential.helper ''
  git -C "$CLONE" config --add credential.helper "$helper"
}

# Starts the first chosen agent that is installed on sync, or says how to once one is.
start_sync() {
  local agent
  for agent in "$@"; do
    if has "$agent"; then exec bash -c "exec $(sync_command "$agent")"; fi
  done
  echo "Install $1 ($(install_command "$1")), then run: cd ~/.tackOS/layers/tackOS && $(sync_command "$1")"
}

main() {
  # Piped in through curl, stdin is the script: read the answers and run the agent from the terminal.
  # Reuse stderr's terminal device when there is one: Claude Code runs on Bun, which fails on /dev/tty on macOS.
  if [[ ! -t 0 ]]; then
    if [[ -t 2 ]]; then exec 0<&2; elif (: </dev/tty) 2>/dev/null; then exec </dev/tty; fi
  fi
  local tackOS agents token
  tackOS=$(choose_tackOS)
  agents=$(choose_agents)
  install_tools
  # Claude Code's installer puts it here, and a new shell would find it on PATH.
  PATH="$HOME/.local/bin:$PATH"
  # shellcheck disable=SC2086 # one word per agent
  install_agents $agents
  check_tools
  mkdir -p "$ROOT"
  token=$(ask_token)
  write_loadout "$tackOS" "$agents"
  store_token "$token"
  clone_tackOS "$tackOS"
  cd "$CLONE"
  # shellcheck disable=SC2086
  start_sync $agents
}

main
