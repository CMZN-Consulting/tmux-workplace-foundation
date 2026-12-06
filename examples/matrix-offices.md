# Add the two Matrix offices

Start in a fresh, stopped Foundation clone with the Typify reader on your PATH. Install Python 3 and make the interactive `claude` executable available on the PATH you will use for `./workplace up`. The two offices share the Foundation floor with the operator’s Bash seat. Each seat starts in the method checkout so Claude can find the role’s project skill.

## Install the methods

These revisions use the seat argument syntax introduced in Start v3. This starter uses Start v4 with the same v1 seat adapter ABI. Each exported `run/START.typify` selects `harness : claude` and supplies its native argument vector. [Brainstorm Matrix](https://github.com/CMZN-Consulting/brainstorm-matrix) · [Simulation Matrix](https://github.com/CMZN-Consulting/simulation-matrix)

```sh
mkdir -p matrices
git clone https://github.com/CMZN-Consulting/brainstorm-matrix matrices/brainstorm-matrix
git -C matrices/brainstorm-matrix checkout --quiet --detach 985748b85bc0c24ace15564b06c8eec913b0cdc4
git clone https://github.com/CMZN-Consulting/simulation-matrix matrices/simulation-matrix
git -C matrices/simulation-matrix checkout --quiet --detach 62a6abdfc18fbb56ead4252df37b802c80f25ffc
```

Both methods publish their office exports under the MIT license. The registration block copies each full license and the method’s original README, including its credits, to `config/office-notices/`. Include the corresponding notices when redistributing an office independently. These documents sit beside the parsed configuration. A build also includes the frame’s Apache license and attribution notice in `config/BUILD/`. [Brainstorm credits](https://github.com/CMZN-Consulting/brainstorm-matrix/blob/985748b85bc0c24ace15564b06c8eec913b0cdc4/README.md#credit) · [Simulation license](https://github.com/CMZN-Consulting/simulation-matrix/blob/62a6abdfc18fbb56ead4252df37b802c80f25ffc/LICENSE.md)

## Register the adapter and the offices

Run this block once. It copies each reviewed export into the site and binds its v1 seat adapter ABI to the Claude adapter’s absolute path in this clone. Each office supplies its own seat arguments. Simulation’s six reader seats pass `--tools Read,Write --` before their role prompt so Claude receives exactly two tool names. If you move the clone, repeat the path lookup and update the catalog entry before building.

```sh
(
  set -eu
  ./workplace help > /dev/null
  command -v claude > /dev/null
  adapter=$(realpath -e -- frame/adapters/claude/bin/workplace-adapt-claude)
  test -x "$adapter"
  test -f "$adapter.json"
  for path in config/programs/KINDS.typify config/programs/HARNESSES.typify config/offices config/office-notices; do
    if test -e "$path"; then echo "Use a fresh site. Found $path." >&2; exit 1; fi
  done
  jq -e '(.offices // []) == []' config/workplace.json > /dev/null
  mkdir config/offices config/office-notices
  for office in brainstorm simulation; do
    method="matrices/$office-matrix"
    cp -R "$method/workplace" "config/offices/$office"
    mkdir "config/office-notices/$office"
    cp "$method/LICENSE.md" "$method/README.md" "config/office-notices/$office/"
  done
  printf '%s\n' 'kind : claude' > config/programs/KINDS.typify
  jq -nr --arg adapter "$adapter" '"claude : " + ([$adapter, "--workplace-seat-v1"] | tojson)' \
    > config/programs/HARNESSES.typify
  jq '.offices = [
    {"source":"offices/brainstorm","floor":"foundation"},
    {"source":"offices/simulation","floor":"foundation"}
  ]' config/workplace.json > config/workplace.json.new
  mv config/workplace.json.new config/workplace.json
  ./workplace plan
)
```

## Start the floor

Inspect the planned seats in `config/PLAN/`. Run `./workplace build`, then `./workplace up foundation` when you want to open 18 Claude sessions. Run `./workplace status foundation` to see Shell, seven Brainstorm seats and eleven Simulation seats. Attach with `./terminal`. End the sessions with `./workplace down foundation`.

The adapter launches native Claude in the pane. Claude handles its own sign-in and approval prompts. Foundation’s default floor gives processes the operator’s ordinary file access. A running pane confirms a running process. Check sign-in and project trust in Claude before starting a round. A site using API-key billing can configure a seat view and the Runtime layer, declare `auth : claude-api`, and supply the key privately. [Runtime settings](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/homes-runtime.md)

To run rounds by mail, configure the site’s mailboxes, reach, shared records and any required publish hook according to each method. The Claude adapter leaves inbox pointers to the operator. [Brainstorm transport](https://github.com/CMZN-Consulting/brainstorm-matrix/blob/main/docs/workplace-transport.md) · [Simulation mail integration](https://github.com/CMZN-Consulting/simulation-matrix#mail-integration)
