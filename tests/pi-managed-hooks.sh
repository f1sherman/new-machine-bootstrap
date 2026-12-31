#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
EXTENSION="$REPO_ROOT/roles/common/files/pi/extensions/managed-hooks.ts"
TMPROOT="$(mktemp -d)"
trap 'rm -rf "$TMPROOT"' EXIT
cp "$EXTENSION" "$TMPROOT/managed-hooks.mjs"
mkdir -p "$TMPROOT/worktree/docs/superpowers/specs"
: >"$TMPROOT/worktree/docs/superpowers/specs/design.md"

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

const extensionPath = process.argv[2];
process.env.HOME = process.env.PI_HOOK_TEST_HOME;
const worktreeRoot = process.env.PI_HOOK_TEST_WORKTREE;
const handlers = new Map();
const calls = [];
const warnings = [];
console.warn = (...args) => warnings.push(args);
let sessionNameTool;
let currentSessionName = "";
let branch = "main";
const chatgptSitesUrl = "https://git.chatgpt-team.site/team/site.git";
const normalGitUrl = "https://example.com/team/site.git";
const chatgptSitesAuthConfig = "http.extraHeader=Authorization: Bearer redacted";
let effectiveChatgptSitesUrl = chatgptSitesUrl;
let configuredRemoteNames = [];
let legacyRemoteNames = [];
let killGitRootQuery = false;
let killRemoteNameQuery = false;
let failRemoteNameQuery = false;
let killRemoteUrlQuery = false;
const failedGitRootCwds = new Set();
const failedBranchCwds = new Set();

const ok = (stdout = "") => ({ stdout, stderr: "", code: 0, killed: false });
const fail = () => ({ stdout: "", stderr: "", code: 1, killed: false });

