import fs from "node:fs";
import path from "node:path";

const SHELL_VALUE_PART = String.raw`(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s;&|()'"\\])`;
const SHELL_VALUE = `(?:${SHELL_VALUE_PART})+`;
const GIT_GLOBAL_LONG_VALUE_OPTION = "(?:git-dir|work-tree|namespace|super-prefix|config-env|exec-path)";
const GIT_GLOBAL_OPTION = `(?:(?:-C|-c)(?:${SHELL_VALUE}|\\s+${SHELL_VALUE})|--${GIT_GLOBAL_LONG_VALUE_OPTION}(?:=${SHELL_VALUE}|\\s+${SHELL_VALUE})|--(?!${GIT_GLOBAL_LONG_VALUE_OPTION}(?:=|\\s|$))\\S+|-(?![-Cc])\\S+)`;
const GIT_PREAMBLE = `(^|[;&|()])\\s*(?:(?:(?:if|then|do|elif|while|until)\\s+|!\\s+)*)((?:(?:[A-Za-z_][A-Za-z0-9_]*)=\\S+\\s+|command\\s+|env\\s+|sudo(?:\\s+-\\S+)*\\s+|time(?:\\s+-\\S+)*\\s+)*)git(?:\\s+${GIT_GLOBAL_OPTION})*\\s+`;

function warn(message, error) {
  const detail = error instanceof Error ? error.message : String(error ?? "unknown error");
  console.warn(`[managed-hooks] ${message}: ${detail}`);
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

function splitShellSegments(command) {
  const segments = [];
  let current = "";
  let quote = "";
  let escaped = false;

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
    if ("&|();\n\r".includes(char)) {
      if (current.trim()) segments.push(current.trim());
      current = "";
      continue;
    }
    current += char;
  }
  if (current.trim()) segments.push(current.trim());
  return segments;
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

function matchesGitCommand(command, blocked) {
  for (const substitution of shellCommandSubstitutions(command)) {
    if (matchesGitCommand(substitution.payload, blocked)) return true;
  }
  return splitCommandSegments(command).some(segment => blocked.test(normalizeShellCommand(segment)));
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
    if (matchesGitCommand(command, blocked)) return reason;
  } catch (error) {
    if (error?.code !== "ENOENT") warn(`cannot load Git command guard ${configPath}`, error.message);
  }
  return "";
}

export default function managedHooks(pi) {
  pi.on("tool_call", (event) => {
    if (event.toolName !== "bash") return;
    const reason = configuredGitCommandBlockReason(event.input.command || "");
    if (reason) return { block: true, reason };
  });
}
