#!/bin/bash
# Pass a Linux mise binary matching the container architecture. No registry access.
set -euo pipefail
docker run --rm -i --network none -e "FIXTURE_DATA_DIR=${2:-}" \
  -v "${1:?absolute path to Linux mise}:/usr/local/bin/mise:ro" \
  -v "$PWD/roles/common/files/bin/retire-mise-npm-tools:/policy:ro" \
  ruby:4.0.10-bookworm bash -seu <<'FIXTURE'
export MISE_OFFLINE=1 MISE_NPM_PACKAGE_MANAGER=npm
mkdir -p ~/.local/bin ~/.config/mise
# Let mise perform the installs, tracking and removal. Stub only package delivery.
cat >/usr/local/bin/npm <<'NPM'
#!/bin/bash
set -eu
release=${3##*@}
if [[ $release == 0.8.0 ]]; then exit 1; fi
name=codex
[[ $3 != *pi-coding-agent* ]] || name=pi
while [[ $1 != --prefix ]]; do shift; done
mkdir -p "$2/bin"
printf '#!/bin/sh\necho %s\n' "$release" >"$2/bin/$name"
chmod +x "$2/bin/$name"
NPM
chmod +x /usr/local/bin/npm
codex=npm:@openai/codex
pi=npm:@earendil-works/pi-coding-agent
if [[ -n $FIXTURE_DATA_DIR ]]; then export MISE_DATA_DIR=$FIXTURE_DATA_DIR; fi
root=${MISE_DATA_DIR:-$HOME/.local/share/mise}/installs/npm-openai-codex
upgrade() {
  local pin=0.$1.0 keep=${2:-'{}'} pins before
  pins="{\"codex\":\"$pin\",\"pi\":\"$pin\"}"
  printf '[tools]\n"%s" = "%s"\n"%s" = "%s"\n' "$codex" "$pin" "$pi" "$pin" >~/.config/mise/config.toml
  before=$(python3 /policy mise "$pins" "$keep") || return 1
  mise install --yes "$codex@$pin" "$pi@$pin" || return 1
  ln -sf "$root/$pin/bin/codex" ~/.local/bin/codex
  ln -sf "$(mise where "$pi")/bin/pi" ~/.local/bin/pi
  if [[ $1 == 9 ]]; then printf '#!/bin/sh\nexit 1\n' >~/.local/bin/pi; fi
  python3 /policy mise "$pins" "$keep" "$before"
}
mise install "$codex@0.0.1"
upgrade 1
upgrade 2 '{"codex":["0.1.0"]}'
upgrade 3 '{"codex":["0.1.0","0.2.0"]}'
test -x "$root/0.1.0/bin/codex"
test -x "$root/0.2.0/bin/codex"
test ! -e "$root/../npm-earendil-works-pi-coding-agent/0.2.0"
if upgrade 4 '{"codex":["0.1.0","0.2.0","0.3.0"]}'; then exit 1; fi
test ! -e "$root/0.4.0"
mkdir /project
printf '[tools]\n"%s" = "0.1.0"\n' "$codex" >/project/mise.toml
(cd /project && mise trust && mise ls --current)
touch "$root/0.2.0/.keep"
cp /bin/sleep "$root/0.3.0/bin/codex"
"$root/0.3.0/bin/codex" 120 &
pid=$!
# An interpreter retains the stable launcher path even after relinking.
pi_root=$root/../npm-earendil-works-pi-coding-agent
printf 'import time\nopen("/ready", "w").close()\ntime.sleep(120)\n' >~/.local/bin/pi
(exec -a node /usr/bin/python3 -B ~/.local/bin/pi) &
pi_pid=$!
for i in {1..100}; do [[ ! -f /ready ]] || break; sleep 0.05; done
test -f /ready
upgrade 4
kill -0 "$pi_pid"
test -x "$pi_root/0.3.0/bin/pi"
kill "$pi_pid"
kill -0 "$pid"
test -x "$root/0.3.0/bin/codex"
upgrade 5
test ! -e "$pi_root/0.3.0"
test -x "$root/0.3.0/bin/codex"
kill "$pid"
test ! -e "$root/0.4.0"
(exec -a pi-rpc /bin/sleep 120) &
rpc_pid=$!
upgrade 6
test ! -e "$root/0.3.0"
kill -0 "$rpc_pid"
test -x "$pi_root/0.5.0/bin/pi"
kill "$rpc_pid"
(cd "$pi_root/0.6.0" && exec /bin/sleep 120) &
cwd_pid=$!
printf 'import time\ntime.sleep(120)\n' >"$root/0.6.0/bin/worker.py"
ln -s "$root/0.6.0/bin/worker.py" /alias.py
python3 /alias.py &
alias_pid=$!
upgrade 7
kill -0 "$alias_pid"
test -f /alias.py
kill "$alias_pid"
kill -0 "$cwd_pid"
test -x "$pi_root/0.6.0/bin/pi"
kill "$cwd_pid"
if upgrade 8; then exit 1; fi
test ! -e "$root/0.8.0"
test -x "$root/0.7.0/bin/codex"
if upgrade 9; then exit 1; fi
test -x "$root/0.9.0/bin/codex"
test ! -e "$root/0.9.0/.bootstrap-verified"
test -x "$root/0.7.0/bin/codex"
test -x "$pi_root/0.7.0/bin/pi"
test -x "$root/0.0.1/bin/codex"
test -x "$root/0.1.0/bin/codex"
test -x "$root/0.2.0/bin/codex"
echo 'Managed npm retention passed'
FIXTURE