async function withStdoutTTY(callback) {
  const descriptor = Object.getOwnPropertyDescriptor(process.stdout, "isTTY");
  Object.defineProperty(process.stdout, "isTTY", { configurable: true, value: true });
  try {
    return await callback();
  } finally {
    if (descriptor) Object.defineProperty(process.stdout, "isTTY", descriptor);
    else delete process.stdout.isTTY;
  }
}
const pi = {
  on(event, handler) { handlers.set(event, handler); },
  registerTool(definition) {
    if (definition.name === "set_session_name") sessionNameTool = definition;
  },
  setSessionName(name) { currentSessionName = name; },
  async exec(command, args) {
    calls.push({ command, args });
    if (command === "tmux" && args[0] === "show-options") {
      if (args.at(-1) === "@agent_worktree_path") return ok(`${worktreeRoot}\n`);
      return fail();
    }
    if (command === "tmux-agent-state" || (command === "tmux" && args[0] === "set-option")) return ok();
    if (command === "git" && args.includes("rev-parse")) {
      if (args.includes("--git-path")) {
        const remoteName = String(args.at(-1)).replace(/^(?:remotes|branches)\//, "");
        return ok(legacyRemoteNames.includes(remoteName) ? "/dev/null\n" : "/missing\n");
      }
      if (killGitRootQuery) return { ...ok("/repo\n"), killed: true };
      const dynamic = ["$", "`", "*", "?", "[", "]", "{", "}", "\\"];
      if (args.some((arg) => failedGitRootCwds.has(String(arg))
        || String(arg).startsWith("/missing")
        || dynamic.some((character) => String(arg).includes(character)))) return fail();
      const featureRoots = [worktreeRoot, "/repo/-", "/repo/~+", "/repo/~-", "/repo/feature-repo"];
      return ok(args.some((arg) => featureRoots.some((root) => String(arg).startsWith(root)))
        ? `${worktreeRoot}\n`
        : "/repo\n");
    }
    if (command === "git" && args.includes("branch")) {
      if (args.some((arg) => failedBranchCwds.has(String(arg)))) return fail();
      return ok(args.includes(worktreeRoot) ? "feature\n" : `${branch}\n`);
    }
    if (command === "git" && args.at(-1) === "remote") {
      if (killRemoteNameQuery) return { ...ok(), killed: true };
      if (failRemoteNameQuery) return fail();
      return ok(configuredRemoteNames.length > 0
        ? `${configuredRemoteNames.join("\n")}\n`
        : "");
    }
    if (command === "git" && args.at(-2) === "remote" && args.at(-1) === "-v") {
      const remoteConfig = args.find((arg) => String(arg).startsWith("remote.chatgpt-sites-check-"));
      if (!remoteConfig) return fail();
      const match = String(remoteConfig).match(/^remote\.([^.]+)\.url=/);
      if (!match) return fail();
      const output = `${match[1]}\t${effectiveChatgptSitesUrl} (fetch)\n${match[1]}\t${effectiveChatgptSitesUrl} (push)\n`;
      if (killRemoteUrlQuery) return { ...ok(output), killed: true };
      return ok(output);
    }
    return fail();
  },
};


const ctx = {
  mode: "tui",
  cwd: "/repo",
  sessionManager: { getSessionFile: () => "/sessions/current.jsonl" },
};
process.env.TMUX = "1";
process.env.TMUX_PANE = "%1";
const { default: install } = await import(pathToFileURL(extensionPath));
install(pi);


assert.deepEqual([...handlers.keys()].sort(), ["session_start", "tool_call", "tool_result"]);
await handlers.get("session_start")({}, ctx);
assert.deepEqual(calls, [], "non-TTY Pi must not bind a pane");
await withStdoutTTY(() => handlers.get("session_start")({}, ctx));
assert.deepEqual(calls, [
  { command: "tmux-agent-state", args: ["set-kind", "pi"] },
  { command: "tmux", args: ["set-option", "-p", "-t", "%1", "@persist_pi_session_file", "/sessions/current.jsonl"] },
], "bind only the agent kind for key passthrough and the session file for pir");
await sessionNameTool.execute("rename", { name: "  Manual   name " });
assert.equal(currentSessionName, "Manual name");
for (const name of ["", "two\nlines", "x".repeat(81), "'quoted'", "Goal: example", "a\u0000b"]) {
  await assert.rejects(sessionNameTool.execute("rename", { name }), /Session name must/);
}
assert.equal(calls.length, 2, "manual rename does not run a child or change tmux");
const bbHandlers = [];
process.env.BB_THREAD_ID = "test";
install({ on: event => bbHandlers.push(event) });
delete process.env.BB_THREAD_ID;
assert.deepEqual(bbHandlers.sort(), ["tool_call", "tool_result"]);

const nestedSpecWrites = calls.filter((call) => call.command === "tmux"
  && call.args[0] === "set-option"
  && call.args.includes("@agent_current_spec_path")).length;
await handlers.get("tool_call")({
  toolName: "edit",
  input: { path: `${worktreeRoot}/docs/superpowers/specs/design.md` },
}, ctx);
await handlers.get("tool_result")({
  toolName: "bash",
  input: { command: "cat docs/superpowers/specs/design.md" },
  isError: false,
}, ctx);
assert.equal(calls.filter((call) => call.command === "tmux"
  && call.args[0] === "set-option"
  && call.args.includes("@agent_current_spec_path")).length, nestedSpecWrites,
  "non-TTY edit and bash events do not write the tmux spec path");

const guardPath = path.join(process.env.HOME, ".pi/agent/git-command-guard.json");
const tagCall = { toolName: "bash", input: { command: "git tag example" } };
assert.equal(await handlers.get("tool_call")(tagCall, ctx), undefined);
fs.mkdirSync(path.dirname(guardPath), { recursive: true });
fs.writeFileSync(guardPath, "{");
assert.equal(await handlers.get("tool_call")(tagCall, ctx), undefined);
assert.match(warnings.at(-1)[0], /cannot load Git command guard/);
assert.equal((await handlers.get("tool_call")({
  toolName: "bash", input: { command: "git worktree add ../x" },
}, ctx))?.block, true);
fs.writeFileSync(guardPath, JSON.stringify({ subcommand: "tag", reason: "Use the tag workflow." }));
assert.equal((await handlers.get("tool_call")(tagCall, ctx))?.reason, "Use the tag workflow.");
const destructiveCases = [
  "git worktree add ../x",
  "command git -C /repo worktree remove ../x",
  'git -C "/repo with spaces" worktree add ../x',
  "git switch -c new-branch",
  "env X=1 git -C /repo branch -m old new",
  "git -c advice.detachedHead=false tag example",
  'git -c user.name="A B" tag example',
  "git -C /repo\\ x tag example",
  'git -C $(pwd) tag example',
  'git -C $(dirname $(pwd)) tag example',
  'git -C `dirname "$PWD"` tag example',
  "git --git-dir /repo/.git tag example",
  'git --git-dir="/repo with spaces/.git" tag example',
  "git --no-pager tag example",
  "sudo -E git tag example",
  "bash -lc 'git tag example'",
  "echo ok; git tag example",
  "echo $(git tag nested)",
  "echo `git tag nested-backtick`",
  "echo \"<<'EOF'\"\necho $(git tag after-quoted-marker)",
  "cat <<EOF\n$(git tag expanded)\nEOF",
  "cat <<ONE <<'TWO'\n$(git tag expanded-first)\nONE\nliteral second body\nTWO",
  "git push origin HEAD:main",
  "git push origin :main",
  "git push origin :",
  "git push --mirror origin",
  "git push origin --all",
  "git push",
  "git push -o ci.skip origin HEAD",
  "sh -c 'git push origin HEAD:main'",
  "cd /repo; git push",
  `true | cd ${worktreeRoot} && git push`,
  `cd ${worktreeRoot} && false || git push`,
  `(cd ${worktreeRoot}); git push`,
  `cd ${worktreeRoot} && git -C "$TARGET" push`,
  `cd ${worktreeRoot} && GIT_DIR=/repo/.git git push`,
  'cd "$PWD" && git push',
  'cd "$(pwd)" && git push',
  "git add -f docs/superpowers/specs/design.md",
  "cd docs && git add -f superpowers/specs/design.md",
];
for (const command of destructiveCases) {
  const result = await handlers.get("tool_call")({
    toolName: "bash",
    input: { command },
  }, ctx);
  assert.equal(result?.block, true, `blocks destructive Git command: ${command}`);
}

const strictSitesDeniedCases = [
  `git -c http.extraHeader= push ${chatgptSitesUrl} HEAD:main`,
  `git -c user.name=redacted push ${chatgptSitesUrl} HEAD:main`,
  `git -c '${chatgptSitesAuthConfig}' -c '${chatgptSitesAuthConfig}' push ${chatgptSitesUrl} HEAD:main`,
  `git -chttp.extraHeader=redacted push ${chatgptSitesUrl} HEAD:main`,
  `git -c '${chatgptSitesAuthConfig}' push --force ${chatgptSitesUrl} HEAD:main`,
  `git -c 'http.extraHeader=Authorization: Bearer $TOKEN' push ${chatgptSitesUrl} HEAD:main`,
  `git -c 'http.extraHeader=Authorization: Bearer $(token)' push ${chatgptSitesUrl} HEAD:main`,
  `git push --force ${chatgptSitesUrl} HEAD:main`,
  `git push origin HEAD:main`,
  "git push",
  `sh -c 'git push ${chatgptSitesUrl} HEAD:main'`,
  `eval 'git push ${chatgptSitesUrl} HEAD:main'`,
  `ref=HEAD:main; git push ${chatgptSitesUrl} "$ref"`,
  "git push HTTPS://git.chatgpt-team.site/team/site.git HEAD:main",
  `git push ${chatgptSitesUrl}/\$(id) HEAD:main`,
  `git push ${chatgptSitesUrl} HEAD:main other`,
  `git push ${chatgptSitesUrl} HEAD:main>out`,
  `git push ${chatgptSitesUrl} HEAD:main<input`,
  `git push\n${chatgptSitesUrl} HEAD:main`,
  `git push\r\n${chatgptSitesUrl} HEAD:main`,
  `git push\r${chatgptSitesUrl} HEAD:main`,
];
for (const command of strictSitesDeniedCases) {
  const denied = await handlers.get("tool_call")({
    toolName: "bash",
    input: { command },
  }, ctx);
  assert.equal(denied?.block, true,
    `blocks non-plain ChatGPT Sites push: ${command}`);
}

killGitRootQuery = true;
let sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush?.block, true,
  "blocks a Sites push when Git root verification is killed");
