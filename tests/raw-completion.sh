#!/usr/bin/env bash
# Run the published seat adapter and raw CLI through the documented site.
set -euo pipefail

root=$(git rev-parse --show-toplevel)
harness=$(realpath -e -- "${BASE_MODEL_HARNESS:?Set BASE_MODEL_HARNESS to the harness checkout}")
temp=$(mktemp -d)
site=$temp/foundation
up=0
service=
cleanup() {
  if ((up)); then "$site/workplace" down foundation || true; fi
  if [[ -n $service ]]; then
    kill "$service" 2> /dev/null || true
    wait "$service" 2> /dev/null || true
  fi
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

# Copy the real runtime so the test can remove its adapter without altering the checkout.
export BASE_MODEL_HARNESS="$temp/harness with spaces"
mkdir "$BASE_MODEL_HARNESS"
cp -R -- "$harness"/{bin,src} "$BASE_MODEL_HARNESS/"
python3 "$root/tests/raw-endpoint.py" "$temp/requests" > "$temp/endpoint" &
service=$!
for _ in {1..100}; do
  [[ -s $temp/endpoint ]] && break
  kill -0 "$service"
  sleep 0.1
done
read -r MODEL_ENDPOINT < "$temp/endpoint"
export MODEL_ENDPOINT

sed -n '/^```sh$/,/^```$/{/^```/!p;}' examples/raw-completion.md > "$temp/setup.sh"
bash "$temp/setup.sh"
./workplace plan
adapter=$BASE_MODEL_HARNESS/bin/workplace-adapt-raw
mv -- "$adapter" "$temp/adapter.held"
if ./workplace build > "$temp/refusal" 2>&1; then
  echo 'A build with a missing adapter unexpectedly succeeded.' >&2
  exit 1
fi
grep -F -- "$adapter" "$temp/refusal"
test ! -e config/BUILD/RUN
mv -- "$temp/adapter.held" "$adapter"

./workplace build
up=1
./workplace up foundation
./workplace status foundation | tee "$temp/status"
grep -qxF 'ok      seat/Shell' "$temp/status"
grep -qxF 'ok      seat/Raw' "$temp/status"

socket=$(jq -er '.slots[([ "socket-path" ] | tojson)]' config/BUILD/RUN/foundation/state.json)
pane=$(tmux -N -S "$socket" list-panes -a -F '#{pane_id} #{pane_title}' | awk '$2 == "Raw" {print $1}')
test -n "$pane"
test "$(tmux -N -S "$socket" list-panes -a -F '#{pane_title} #{pane_current_command}' | awk '$1 == "Shell" {print $2}')" = bash
test "$(tmux -N -S "$socket" display-message -p -t "$pane" '#{pane_current_path}')" = "$site/seats/raw"
shows() {
  for _ in {1..100}; do
    tmux -N -S "$socket" capture-pane -pt "$pane" > "$temp/pane"
    if grep -Fq "$1" "$temp/pane"; then return 0; fi
    sleep 0.1
  done
  cat "$temp/pane" >&2
  return 1
}
shows 'Ready. Enter one prompt'
prompt='literal $money ; two words'
tmux -N -S "$socket" send-keys -t "$pane" -l "$prompt"
tmux -N -S "$socket" send-keys -t "$pane" Enter
shows 'loopback response'
shows 'stop: eos'
jq -se --arg prompt "$prompt" '
  . == [["GET","/health",null],["POST","/completion",{
    prompt:$prompt, n_predict:64, cache_prompt:false, stream:false
  }]]' "$temp/requests"
