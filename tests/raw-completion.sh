#!/usr/bin/env bash
# Exercise the documented example in a disposable copy of the site.
set -euo pipefail

root=$(git rev-parse --show-toplevel)
temp=$(mktemp -d)
site=$temp/foundation
up=0
cleanup() {
  if ((up)); then "$site/workplace" down foundation || true; fi
  rm -rf -- "$temp"
}
trap cleanup EXIT
unset TMUX TMUX_PANE
export XDG_STATE_HOME=$temp/state
mkdir -p "$site/config" "$site/seats/shell"
cp -R -- "$root"/config/{workplace.json,layers,programs,floors,terminal} "$site/config/"
cp -R -- "$root"/{workplace,examples} "$site/"
if [[ -d $root/frame ]]; then ln -s -- "$root/frame" "$site/frame"; fi
cd "$site"

# Substitute the runtime and a script whose filename contains spaces. The script
# verifies the actual arguments it received, then answers a line typed in its pane.
mkdir "$temp/bin"
printf '%s\n' '#!/usr/bin/env bash' 'exec bash "$@"' > "$temp/bin/bun"
chmod +x "$temp/bin/bun"
export RAW_COMPLETE_SCRIPT="$temp/test harness.sh" MODEL_ENDPOINT=http://127.0.0.1:8080
cat > "$RAW_COMPLETE_SCRIPT" << 'EOF'
set -eu
[[ $# = 4 && $1 = --endpoint && $2 = http://127.0.0.1:8080 ]]
[[ $3 = --max-tokens && $4 = 64 ]]
echo 'Fixture ready'
while IFS= read -r line; do printf 'Reply [%s]\n' "$line"; done
EOF
sed -n '/^```sh$/,/^```$/{/^```/!p;}' examples/raw-completion.md > "$temp/setup.sh"
PATH="$temp/bin:$PATH" bash "$temp/setup.sh"

./workplace plan
./workplace build
up=1
./workplace up foundation
./workplace status foundation | tee "$temp/status"
grep -qxF 'ok      seat/Shell' "$temp/status"
grep -qxF 'ok      seat/Raw' "$temp/status"
socket=$(jq -er '.slots[([ "socket-path" ] | tojson)]' config/BUILD/RUN/foundation/state.json)
pane=$(tmux -N -S "$socket" list-panes -a -F '#{pane_id} #{pane_title}' | awk '$2 == "Raw" {print $1}')
test -n "$pane"
shows() {
  for _ in {1..50}; do
    tmux -N -S "$socket" capture-pane -pt "$pane" > "$temp/pane"
    if grep -qxF "$1" "$temp/pane"; then return 0; fi
    sleep 0.1
  done
  cat "$temp/pane" >&2
  return 1
}
shows 'Fixture ready'
test "$(tmux -N -S "$socket" display-message -p -t "$pane" '#{pane_current_path}')" = "$site/seats/raw"
tmux -N -S "$socket" send-keys -t "$pane" -l 'synthetic input'
tmux -N -S "$socket" send-keys -t "$pane" Enter
shows 'Reply [synthetic input]'