killGitRootQuery = false;

for (const remoteNameFailure of ["killed", "failed"]) {
  killRemoteNameQuery = remoteNameFailure === "killed";
  failRemoteNameQuery = remoteNameFailure === "failed";
  sitesPush = await handlers.get("tool_call")({
    toolName: "bash",
    input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
  }, ctx);
  assert.equal(sitesPush?.block, true,
    `blocks a Sites push when remote-name verification is ${remoteNameFailure}`);
}
killRemoteNameQuery = false;
failRemoteNameQuery = false;

killRemoteUrlQuery = true;
sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush?.block, true,
  "blocks a Sites push when effective URL verification is killed");
killRemoteUrlQuery = false;

configuredRemoteNames = [chatgptSitesUrl];
sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush?.block, true,
  "blocks a Sites URL that is also a configured remote name");
configuredRemoteNames = [];

legacyRemoteNames = [chatgptSitesUrl];
sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush?.block, true,
  "blocks a Sites URL that is also a legacy remote name");
legacyRemoteNames = [];

sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush, undefined,
  "allows a plain explicit ChatGPT Sites push of HEAD to main");

sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: {
    command: `git -c '${chatgptSitesAuthConfig}' push ${chatgptSitesUrl} HEAD:main`,
  },
}, ctx);
assert.equal(sitesPush, undefined,
  "allows an authenticated explicit ChatGPT Sites push of HEAD to main");

sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: {
    command: `git -c http.extraHeader='Authorization: Bearer redacted' push ${chatgptSitesUrl} HEAD:main`,
  },
}, ctx);
assert.equal(sitesPush, undefined,
  "allows an inline-quoted authenticated ChatGPT Sites push");

effectiveChatgptSitesUrl = normalGitUrl;
sitesPush = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: `git push ${chatgptSitesUrl} HEAD:main` },
}, ctx);
assert.equal(sitesPush?.block, true,
  "blocks a ChatGPT Sites URL rewritten to another host");
effectiveChatgptSitesUrl = chatgptSitesUrl;

failedGitRootCwds.add("/repo");
let result = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: "git -C /repo push" },
}, { ...ctx, cwd: worktreeRoot });
failedGitRootCwds.clear();
assert.equal(result?.block, true, "fails closed when the selected Git root cannot be resolved");

failedBranchCwds.add("/repo");
result = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: "git -C /repo push" },
}, { ...ctx, cwd: worktreeRoot });
failedBranchCwds.clear();
assert.equal(result?.block, true, "fails closed when the selected branch cannot be resolved");

const safeMainCases = [
  "git branch --list feature",
  "git grep branch README.md",
  "git grep tag README.md",
  "git grep worktree README.md",
  "git push --tags",
  "git push --dry-run",
  "git push origin feature",
  "git add docs/superpowers/specs/design.md",
  "cat <<'EOF'\ngit branch example\nEOF",
  "cat <<'EOF'\n$(git tag literal)\nEOF",
  "cat <<'ONE' <<'TWO'\n$(git tag literal-one)\nONE\n$(git tag literal-two)\nTWO",
  "cat <<E\"OF\"\n$(git tag literal-mixed-quote)\nEOF",
  "cat <<E\"\\Q\"\nEQ\n$(git tag literal-backslash)\nE\\Q",
  `git -C ${worktreeRoot} push`,
  `cd ./${path.relative("/repo", worktreeRoot)} && git push`,
];
for (const command of safeMainCases) {
  const allowed = await handlers.get("tool_call")({
    toolName: "bash",
    input: { command },
  }, ctx);
  assert.equal(allowed, undefined, `allows non-destructive Git command: ${command}`);
}

const longInspectionCommand = [
  ...Array.from({ length: 25 }, (_, index) =>
    `git -C /repo rev-parse HEAD > /tmp/revision-${index}.txt`),
  `git ${Array.from({ length: 25 }, () => "-C/repo").join(" ")} rev-parse HEAD`,
  `git ${Array.from({ length: 25 }, () => "--no-pager").join(" ")} rev-parse HEAD`,
  `git ${Array.from({ length: 25 }, () => "--git-dir=/repo/.git").join(" ")} rev-parse HEAD`,
  `git ${Array.from({ length: 25 }, () => '-c user.name="A B"').join(" ")} rev-parse HEAD`,
].join("\n");
const inspectionStartedAt = performance.now();
const longInspectionResult = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: longInspectionCommand },
}, ctx);
const inspectionElapsedMs = performance.now() - inspectionStartedAt;
assert.equal(longInspectionResult, undefined,
  "allows a long multi-line Git inspection command");
assert.ok(inspectionElapsedMs < 1000,
  `parses a long multi-line Git inspection command promptly (${inspectionElapsedMs} ms)`);

result = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: "echo $(cd /repo && git push)" },
}, { ...ctx, cwd: worktreeRoot });
assert.equal(result?.block, true,
  "blocks a nested push after its command substitution changes to main");

result = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: "echo `cd /repo && git push`" },
}, { ...ctx, cwd: worktreeRoot });
assert.equal(result?.block, true,
  "blocks a nested push after its backtick substitution changes to main");

branch = "feature";
result = await handlers.get("tool_call")({
  toolName: "bash",
  input: { command: "git push" },
}, ctx);
assert.equal(result, undefined, "allows implicit push from a verified feature branch");

console.log("pi manual naming, pane binding and Git parsing checks complete");
NODE

env -u BB_THREAD_ID PI_HOOK_TEST_HOME="$TMPROOT/home" \
  PI_HOOK_TEST_WORKTREE="$TMPROOT/worktree" \
  "${node_cmd[@]}" "$TMPROOT/check.mjs" "$TMPROOT/managed-hooks.mjs"
