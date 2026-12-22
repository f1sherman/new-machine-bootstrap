
The user's interactive shell is zsh on every host. Write copy-paste shell examples in zsh, never bash-only syntax. Tag command blocks `zsh`. Assume a zsh no newer than one year old.
- Write `${var}` when text follows a variable. `$var:x` is a zsh modifier.
- Quote any word with `?`, `*`, `[`, `&`, or `!`, such as URLs. Use single quotes when text has `!`.
- A glob with no match is an error. Add `(N)` to the glob, or test first.
- A variable does not split into words. Use an array, or `${=var}`.
- Arrays start at 1. Use `${(P)name}` for `${!name}`, `read "?prompt: " var` for `read -p`, and `print` or `printf` for `echo -e`.
- Never name a variable `path`, `status`, `argv`, `commands`, `functions`, `aliases`, `options`, or `history`.
- Do not put `#` comments in paste blocks.
- Files that other tools run (CI steps, repo scripts) follow the file's own shebang and the repo rules. Commands you run yourself follow the tool's shell. This section covers only examples the user copies and pastes.
