import { randomBytes } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const COMMAND_TIMEOUT_MS = 5000;
const SESSION_GOAL_MAX_LENGTH = 80;
const SHELL_TOKEN = "[^\\s;&|()]+";
const SHELL_VALUE_PART = String.raw`(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s;&|()'"\\])`;
const SHELL_VALUE = `(?:${SHELL_VALUE_PART})+`;
const GIT_GLOBAL_LONG_VALUE_OPTION = "(?:git-dir|work-tree|namespace|super-prefix|config-env|exec-path)";
const GIT_GLOBAL_OPTION = `(?:(?:-C|-c)(?:${SHELL_VALUE}|\\s+${SHELL_VALUE})|--${GIT_GLOBAL_LONG_VALUE_OPTION}(?:=${SHELL_VALUE}|\\s+${SHELL_VALUE})|--(?!${GIT_GLOBAL_LONG_VALUE_OPTION}(?:=|\\s|$))\\S+|-(?![-Cc])\\S+)`;
const GIT_PREAMBLE = `(^|[;&|()])\\s*(?:(?:(?:if|then|do|elif|while|until)\\s+|!\\s+)*)((?:(?:[A-Za-z_][A-Za-z0-9_]*)=\\S+\\s+|command\\s+|env\\s+|sudo(?:\\s+-\\S+)*\\s+|time(?:\\s+-\\S+)*\\s+)*)git(?:\\s+${GIT_GLOBAL_OPTION})*\\s+`;

function warn(message, error) {
  const detail = error instanceof Error ? error.message : String(error ?? "unknown error");
  console.warn(`[managed-hooks] ${message}: ${detail}`);
}

async function exec(pi, command, args, options = {}) {
  try {
    return await pi.exec(command, args, { timeout: COMMAND_TIMEOUT_MS, ...options });
  } catch (error) {
    warn(`${command} ${args.join(" ")} failed`, error);
    return { stdout: "", stderr: String(error), code: 1, killed: false };
  }
}

function inTmux() {
  return Boolean(process.env.TMUX && process.env.TMUX_PANE);
}

function ownsTmuxPane() {
  return inTmux() && Boolean(process.stdout.isTTY);
}

function stateFile(key) {
  if (!process.env.TMUX_AGENT_STATE_DIR || !process.env.TMUX_PANE) return undefined;
  return path.join(process.env.TMUX_AGENT_STATE_DIR, `${process.env.TMUX_PANE}.${key}`);
}

function readState(key) {
  const file = stateFile(key);
  if (!file || !fs.existsSync(file)) return "";
  return fs.readFileSync(file, "utf8").trim();
}

async function tmuxOption(pi, key) {
  if (!inTmux()) return "";
  const result = await exec(pi, "tmux", ["show-options", "-qv", "-p", "-t", process.env.TMUX_PANE, key]);
  return result.code === 0 ? result.stdout.trim() : "";
}

async function bindPiPane(pi, ctx) {
  // Nested / non-interactive pi invocations (subagent children, `pi -p`)
  // inherit TMUX_PANE but run without a TTY; they must not clobber the
  // pane's session binding used by `pir`.
  if (!ownsTmuxPane()) return;
  await exec(pi, "tmux-agent-state", ["set-kind", "pi"]);
  const sessionFile = ctx?.sessionManager?.getSessionFile?.() || "";
  if (!sessionFile) return;
  await exec(pi, "tmux", ["set-option", "-p", "-t", process.env.TMUX_PANE, "@persist_pi_session_file", sessionFile]);
}

async function boundWorktreePath(pi, fallbackCwd) {
  const statePath = readState("@agent_worktree_path");
  if (statePath) return statePath;
  const tmuxPath = await tmuxOption(pi, "@agent_worktree_path");
  return tmuxPath || fallbackCwd;
}

function expandHome(filePath) {
  if (filePath === "~") return process.env.HOME || filePath;
  if (filePath.startsWith("~/")) return path.join(process.env.HOME || "", filePath.slice(2));
  return filePath;
}

function probeDir(filePath, fallbackCwd) {
  const expandedPath = expandHome(filePath);
  let probe = path.isAbsolute(expandedPath) ? expandedPath : path.resolve(fallbackCwd, expandedPath);
  if (!fs.existsSync(probe) || !fs.statSync(probe).isDirectory()) {
    probe = path.dirname(probe);
  }

  while (!fs.existsSync(probe) && probe !== path.dirname(probe)) {
    probe = path.dirname(probe);
  }

  return fs.existsSync(probe) ? probe : fallbackCwd;
}

async function gitRoot(pi, cwd) {
  const result = await exec(pi, "git", ["-C", cwd, "rev-parse", "--show-toplevel"]);
  if (result.code !== 0 || result.killed) return "";
  return result.stdout.trim();
}

async function branchName(pi, cwd) {
  const root = await gitRoot(pi, cwd);
  if (!root) return "";
  const result = await exec(pi, "git", ["-C", root, "branch", "--show-current"]);
  if (result.code !== 0) return "";
  return result.stdout.trim();
}

async function onMainBranch(pi, cwd) {
  return (await branchName(pi, cwd)) === "main";
}

async function isAgentStatePath(pi, candidate, cwd) {
  const classifier = process.env.AGENT_STATE_PATH_CMD
    || path.join(process.env.HOME || "", ".local", "bin", "agent-state-path");
  const result = await exec(pi, classifier, [candidate], { cwd });
  return !result.killed && result.code === 0;
}

