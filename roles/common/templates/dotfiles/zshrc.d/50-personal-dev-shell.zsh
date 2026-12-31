#!/bin/zsh

worktree_sync_tmux_state() {
  if command -v tmux-agent-worktree >/dev/null 2>&1; then
    tmux-agent-worktree sync-current >/dev/null 2>&1 || true
  fi
}

2markdown() {
  if [[ $# -eq 0 ]]; then
    echo "Usage: 2markdown <url>"
    return 1
  fi
  AUBE_PARANOID=true aubx -p readability-cli readable "$1" | pandoc --from html --to gfm --wrap=none --output page.md
}

bgrep() {
  # shellcheck disable=SC2046
  rg "$@" $(bundle list --paths)
}

alias codex > /dev/null && unalias codex
_codex_args_include_reasoning_effort() {
  local arg
  for arg in "$@"; do
    [[ "$arg" == *model_reasoning_effort* ]] && return 0
  done
  return 1
}

_codex_invocation_is_review() {
  local -a args
  local index
  args=("$@")
  index=1

  while (( index <= $#args )); do
    case "${args[$index]}" in
      --)
        (( index++ ))
        break
        ;;
      -c|--config|-m|--model|-p|--profile|-s|--sandbox|-C|--cd|-a|--ask-for-approval|--remote|--remote-auth-token-env|--local-provider|--add-dir|-i|--image|--enable|--disable)
        (( index += 2 ))
        ;;
      --config=*|--model=*|--profile=*|--sandbox=*|--cd=*|--ask-for-approval=*|--remote=*|--remote-auth-token-env=*|--local-provider=*|--add-dir=*|--image=*|--enable=*|--disable=*)
        (( index++ ))
        ;;
      -*)
        (( index++ ))
        ;;
      *)
        break
        ;;
    esac
  done

  [[ "${args[$index]:-}" == "review" ]] && return 0
  [[ "${args[$index]:-}" == "exec" && "${args[$((index + 1))]:-}" == "review" ]] && return 0
  return 1
}

function codex() {
  (
    unset OPENAI_API_KEY
    if _codex_invocation_is_review "$@" && ! _codex_args_include_reasoning_effort "$@"; then
      command codex -c 'model_reasoning_effort="xhigh"' "$@"
    else
      command codex "$@"
    fi
  )
}

alias codex-yolo > /dev/null && unalias codex-yolo
function codex-yolo() {
  codex --dangerously-bypass-approvals-and-sandbox "$@"
}

alias b > /dev/null && unalias b
function b() {
  local selection action value
  selection="$("$HOME/.local/bin/git-switch-branch")" || return $?
  [ -n "$selection" ] || return 0
  local IFS=$'\t'
  read -r action value <<EOF
$selection
EOF
  if [[ -z "$action" || -z "$value" ]]; then
    echo "Error: malformed git-switch-branch output" >&2
    return 1
  fi
  case "$action" in
    checkout)
      git checkout "$value"
      ;;
    cd)
      cd "$value" && worktree_sync_tmux_state
      ;;
    *)
      echo "Error: unknown git-switch-branch action: $action" >&2
      return 1
      ;;
  esac
}

alias db > /dev/null && unalias db
function db() {
  "$HOME/.local/bin/git-delete-branch"
}

function rebase() {
  git checkout main
  git pull
  git checkout -

  local current_branch=$(git branch --show-current)
  if ! git config --get branch.${current_branch}.remote > /dev/null 2>&1; then
    git push -u origin ${current_branch}
  else
    git pull
  fi

  git rebase -i main
}

if [[ "$OSTYPE" == "darwin"* ]]; then
  alias sniff="sudo ngrep -d 'en1' -t '^(GET|POST) ' 'tcp and port 80'"
  alias httpdump="sudo tcpdump -i en1 -n -s 0 -w - | grep -a -o -E \"Host\\: .*|GET \\/.*\""
fi
alias portscan="nmap -Pn -p1-65535"
alias tmux="TERM=screen-256color-bce tmux"
alias update='ruby <(curl -fsSL https://raw.githubusercontent.com/f1sherman/new-machine-bootstrap/main/macos)'
alias c='git commit'
alias ca='git commit --all'
alias cm='git commit --message'
alias cam='git commit --all --message'
alias am='git add . && git commit --amend --no-edit'
alias d='git d'
alias p='git publish'
alias pf='git publish --force-with-lease'
alias s='git status'
alias claude='env -u ANTHROPIC_API_KEY claude'
alias claude-yolo='claude --dangerously-skip-permissions'
alias codex-yolo='codex --dangerously-bypass-approvals-and-sandbox'
alias cldy='claude-yolo'
alias cdxy='codex-yolo'
