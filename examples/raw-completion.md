# Add an anonymous base-model seat

Start from a fresh, stopped Foundation clone. This example adds a Raw seat beside Shell. Raw uses the `local-base` seat adapter distributed with [base-model-harness](https://github.com/CMZN-Consulting/base-model-harness/tree/6ed6007c82cf300b5c4ccbae422e68d3d8882b8f). The same harness also runs independently with `bun run raw-complete`.

Install Python 3 for adapter validation. Make Bun 1.3 or later available on the path from which you start Foundation. Set `BASE_MODEL_HARNESS` to an unpacked harness checkout containing `bin/workplace-adapt-raw` and its sibling `workplace-adapt-raw.json`. Set `MODEL_ENDPOINT` to your llama.cpp server origin, for example `http://127.0.0.1:8080`. The server operator chooses the model. Run the following commands from the Foundation clone.

```sh
(
  set -eu
  : "${BASE_MODEL_HARNESS:?Set BASE_MODEL_HARNESS to the harness checkout}"
  : "${MODEL_ENDPOINT:?Set MODEL_ENDPOINT to the server origin}"
  command -v bun >/dev/null
  adapter=$(realpath -e -- "$BASE_MODEL_HARNESS/bin/workplace-adapt-raw")
  test -x "$adapter"
  test -f "$adapter.json"
  seat='config/programs/OFFICE[home]/ROOM[main]/SEAT[raw]'
  for path in config/programs/KINDS.typify config/programs/HARNESSES.typify "$seat" seats/raw; do
    if test -e "$path"; then echo "Use a fresh clone; $path already exists." >&2; exit 1; fi
  done
  argv=$(jq -cn --arg adapter "$adapter" --arg endpoint "$MODEL_ENDPOINT" \
    '[$adapter, "--workplace-seat-v1", "--endpoint", $endpoint, "--max-tokens", "64"]')
  mkdir -p "$seat/run" seats/raw
  printf '%s\n' 'kind : reader' > config/programs/KINDS.typify
  printf 'local-base : %s\n' "$argv" > config/programs/HARNESSES.typify
  printf '%s\n' 'agent : reader' 'directory : seats/raw' > "$seat/DIRECTORIES.typify"
  printf '%s\n' 'harness : local-base' > "$seat/run/START.typify"
  printf '%s\n' 'seat : Raw = home / main / raw' >> config/programs/STRUCTURE.typify
)
```

Run `./workplace plan`, `./workplace build`, and `./workplace up foundation`. Open `./terminal` and select Raw. The catalog binds the site’s `local-base` selection to the adapter executable and its v1 calling convention. The adapter starts the raw client in the seat's working directory. Shell keeps its direct Bash command.

`./workplace status foundation` reports whether each pane process is running. Inside Raw, the client checks the selected server’s `/health` route. Each nonempty line you enter requests one independent completion. A failed health check is printed in the pane and the next prompt retries the endpoint. Raw takes operator input and provides no automated mail or approval interface.
