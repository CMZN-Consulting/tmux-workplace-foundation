# Add an anonymous base-model seat

Start with a fresh, stopped Foundation clone. This example adds a second seat called Raw beside Shell. Raw uses Bun and the raw-completion program in [base-model-harness](https://github.com/CMZN-Consulting/base-model-harness). Start your own llama.cpp server and choose its model before opening the seat.

From the Foundation clone, set `RAW_COMPLETE_SCRIPT` to the path of `src/runner/raw-complete.ts` in your harness checkout. Set `MODEL_ENDPOINT` to the llama.cpp server origin, for example `http://127.0.0.1:8080`. Then run:

```sh
(
  set -eu
  : "${RAW_COMPLETE_SCRIPT:?Set RAW_COMPLETE_SCRIPT to the harness entrypoint}"
  : "${MODEL_ENDPOINT:?Set MODEL_ENDPOINT to the server origin}"
  runtime=$(realpath -e -- "$(command -v bun)")
  script=$(realpath -e -- "$RAW_COMPLETE_SCRIPT")
  test -x "$runtime"
  test -f "$script"
  seat='config/programs/OFFICE[home]/ROOM[main]/SEAT[raw]'
  for path in config/programs/KINDS.typify config/programs/HARNESSES.typify "$seat" seats/raw; do
    if test -e "$path"; then echo "Use a fresh clone; $path already exists." >&2; exit 1; fi
  done
  argv=$(jq -cn --arg runtime "$runtime" --arg script "$script" --arg endpoint "$MODEL_ENDPOINT" \
    '[$runtime, $script, "--endpoint", $endpoint, "--max-tokens", "64"]')
  mkdir -p "$seat/run" seats/raw
  printf '%s\n' 'kind : reader' > config/programs/KINDS.typify
  printf 'local-base : %s\n' "$argv" > config/programs/HARNESSES.typify
  printf '%s\n' 'agent : reader' 'directory : seats/raw' > "$seat/DIRECTORIES.typify"
  printf '%s\n' 'harness : local-base' > "$seat/run/START.typify"
  printf '%s\n' 'seat : Raw = home / main / raw' >> config/programs/STRUCTURE.typify
)
```

Run `./workplace plan`, `./workplace build`, and `./workplace up foundation`. Open `./terminal` and select Raw. The site assigns the `reader` kind to this seat. The `local-base` selection tells the frame to launch the exact argument vector from `HARNESSES.typify`. Absolute executable and script paths work from the seat's own working directory, including paths with spaces. Edit the numeric argument to set a different generation limit.

`./workplace status foundation` reports whether the pane process is running. Inside Raw, the client checks the selected server's `/health` route and displays its result. It requests a completion only after you enter a prompt. Each line is a separate raw completion with no conversation history. If the endpoint is unavailable, the client reports it in the pane and rechecks on the next prompt. Shell still opens Bash.