function shellWrappedPayload(segment) {
  const match = segment.match(/^(?:command\s+|env\s+(?:\S+\s+)*|sudo(?:\s+-\S+)*\s+|time(?:\s+-\S+)*\s+)*(?:\S+\/)?(?:bash|sh|zsh)(?:\s+-\S+)*\s+-[A-Za-z]*c[A-Za-z]*(?:\s+\S+)*\s+(['"])([\s\S]*)\1(?:\s+.*)?$/);
  return match ? match[2] : "";
}

function shellBacktickSubstitutionEnd(command, start) {
  let quote = "";
  let escaped = false;

  for (let i = start + 1; i < command.length; i += 1) {
    const char = command[i];
    if (escaped) {
      escaped = false;
      continue;
    }
    if (char === "\\") {
      escaped = true;
      continue;
    }
    if (quote) {
      if (char === quote) quote = "";
      continue;
    }
    if (char === "'" || char === '"') {
      quote = char;
      continue;
    }
    if (char === "`") return i;
  }

  return -1;
}

function shellCommandSubstitutionEnd(command, start) {
  let depth = 1;
  let quote = "";
  let escaped = false;

  for (let i = start + 2; i < command.length; i += 1) {
    const char = command[i];
    if (escaped) {
      escaped = false;
      continue;
    }
    if (char === "\\" && quote !== "'") {
      escaped = true;
      continue;
    }
    if (quote !== "'" && char === "`") {
      const substitutionEnd = shellBacktickSubstitutionEnd(command, i);
      if (substitutionEnd !== -1) {
        i = substitutionEnd;
        continue;
      }
    }
    if (quote) {
      if (char === quote) quote = "";
      continue;
    }
    if (char === "'" || char === '"') {
      quote = char;
      continue;
    }
    if (char === "(") depth += 1;
    if (char === ")") {
      depth -= 1;
      if (depth === 0) return i;
    }
  }

  return -1;
}

function quotedHeredocBodyRanges(command) {
  const ranges = [];
  const pending = [];
  let active;
  let offset = 0;

  function markersFor(line) {
    const markers = [];
    let quote = "";
    let escaped = false;

    for (let i = 0; i < line.length; i += 1) {
      const char = line[i];
      if (escaped) {
        escaped = false;
        continue;
      }
      if (char === "\\" && quote !== "'") {
        escaped = true;
        continue;
      }
      if (quote) {
        if (char === quote) quote = "";
        continue;
      }
      if (char === "'" || char === '"') {
        quote = char;
        continue;
      }
      if (line.slice(i, i + 2) !== "<<" || line[i + 2] === "<") continue;

      let cursor = i + 2;
      const stripTabs = line[cursor] === "-";
      if (stripTabs) cursor += 1;
      while (/\s/.test(line[cursor] ?? "")) cursor += 1;

      let delimiter = "";
      let delimiterQuote = "";
      let literal = false;
      let end = cursor;
      for (; end < line.length; end += 1) {
        const delimiterChar = line[end];
        if (delimiterQuote) {
          if (delimiterChar === delimiterQuote) {
            delimiterQuote = "";
          } else if (delimiterChar === "\\" && delimiterQuote === '"' && end + 1 < line.length) {
            const escapedCharacter = line[end + 1];
            if (["$", "`", '"', "\\"].includes(escapedCharacter)) {
              delimiter += escapedCharacter;
              end += 1;
            } else {
              delimiter += delimiterChar;
            }
          } else {
            delimiter += delimiterChar;
          }
          continue;
        }
        if (delimiterChar === "'" || delimiterChar === '"') {
          literal = true;
          delimiterQuote = delimiterChar;
          continue;
        }
        if (delimiterChar === "\\" && end + 1 < line.length) {
          literal = true;
          delimiter += line[end + 1];
          end += 1;
          continue;
        }
        if (/\s/.test(delimiterChar) || ";&|<>".includes(delimiterChar)) break;
        delimiter += delimiterChar;
      }
      if (delimiter && !delimiterQuote) {
        markers.push({ delimiter, stripTabs, literal });
        i = end - 1;
      }
    }
    return markers;
  }

  for (const lineWithEnding of command.match(/[^\n]*(?:\n|$)/g) ?? []) {
    if (!lineWithEnding) continue;
    const line = lineWithEnding.replace(/\n$/, "").replace(/\r$/, "");
    if (active) {
      const candidate = active.stripTabs ? line.replace(/^\t+/, "") : line;
      if (candidate === active.delimiter) {
        if (active.literal) ranges.push({ start: active.start, end: offset });
        const next = pending.shift();
        active = next ? { ...next, start: offset + lineWithEnding.length } : undefined;
      }
      offset += lineWithEnding.length;
      continue;
    }

    pending.push(...markersFor(line));
    const marker = pending.shift();
    if (marker) {
      active = {
        ...marker,
        start: offset + lineWithEnding.length,
      };
    }
    offset += lineWithEnding.length;
  }

  if (active?.literal) ranges.push({ start: active.start, end: command.length });
  return ranges;
}

function shellCommandSubstitutions(command) {
  const substitutions = [];
  const literalRanges = quotedHeredocBodyRanges(command);
  let literalRangeIndex = 0;
  let quote = "";
  let escaped = false;

  for (let i = 0; i < command.length; i += 1) {
    while (literalRanges[literalRangeIndex]?.end <= i) literalRangeIndex += 1;
    const literalRange = literalRanges[literalRangeIndex];
    if (literalRange && literalRange.start <= i) {
      i = literalRange.end - 1;
      continue;
    }

    const char = command[i];
    if (escaped) {
      escaped = false;
      continue;
    }
    if (char === "\\" && quote !== "'") {
      escaped = true;
      continue;
    }
    if (quote === "'") {
      if (char === "'") quote = "";
      continue;
    }
    if (!quote && char === "'") {
      quote = "'";
      continue;
    }
    if (char === "`") {
      const end = shellBacktickSubstitutionEnd(command, i);
      if (end === -1) continue;
      substitutions.push({ start: i, end, payload: command.slice(i + 1, end) });
      i = end;
      continue;
    }
    if (char === '"') {
      quote = quote === '"' ? "" : '"';
      continue;
    }
    if (char !== "$" || command[i + 1] !== "(") continue;

    const end = shellCommandSubstitutionEnd(command, i);
    if (end === -1) continue;
    substitutions.push({ start: i, end, payload: command.slice(i + 2, end) });
    i = end;
  }

  return substitutions;
}

function normalizeShellCommand(command) {
  let cursor = 0;
  let masked = "";
  for (const substitution of shellCommandSubstitutions(command)) {
    masked += command.slice(cursor, substitution.start);
    masked += "__command_substitution__";
    cursor = substitution.end + 1;
  }
  masked += command.slice(cursor);
  return masked.replace(/\s+/g, " ").trim();
}

function splitShellSteps(command) {
  const steps = [];
  let current = "";
  let quote = "";
  let escaped = false;
  let precedingSeparator = "";
  let depth = 0;

  const pushStep = (separator) => {
    if (current.trim()) steps.push({ command: current.trim(), separator, precedingSeparator, depth });
    current = "";
    precedingSeparator = separator;
  };

  for (let i = 0; i < command.length; i += 1) {
    const char = command[i];
    if (escaped) {
      current += char;
      escaped = false;
      continue;
    }
    if (char === "\\" && quote !== "'") {
      current += char;
      escaped = true;
      continue;
    }
    if (quote !== "'" && char === "`") {
      const substitutionEnd = shellBacktickSubstitutionEnd(command, i);
      if (substitutionEnd !== -1) {
        current += command.slice(i, substitutionEnd + 1);
        i = substitutionEnd;
        continue;
      }
    }
    if (!quote && char === "$" && command[i + 1] === "(") {
      const substitutionEnd = shellCommandSubstitutionEnd(command, i);
      if (substitutionEnd !== -1) {
        current += command.slice(i, substitutionEnd + 1);
        i = substitutionEnd;
        continue;
      }
    }
    if (quote) {
      current += char;
      if (char === quote) quote = "";
      continue;
    }
    if (char === "'" || char === '"') {
      current += char;
      quote = char;
      continue;
    }
    if (char === "&" || char === "|") {
      const separator = char === "|" && command[i + 1] === "&"
        ? "|&"
        : command[i + 1] === char ? char + char : char;
      pushStep(separator);
      if (separator.length === 2) i += 1;
      continue;
    }
    if (char === "(") {
      pushStep(char);
      depth += 1;
      continue;
    }
    if (char === ")") {
      pushStep(char);
      depth = Math.max(0, depth - 1);
      continue;
    }
    if (char === ";" || char === "\n" || char === "\r") {
      pushStep(char);
      continue;
    }
    current += char;
  }

  pushStep("");
  return steps;
}

function splitShellSegments(command) {
  return splitShellSteps(command).map((step) => step.command);
}

function splitCommandSegments(command) {
  const expanded = [];
  for (const segment of splitShellSegments(command)) {
    const payload = shellWrappedPayload(segment);
    if (payload) {
      expanded.push(...splitCommandSegments(payload));
    } else {
      expanded.push(segment);
    }
  }
  return expanded;
}

function unquoteShellToken(token) {
  if ((token.startsWith('"') && token.endsWith('"')) || (token.startsWith("'") && token.endsWith("'"))) {
    return token.slice(1, -1);
  }
  return token;
}

function gitCommandCwd(segment, fallbackCwd) {
  const tokens = segment.replace(/\s+/g, " ").trim().split(" ").map(unquoteShellToken);
  const gitIndex = tokens.indexOf("git");
  if (gitIndex === -1) return fallbackCwd;

  let selectedCwd = fallbackCwd;
  for (let i = gitIndex + 1; i < tokens.length; i += 1) {
    const token = tokens[i];
    if (token === "push" || token === "commit" || token === "add" || token === "worktree" || token === "branch" || token === "switch" || token === "checkout") break;
    if (token === "-C" && tokens[i + 1]) {
      selectedCwd = path.isAbsolute(tokens[i + 1]) ? tokens[i + 1] : path.resolve(selectedCwd, tokens[i + 1]);
      i += 1;
    } else if (token.startsWith("-C") && token.length > 2) {
      const value = token.slice(2);
      selectedCwd = path.isAbsolute(value) ? value : path.resolve(selectedCwd, value);
    }
  }

  return selectedCwd;
}

function rawShellTokens(segment) {
  const tokens = [];
  let current = "";
  let quote = "";
  let escaped = false;

  const pushToken = () => {
    if (current) tokens.push(current);
    current = "";
  };

  for (let i = 0; i < segment.length; i += 1) {
    const char = segment[i];
    if (escaped) {
      current += char;
      escaped = false;
      continue;
    }
    if (char === "\\" && quote !== "'") {
      current += char;
      escaped = true;
      continue;
    }
    if (quote !== "'" && char === "`") {
      const substitutionEnd = shellBacktickSubstitutionEnd(segment, i);
      if (substitutionEnd !== -1) {
        current += segment.slice(i, substitutionEnd + 1);
        i = substitutionEnd;
        continue;
      }
    }
    if (quote) {
      current += char;
      if (char === quote) quote = "";
      continue;
    }
    if (char === "'" || char === '"') {
      current += char;
      quote = char;
      continue;
    }
    if (/\s/.test(char)) {
      pushToken();
      continue;
    }
    current += char;
  }

  if (quote || escaped) return { eligible: false, tokens: [] };
  pushToken();
  return { eligible: true, tokens };
}

function staticGitCOperand(rawOperand, allowHomeExpansion) {
  if (!rawOperand || ["$", "`", "*", "?", "[", "]", "{", "}", "\\", "\n", "\r", "&", "|", ";", "(", ")", "<", ">"].some((character) => rawOperand.includes(character))) {
    return { eligible: false, value: "" };
  }

  const singleQuoted = rawOperand.startsWith("'") && rawOperand.endsWith("'");
  const doubleQuoted = rawOperand.startsWith('"') && rawOperand.endsWith('"');
  const quoted = singleQuoted || doubleQuoted;
  const outerQuote = singleQuoted ? "'" : doubleQuoted ? '"' : "";
  if ((rawOperand.includes("'") || rawOperand.includes('"')) && !quoted) return { eligible: false, value: "" };
  if (outerQuote && rawOperand.split(outerQuote).length !== 3) return { eligible: false, value: "" };

  const value = quoted ? rawOperand.slice(1, -1) : rawOperand;
  if (!value || rawOperand.startsWith("#")) return { eligible: false, value: "" };
  if (quoted && value.startsWith("~")) return { eligible: false, value: "" };
  if (!quoted && value.startsWith("~")) {
    if (!allowHomeExpansion || (value !== "~" && !value.startsWith("~/")) || !process.env.HOME) {
      return { eligible: false, value: "" };
    }
  }
  return { eligible: true, value: quoted ? value : expandHome(value) };
}

function directGitSelection(segment, fallbackCwd) {
  const parsed = rawShellTokens(segment);
  const fallback = { eligible: false, cwd: fallbackCwd, staticCwds: [] };
  if (!parsed.eligible) return fallback;

  const gitIndex = parsed.tokens.indexOf("git");
  if (gitIndex === -1) return fallback;

  let eligible = gitIndex === 0;
  let selectedCwd = fallbackCwd;
  let selectedCwdKnown = eligible;
  const staticCwds = [];
  for (let i = gitIndex + 1; i < parsed.tokens.length; i += 1) {
    const token = parsed.tokens[i];
    if (token === "push") return { eligible, cwd: selectedCwd, staticCwds };

    let rawOperand = "";
    let allowHomeExpansion = false;
    if (token === "-C") {
      rawOperand = parsed.tokens[i + 1] || "";
      allowHomeExpansion = true;
      i += 1;
    } else if (token.startsWith("-C") && token.length > 2) {
      rawOperand = token.slice(2);
    } else {
      return { eligible: false, cwd: fallbackCwd, staticCwds };
    }

    const operand = staticGitCOperand(rawOperand, allowHomeExpansion);
    if (!operand.eligible) return { eligible: false, cwd: fallbackCwd, staticCwds };
    if (path.isAbsolute(operand.value)) {
      selectedCwd = operand.value;
      selectedCwdKnown = true;
    } else if (selectedCwdKnown) {
      selectedCwd = path.resolve(selectedCwd, operand.value);
    } else {
      eligible = false;
      continue;
    }
    staticCwds.push(selectedCwd);
  }

  return { eligible: false, cwd: fallbackCwd, staticCwds };
}

function configuredGitCommandBlockReason(command) {
  if (!process.env.HOME) return "";
  const configPath = path.join(process.env.HOME, ".pi/agent/git-command-guard.json");
  try {
    const { subcommand, reason } = JSON.parse(fs.readFileSync(configPath, "utf8"));
    if (typeof subcommand !== "string" || !/^[a-z][a-z-]*$/.test(subcommand)
        || typeof reason !== "string" || !reason.trim()) {
      throw new Error("expected a Git subcommand and a reason");
    }
    const blocked = new RegExp(`${GIT_PREAMBLE}${subcommand}([\\s;&|()]|$)`);
    for (const segment of splitCommandSegments(command)) {
      if (blocked.test(normalizeShellCommand(segment))) return reason;
    }
  } catch (error) {
    if (error?.code !== "ENOENT") warn(`cannot load Git command guard ${configPath}`, error.message);
  }
  return "";
}

function changedDirectoryOperand(segment) {
  const match = segment.replace(/\s+/g, " ").trim().match(/^cd(?:\s+--)?\s+([^\s;&|()]+)$/);
  return match ? match[1] : "";
}

function isStaticCdOperand(operand) {
  if (!operand || ["$", "`", "*", "?", "[", "]", "{", "}", "\\"].some((character) => operand.includes(character))) return false;

  const target = unquoteShellToken(operand);
  if (path.isAbsolute(target) || target.startsWith("./") || target.startsWith("../")) return true;
  return operand === target && (target === "~" || target.startsWith("~/"));
}

function changedDirectory(segment, cwd) {
  const operand = changedDirectoryOperand(segment);
  if (!operand) return "";
  const target = expandHome(unquoteShellToken(operand));
  return path.isAbsolute(target) ? target : path.resolve(cwd, target);
}

function changedDirectoryCandidates(segment, cwd) {
  const nextCwd = changedDirectory(segment, cwd);
  if (!nextCwd) return [];
  return [cwd, nextCwd];
}

async function anyMainBranch(pi, cwds) {
  for (const cwd of cwds) {
    if (await onMainBranch(pi, cwd)) return true;
  }
  return false;
}

async function allKnownBranches(pi, cwds) {
  for (const cwd of cwds) {
    if (!await branchName(pi, cwd)) return false;
  }
  return true;
}

async function allKnownNonMainBranches(pi, cwds) {
  for (const cwd of cwds) {
    const branch = await branchName(pi, cwd);
    if (!branch || branch === "main") return false;
  }
  return true;
}

function gitPushPositionals(segment) {
  const tokens = segment.replace(/\s+/g, " ").trim().split(" ").map(unquoteShellToken);
  const pushIndex = tokens.indexOf("push");
  if (pushIndex === -1) return [];

  const positionals = [];
  for (let i = pushIndex + 1; i < tokens.length; i += 1) {
    const token = tokens[i];
    if (token === "--") {
      positionals.push(...tokens.slice(i + 1));
      break;
    }
    if (token === "-o" || token === "--push-option" || token === "--receive-pack" || token === "--exec" || token === "--repo") {
      i += 1;
      continue;
    }
    if (token.startsWith("-")) continue;
    positionals.push(token);
  }
  return positionals;
}

function chatgptSitesHost(remote) {
  if (!remote.startsWith("https://")) return false;
  try {
    const url = new URL(remote);
    return url.hostname.toLowerCase() === "git.chatgpt-team.site";
  } catch {
    return false;
  }
}

async function isLegacyRemoteName(pi, root, remote) {
  for (const namespace of ["remotes", "branches"]) {
    const result = await exec(pi, "git", [
      "-C", root,
      "rev-parse", "--git-path", `${namespace}/${remote}`,
    ]);
    if (result.code !== 0 || result.killed) return true;

    const gitPath = result.stdout.trim();
    if (!gitPath) return true;
    const resolvedPath = path.isAbsolute(gitPath) ? gitPath : path.resolve(root, gitPath);
    if (fs.existsSync(resolvedPath)) return true;
  }
  return false;
}

function dynamicGitPushBlockReason(command) {
  const hasEvalWrapper = /\beval(?:\s|$)[^\n]*\bgit\s+push\b/.test(command);
  const hasArgumentExpansion = /\bgit\s+push\b[^\n;&|()]*(?:\$(?:[A-Za-z_{(])|`)/.test(command);
  return hasEvalWrapper || hasArgumentExpansion
    ? "Do not push to main directly. Open a PR."
    : "";
}

function strictShellWords(command) {
  if (/[$`*?\[\]{}\\<>();&|\r\n]/.test(command)) return null;

  const words = [];
  let current = "";
  let quote = "";
  let started = false;

  for (const character of command) {
    if (quote) {
      if (character === quote) quote = "";
      else current += character;
      started = true;
      continue;
    }
    if (character === "'" || character === '"') {
      quote = character;
      started = true;
      continue;
    }
    if (/\s/.test(character)) {
      if (started) words.push(current);
      current = "";
      started = false;
      continue;
    }
    current += character;
    started = true;
  }

  if (quote) return null;
  if (started) words.push(current);
  return words;
}

async function isChatgptSitesPush(pi, command, cwd) {
  const tokens = strictShellWords(command);
  if (!tokens) return false;

  let remote;
  let refspec;
  if (tokens.length === 4 && tokens[0] === "git" && tokens[1] === "push") {
    [remote, refspec] = tokens.slice(2);
  } else if (tokens.length === 6
    && tokens[0] === "git"
    && tokens[1] === "-c"
    && tokens[3] === "push") {
    const separator = tokens[2].indexOf("=");
    const configKey = separator === -1 ? tokens[2] : tokens[2].slice(0, separator);
    const configValue = separator === -1 ? "" : tokens[2].slice(separator + 1);
    if (configKey !== "http.extraHeader" || !configValue.trim()) return false;
    [remote, refspec] = tokens.slice(4);
  } else {
    return false;
  }

  if (refspec !== "HEAD:main" || !chatgptSitesHost(remote)) return false;

  const root = await gitRoot(pi, cwd);
  if (!root) return false;

  const remoteNames = await exec(pi, "git", ["-C", root, "remote"]);
  if (remoteNames.code !== 0 || remoteNames.killed) return false;
  if (remoteNames.stdout.split("\n").includes(remote)) return false;
  if (await isLegacyRemoteName(pi, root, remote)) return false;

  const checkRemote = `chatgpt-sites-check-${randomBytes(8).toString("hex")}`;
  const result = await exec(pi, "git", [
    "-C", root,
    "-c", `remote.${checkRemote}.url=${remote}`,
    "remote", "-v",
  ]);
  if (result.code !== 0 || result.killed) return false;

  const prefix = `${checkRemote}\t`;
  const suffix = " (push)";
  for (const line of result.stdout.split("\n")) {
    if (!line.startsWith(prefix) || !line.endsWith(suffix)) continue;
    return chatgptSitesHost(line.slice(prefix.length, -suffix.length));
  }
  return false;
}

async function pushMainBlockReason(pi, command, cwd, allowSitesPush = true) {
  const dynamicReason = dynamicGitPushBlockReason(command);
  if (dynamicReason) return dynamicReason;
  if (allowSitesPush && await isChatgptSitesPush(pi, command, cwd)) return "";

  const mainRef = "\\+?(([^\\s;&|()<>]+:)?(main|refs/heads/main)|:(main|refs/heads/main)?|:)";
  let segmentCwds = [cwd];
  let hasDirectoryTransitionCandidates = false;
  let nextImmediateCdAnd = false;
  let nextEligibleCdCwds = [];
  let simpleAndPrefix = true;
  for (const step of splitShellSteps(command)) {
    const immediateCdAnd = nextImmediateCdAnd;
    const eligibleCdCwds = nextEligibleCdCwds;
    nextImmediateCdAnd = false;
    nextEligibleCdCwds = [];

    const segment = step.command;
    for (const substitution of shellCommandSubstitutions(segment)) {
      for (const segmentCwd of segmentCwds) {
        const nestedReason = await pushMainBlockReason(pi, substitution.payload, segmentCwd, false);
        if (nestedReason) return nestedReason;
      }
    }

    const payload = shellWrappedPayload(segment);
    if (payload) {
      for (const segmentCwd of segmentCwds) {
        const nestedReason = await pushMainBlockReason(pi, payload, segmentCwd, false);
        if (nestedReason) return nestedReason;
      }
      simpleAndPrefix = false;
      continue;
    }

    const normalized = normalizeShellCommand(segment);
    const cdStep = /^cd(?:\s|$)/.test(normalized);
    if (cdStep) {
      const operand = changedDirectoryOperand(segment);
      const changedCwds = segmentCwds.map((segmentCwd) => changedDirectory(segment, segmentCwd)).filter(Boolean);
      hasDirectoryTransitionCandidates = true;
      if (changedCwds.length > 0) {
        segmentCwds = [...new Set(segmentCwds.flatMap((segmentCwd) => changedDirectoryCandidates(segment, segmentCwd)))];
      }
      nextImmediateCdAnd = step.depth === 0 && step.separator === "&&";
      if (nextImmediateCdAnd && simpleAndPrefix && isStaticCdOperand(operand)) {
        nextEligibleCdCwds = [...new Set(changedCwds)];
      }
      simpleAndPrefix = simpleAndPrefix && step.depth === 0 && step.separator === "&&";
      continue;
    }

    simpleAndPrefix = simpleAndPrefix && step.depth === 0 && step.separator === "&&";

    if (new RegExp(`${GIT_PREAMBLE}push(?:\\s+${SHELL_TOKEN})*\\s+${mainRef}([\\s;&|()<>]|$)`).test(normalized)) {
      return "Do not push to main directly. Open a PR.";
    }
    if (new RegExp(`${GIT_PREAMBLE}push(?:\\s+${SHELL_TOKEN})*\\s+(--all|--mirror)([\\s;&|()]|$)`).test(normalized)) {
      return "Do not push to main directly. Open a PR.";
    }

    const isGitPush = new RegExp(`${GIT_PREAMBLE}push([\\s;&|()]|$)`).test(normalized);
    if (!isGitPush) continue;

    const conservativeSelections = segmentCwds.map((segmentCwd) => directGitSelection(segment, segmentCwd));
    const directSelections = eligibleCdCwds.map((segmentCwd) => directGitSelection(segment, segmentCwd));
    const narrowedCwds = [...new Set(directSelections.map((selection) => selection.cwd))];
    const mayNarrow = immediateCdAnd
      && eligibleCdCwds.length > 0
      && step.depth === 0
      && step.precedingSeparator === "&&"
      && (step.separator === "" || step.separator === "&&")
      && directSelections.every((selection) => selection.eligible)
      && await allKnownNonMainBranches(pi, narrowedCwds);
    const allDirectSelectionsEligible = conservativeSelections.length > 0
      && conservativeSelections.every((selection) => selection.eligible);
    const standaloneCwds = [...new Set(conservativeSelections.map((selection) => selection.cwd))];
    const pipelineSeparators = ["|", "|&"];
    const maySelectStandalone = !immediateCdAnd
      && !hasDirectoryTransitionCandidates
      && !pipelineSeparators.includes(step.precedingSeparator)
      && !pipelineSeparators.includes(step.separator)
      && allDirectSelectionsEligible
      && conservativeSelections.every((selection) => selection.staticCwds.length > 0);
    if (maySelectStandalone && !await allKnownBranches(pi, standaloneCwds)) {
      return "Do not push to main directly. Open a PR.";
    }
    const fallbackCwds = [...new Set([
      ...segmentCwds,
      ...conservativeSelections.flatMap((selection) => selection.staticCwds),
    ])];
    const selectedCwds = mayNarrow
      ? narrowedCwds
      : maySelectStandalone
        ? standaloneCwds
        : fallbackCwds;
    const pushPositionals = gitPushPositionals(segment);
    const safePushMode = /(^|\s)(--dry-run|--tags)(\s|$)/.test(normalized);
    const headPush = pushPositionals.includes("HEAD");
    const implicitPush = !safePushMode && pushPositionals.length <= 1;
    if ((headPush || implicitPush) && await anyMainBranch(pi, selectedCwds)) {
      return "Do not push to main directly. Open a PR.";
    }
  }

  return "";
}

function isSuperpowersDocsPath(filePath) {
  return /(^|\/)docs\/superpowers(\/|$)/.test(filePath.replaceAll(path.sep, "/"));
}

function forceAddOperandsTargetSuperpowersDocs(segment, cwd) {
  const tokens = segment.replace(/\s+/g, " ").trim().split(" ").map(unquoteShellToken);
  const addIndex = tokens.indexOf("add");
  if (addIndex === -1) return false;
  for (const token of tokens.slice(addIndex + 1)) {
    if (!token || token.startsWith("-")) continue;
    const expanded = expandHome(token);
    const absolute = path.isAbsolute(expanded) ? expanded : path.resolve(cwd, expanded);
    if (isSuperpowersDocsPath(absolute)) return true;
  }
  return false;
}

function forceAddSuperpowersDocsBlockReason(command, cwd) {
  let segmentCwd = cwd;
  for (const segment of splitCommandSegments(command)) {
    const normalized = normalizeShellCommand(segment);
    const nextCwd = changedDirectory(segment, segmentCwd);
    if (nextCwd) {
      segmentCwd = nextCwd;
      continue;
    }

    const isGitAdd = new RegExp(`${GIT_PREAMBLE}add([\\s;&|()]|$)`).test(normalized);
    const hasForce = /(^|\s)--f[a-z]*(\s|=|$)|(^|\s)-[A-Za-z]*f[A-Za-z]*(\s|$)/.test(normalized);
    const gitCwd = gitCommandCwd(segment, segmentCwd);
    if (isGitAdd && hasForce && (normalized.includes("docs/superpowers") || isSuperpowersDocsPath(gitCwd) || forceAddOperandsTargetSuperpowersDocs(segment, gitCwd))) {
      return "docs/superpowers/ may be gitignored intentionally. Do not bypass .gitignore with -f / --force.";
    }
  }
  return "";
}

async function bashCommandBlockReason(pi, command, cwd) {
  for (const substitution of shellCommandSubstitutions(command)) {
    const nestedReason = await bashCommandBlockReason(pi, substitution.payload, cwd);
    if (nestedReason) return nestedReason;
  }

  const worktreeReason = worktreeCommandBlockReason(command);
  if (worktreeReason) {
    const root = await gitRoot(pi, cwd);
    if (root && await isAgentStatePath(pi, root, cwd)) {
      return `${worktreeReason} Edit generated agent state in place without branches or worktrees.`;
    }
    return worktreeReason;
  }

  return configuredGitCommandBlockReason(command)
    || await pushMainBlockReason(pi, command, cwd)
    || forceAddSuperpowersDocsBlockReason(command, cwd);
}

function worktreeCommandBlockReason(command) {
  const normalized = normalizeShellCommand(command);
  if (new RegExp(`${GIT_PREAMBLE}worktree\\s+add(?:\\s|$)`).test(normalized)) {
    return "Do not run git worktree add directly. Use repo-start instead.";
  }
  if (new RegExp(`${GIT_PREAMBLE}worktree\\s+remove(?:\\s|$)`).test(normalized)) {
    return "Do not run git worktree remove directly. Use repo-end to finish work.";
  }

  const checkoutCreate = new RegExp(`${GIT_PREAMBLE}checkout(?:\\s+${SHELL_TOKEN})*\\s+(?:-[^-\\s;&|()]*[bBt][^\\s;&|()]*|--orphan|--track)(?:[=\\s]|$)`);
  const switchCreate = new RegExp(`${GIT_PREAMBLE}switch(?:\\s+${SHELL_TOKEN})*\\s+(?:-[^-\\s;&|()]*[cCt][^\\s;&|()]*|--create|--force-create|--track|--orphan)(?:[=\\s]|$)`);
  const branchListMode = new RegExp(`${GIT_PREAMBLE}branch(?:\\s+${SHELL_TOKEN})*\\s+(?:-l|--list|--contains|--no-contains|--merged|--no-merged|--points-at|--show-current)(?:[=\\s]|$)`);
  const branchCreate = new RegExp(`${GIT_PREAMBLE}branch(?:\\s+(?:-[qvV]+|--quiet|--verbose|--no-color|--no-column|--format(?:=${SHELL_TOKEN})?|--sort(?:=${SHELL_TOKEN})?|--color(?:=${SHELL_TOKEN})?|--column(?:=${SHELL_TOKEN})?|--format\\s+${SHELL_TOKEN}|--sort\\s+${SHELL_TOKEN}|--color\\s+${SHELL_TOKEN}|--column\\s+${SHELL_TOKEN}))*\\s+(?:--\\s+)?[^-\\s;&|()][^\\s;&|()]*`);
  const branchOptionCreate = new RegExp(`${GIT_PREAMBLE}branch(?:\\s+${SHELL_TOKEN})*\\s+(?:-[^-\\s;&|()]*[fcmCM][^\\s;&|()]*|--force|--copy|--move|--track|--no-track|--set-upstream|--create-reflog|--recurse-submodules)(?:[=\\s]|$)`);

  if (checkoutCreate.test(normalized) || switchCreate.test(normalized)) {
    return "Do not create branches directly. Use repo-start <branch> instead.";
  }
  if (!branchListMode.test(normalized) && (branchCreate.test(normalized) || branchOptionCreate.test(normalized))) {
    return "Do not create branches directly. Use repo-start <branch> instead.";
  }
  return "";
}

function normalizeSuperpowersSpecPath(candidatePath, cwd, repoRoot, resolveFrom = cwd) {
  if (!candidatePath) return "";
  const unquoted = candidatePath.replace(/^['\"`]+|['\"`.,:;]+$/g, "");
  if (/[*?[\]]/.test(unquoted)) return "";
  const expanded = expandHome(unquoted.startsWith("./") ? unquoted.slice(2) : unquoted);
  const absolute = path.isAbsolute(expanded) ? expanded : path.resolve(resolveFrom, expanded);
  const root = repoRoot || cwd;
  const relative = path.relative(root, absolute).replaceAll(path.sep, "/");
  if (/^docs\/superpowers\/specs\/[^/]+[.]md$/.test(relative)) return absolute;
  return "";
}

function superpowersSpecPath(event, cwd, repoRoot) {
  return normalizeSuperpowersSpecPath(event.input.path || event.input.file_path || "", cwd, repoRoot, cwd);
}

function superpowersSpecPathsInCommand(command, cwd, repoRoot) {
  const paths = [];
  const pathPattern = /(?:^|[\s'"`])((?:\.\/)?docs\/superpowers\/specs\/[^\s'"`;&|()<>]+[.]md|\/[^\s'"`;&|()<>]*\/docs\/superpowers\/specs\/[^\s'"`;&|()<>]+[.]md)(?=$|[\s'"`.,:;]|[;&|()<>])/g;
  for (const match of command.matchAll(pathPattern)) {
    const specPath = normalizeSuperpowersSpecPath(match[1], cwd, repoRoot, repoRoot || cwd);
    if (specPath && fs.existsSync(specPath) && !paths.includes(specPath)) paths.push(specPath);
  }
  return paths;
}

async function setCurrentSpec(pi, specPath) {
  if (!ownsTmuxPane()) return;
  await exec(pi, "tmux", ["set-option", "-p", "-t", process.env.TMUX_PANE, "@agent_current_spec_path", specPath]);
}

async function updateCurrentSpec(pi, event, ctx) {
  if (ctx.mode !== "tui" || !inTmux()) return;
  if (event.toolName !== "edit" && event.toolName !== "write") return;
  const targetPath = event.input.path || event.input.file_path || "";
  const targetCwd = targetPath ? probeDir(targetPath, ctx.cwd) : ctx.cwd;
  const root = await gitRoot(pi, targetCwd);
  const specPath = superpowersSpecPath(event, ctx.cwd, root);
  if (!specPath) return;
  await setCurrentSpec(pi, specPath);
}

async function updateCurrentSpecFromBash(pi, event, ctx) {
  if (ctx.mode !== "tui" || !inTmux() || event.isError) return;
  const command = event.input?.command || "";
  if (!command.includes("docs/superpowers/specs")) return;
  const cwd = await boundWorktreePath(pi, ctx.cwd);
  const root = await gitRoot(pi, cwd);
  const specPaths = superpowersSpecPathsInCommand(command, cwd, root);
  if (specPaths.length !== 1) return;
  await setCurrentSpec(pi, specPaths[0]);
}

function normalizeSessionName(value) {
  if (typeof value !== "string" || /[\r\n]/.test(value)) return "";
  const name = value.trim().replace(/ +/g, " ");
  if (name.length > SESSION_GOAL_MAX_LENGTH || /[\p{Cc}"'`]/u.test(name) || /^goal\s*:/i.test(name)) return "";
  return name;
}

export default function managedHooks(pi) {
  const isBbSession = Boolean(process.env.BB_THREAD_ID?.trim());
  if (!isBbSession) {
    pi.on("session_start", async (_event, ctx) => {
      if (ctx.mode === "tui") await bindPiPane(pi, ctx);
    });

    pi.registerTool({
      name: "set_session_name",
      label: "Set Session Name",
      description: "Set the Pi session name only when the user asks to name or rename it.",
      parameters: {
        type: "object",
        properties: {
          name: { type: "string", description: "One unquoted line, at most 80 characters." },
        },
        required: ["name"],
        additionalProperties: false,
      },
      async execute(_toolCallId, params) {
        const name = normalizeSessionName(params.name);
        if (!name) throw new Error("Session name must be one line, unquoted, and at most 80 characters.");
        pi.setSessionName(name);
        return {
          content: [{ type: "text", text: `Session name set to: ${name}` }],
          details: { name },
        };
      },
    });
  }

  pi.on("tool_call", async (event, ctx) => {
    if (event.toolName === "bash") {
      const command = event.input.command || "";
      const reason = await bashCommandBlockReason(pi, command, ctx.cwd);
      if (reason) return { block: true, reason };
      return;
    }

    if (!isBbSession && (event.toolName === "edit" || event.toolName === "write")) {
      await updateCurrentSpec(pi, event, ctx);
    }
  });

  pi.on("tool_result", async (event, ctx) => {
    if (event.toolName !== "bash") return;
    if (event.isError || isBbSession) return;
    await updateCurrentSpecFromBash(pi, event, ctx);
  });
}
