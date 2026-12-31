#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
EXTENSION="$REPO_ROOT/roles/common/files/pi/extensions/managed-hooks.ts"
TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT
cp "$EXTENSION" "$TMPROOT/managed-hooks.mjs"

node_cmd=(node)
if ! command -v node >/dev/null 2>&1; then
  mise_bin="${MISE_BIN:-$HOME/.local/bin/mise}"
  node_version="$(yq -r '.tool_versions.runtimes.node' "$REPO_ROOT/vars/tool_versions.yml")"
  node_cmd=("$mise_bin" exec "node@$node_version" -- node)
fi

cat >"$TMPROOT/check.mjs" <<'NODE'
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const { default: install } = await import(pathToFileURL(process.argv[2]));
const handlers = new Map();
install({ on: (event, handler) => handlers.set(event, handler) });
assert.deepEqual([...handlers.keys()], ["tool_call"]);
const call = command => handlers.get("tool_call")({ toolName: "bash", input: { command } });
const warnings = [];
console.warn = (...args) => warnings.push(args);
const guardPath = path.join(process.env.HOME, ".pi/agent/git-command-guard.json");
assert.equal(await call("git commit"), undefined);
fs.mkdirSync(path.dirname(guardPath), { recursive: true });
fs.writeFileSync(guardPath, "{");
assert.equal(await call("git commit"), undefined);
assert.match(warnings.at(-1)[0], /cannot load Git command guard/);
const reason = "Use the commit workflow.";
fs.writeFileSync(guardPath, JSON.stringify({ subcommand: "commit", reason }));
for (const command of [
  "git commit",
  "git -c advice.detachedHead=false commit example",
  'git -c user.name="A B" commit example',
  "git -C /repo\\ x commit example",
  'git -C $(pwd) commit example',
  'git -C $(dirname $(pwd)) commit example',
  'git -C `dirname "$PWD"` commit example',
  "git --git-dir /repo/.git commit example",
  'git --git-dir="/repo with spaces/.git" commit example',
  "git --no-pager commit example",
  "sudo -E git commit example",
  "bash -lc 'git commit example'",
  "echo ok; git commit example",
  "echo $(git commit nested)",
  "echo `git commit nested-backtick`",
  "echo \"<<'EOF'\"\necho $(git commit after-quoted-marker)",
  "cat <<EOF\n$(git commit expanded)\nEOF",
  "cat <<ONE <<'TWO'\n$(git commit expanded-first)\nONE\nliteral second body\nTWO",
]) assert.deepEqual(await call(command), { block: true, reason }, command);

for (const command of [
  "git worktree add ../x",
  "command git -C /repo worktree remove ../x",
  'git -C "/repo with spaces" worktree add ../x',
  "git switch -c new-branch",
  "env X=1 git -C /repo branch -m old new",
  "git push origin HEAD:main",
  "git push origin :main",
  "cat <<'EOF'\n$(git commit literal)\nEOF",
  "cat <<'ONE' <<'TWO'\n$(git commit literal-one)\nONE\n$(git commit literal-two)\nTWO",
  "cat <<E\"OF\"\n$(git commit literal-mixed-quote)\nEOF",
  "cat <<E\"\\Q\"\nEQ\n$(git commit literal-backslash)\nE\\Q",
  "git push origin $branch",
  "git add -f docs/superpowers/specs/design.md",
  "git tag example",
]) assert.equal(await call(command), undefined, command);
console.log("Pi configured Git guard checks complete");
NODE

HOME="$TMPROOT/home" "${node_cmd[@]}" "$TMPROOT/check.mjs" "$TMPROOT/managed-hooks.mjs"
