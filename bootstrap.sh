#!/usr/bin/env bash
# Takes a blank machine to an agent running /tackOS-sync: the tools, the agents you choose, the token, your first Loadout, the tackOS clone.
# Run it with: curl -fsSL https://raw.githubusercontent.com/tackOS-dev/tackOS/main/bootstrap.sh | bash
# Safe to run again: each step that is already done is skipped.
set -euo pipefail

ROOT="$HOME/.tackOS"
CLONE="$ROOT/layers/tackOS"
LOADOUTS="$ROOT/loadouts"
DEFAULT_TACKOS=https://github.com/tackOS-dev/tackOS
# opencode, Codex and Antigravity reach a skill only once sync has wired it, so they start on its file instead.
SYNC_PROMPT='Read skills/tackOS-sync/SKILL.md and follow it.'
AGENTS="claude opencode codex antigravity"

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

# The tackOS version to pin, or nothing to follow the default branch. Asked only on a first run of a repo with version tags.
# The default tackOS repo is public; a private fork is unreadable before the token, so it counts as having no tags.
choose_version() {
  local url=$1 latest answer
  [[ -n "$(existing_loadout)" ]] && return
  latest=$(GIT_TERMINAL_PROMPT=0 git ls-remote --tags --refs --sort=-v:refname "$url" 'v*' 2>/dev/null | head -1 | sed 's#.*refs/tags/##')
  [[ -z "$latest" ]] && return
  read -rp "tackOS version, or main to follow its default branch [$latest]: " answer || answer=""
  answer=${answer:-$latest}
  [[ "$answer" == main ]] || echo "$answer"
}

# The agents the Loadout names (claude and opencode when it names none), or the owner's choice on a first run.
choose_agents() {
  local answer agents loadout
  loadout=$(existing_loadout)
  if [[ -n "$loadout" ]]; then
    agents=$(sed -n 's/^agents: *\[\(.*\)\]$/\1/p' "$loadout" | tr -d ',')
    echo "${agents:-claude opencode}"
    return
  fi
  while true; do
    read -rp "Agents to use (claude, opencode, codex, antigravity, or several separated by spaces) [claude]: " answer || answer=""
    answer=${answer:-claude}
    # shellcheck disable=SC2086 # the answer is a list of words, one per Agent
    if known_agents $answer; then echo "$answer"; return; fi
    echo "Answer with claude, opencode, codex or antigravity, separated by spaces." >&2
  done
}

known_agents() {
  local agent
  for agent in "$@"; do
    [[ " $AGENTS " == *" $agent "* ]] || return 1
  done
}

# Each agent's command, where it differs from the agent's name.
agent_command() {
  case $1 in
    antigravity) echo agy ;;
    *) echo "$1" ;;
  esac
}

# How to install each agent, and how to start it on sync, as shell commands.
install_command() {
  case $1 in
    claude) echo 'curl -fsSL https://claude.ai/install.sh | bash' ;;
    opencode) echo 'brew install opencode' ;;
    codex) echo 'brew install --cask codex' ;;
    antigravity) echo 'brew install --cask antigravity-cli' ;;
  esac
}

sync_command() {
  case $1 in
    claude) echo 'claude /tackOS-sync' ;;
    opencode) echo "opencode --prompt '$SYNC_PROMPT'" ;;
    codex) echo "codex '$SYNC_PROMPT'" ;;
    antigravity) echo "agy -i '$SYNC_PROMPT'" ;;
  esac
}

# On macOS, offers to install each chosen agent that is missing.
install_agents() {
  local agent answer
  [[ "$(uname -s)" == Darwin ]] || return 0
  for agent in "$@"; do
    has "$(agent_command "$agent")" && continue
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
  local tackOS=$1 agents=$2 version=$3 author name file layer_urls layers projects url
  [[ -n "$(existing_loadout)" ]] && return
  read -rp "Your name, for Day Entries [$(id -un)]: " author || true
  read -rp "Name for your first Loadout [default]: " name || true
  name=${name:-default}
  file="$LOADOUTS/$name/loadout.md"
  echo "Layer repo URLs after tackOS, one per line, then an empty line:" >&2
  layer_urls=$(repo_urls)
  # shellcheck disable=SC2086 # one URL per word
  # A tag pins tackOS, which makes it read-only, so it takes no read-only question.
  if [[ -n "$version" ]]; then
    layers=$(printf '  - url: %s\n    ref: refs/tags/%s\n' "$tackOS" "$version"; for url in $layer_urls; do layer_entry "$url"; done)
  else
    layers=$(for url in "$tackOS" $layer_urls; do layer_entry "$url"; done)
  fi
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
  local url=$1 version=$2 helper
  helper="store --file ~/.tackOS/loadouts/$(basename "$(dirname "$(existing_loadout)")")/credentials"
  [[ -d "$CLONE/.git" ]] || git -c credential.helper= -c credential.helper="$helper" clone -q "$url" "$CLONE"
  git -C "$CLONE" config --replace-all credential.helper ''
  git -C "$CLONE" config --add credential.helper "$helper"
  if [[ -n "$version" ]]; then git -C "$CLONE" checkout -q --detach "refs/tags/$version"; fi
}

# Starts the first chosen agent that is installed on sync, or says how to once one is.
start_sync() {
  local agent
  for agent in "$@"; do
    if has "$(agent_command "$agent")"; then exec bash -c "exec $(sync_command "$agent")"; fi
  done
  echo "Install $1 ($(install_command "$1")), then run: cd ~/.tackOS/layers/tackOS && $(sync_command "$1")"
}

main() {
  # Piped in through curl, stdin is the script: read the answers and run the agent from the terminal.
  # Reuse stderr's terminal device when there is one: Claude Code runs on Bun, which fails on /dev/tty on macOS.
  if [[ ! -t 0 ]]; then
    if [[ -t 2 ]]; then exec 0<&2; elif (: </dev/tty) 2>/dev/null; then exec </dev/tty; fi
  fi
  local tackOS version agents token
  tackOS=$(choose_tackOS)
  version=$(choose_version "$tackOS")
  agents=$(choose_agents)
  install_tools
  # Claude Code's installer puts it here, and a new shell would find it on PATH.
  PATH="$HOME/.local/bin:$PATH"
  # shellcheck disable=SC2086 # one word per agent
  install_agents $agents
  check_tools
  mkdir -p "$ROOT"
  token=$(ask_token)
  write_loadout "$tackOS" "$agents" "$version"
  store_token "$token"
  clone_tackOS "$tackOS" "$version"
  cd "$CLONE"
  # shellcheck disable=SC2086
  start_sync $agents
}

main
