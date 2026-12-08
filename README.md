# Tmux Workplace Foundation

This starter has two tmux servers. Terminal is the operator’s outer server. Its window connects to the Foundation floor server, where the Home office has one room, Main, and one seat, Shell. Shell runs Bash in `seats/shell`. You can detach and return to the same shell. Both servers use private sockets belonging to the clone. [Tmux Workplace](https://github.com/CMZN-Consulting/tmux-workplace) reads and builds the site plan.

## The start

The download below is for Linux on x86_64. You need bash 5.2, jq 1.7, tmux 3.5a or later, git, curl, tar and the usual system programs (`setpriv`, `env`, `mkdir`, `cp`, `rm`, `sha256sum`, `stat`). `bash --version`, `jq --version` and `tmux -V` show which versions you have. Copy the workplace and enter it:

```sh
git clone https://github.com/CMZN-Consulting/tmux-workplace-foundation my-workplace
cd my-workplace
```

The frame reads the text files with a program called the Typify reader. These commands download its release 1.0.0 into the folder `reader`, check that the download is exactly the published file, unpack it, and put it on your `PATH` for this terminal. The last command prints a line that begins with `1.0.0`:

```sh
mkdir reader
curl -fL -o reader/typify.tar.gz https://github.com/CMZN-Consulting/typify/releases/download/v1.0.0/typify-linux-x86_64.tar.gz
echo '88b1e82b0f560a5d237fb1433b502190bbcde04b867cf1544e2727a3189dc32a  reader/typify.tar.gz' | sha256sum --check --strict
tar -xpzf reader/typify.tar.gz -C reader
export PATH="$PWD/reader/typify/bin:$PATH"
typify --version
```

Now plan the workplace, build it, start it and ask how it is:

```sh
./workplace plan
./workplace build
./workplace up foundation
./workplace status foundation
```

- `plan` reads the files under `config` and writes what it found to `config/PLAN`. The first time, `./workplace` also fetches the frame into the folder `frame`, at the pinned version.
- `build` checks the plan and writes what `up` needs to `config/BUILD`.
- `up foundation` starts the Foundation floor with its office, room and shell.
- `status foundation` shows `ok      session/home` and `ok      seat/Shell`.

Open `./terminal` from an ordinary terminal window to start or rejoin Terminal. For a headless start, run `./terminal --detached`. Press Ctrl-b, then d to detach the outer client. To send a command to the Foundation floor, hold Ctrl and tap b twice, then release Ctrl and press the command key. For example, o selects the next pane when a room has two seats. Stopping the floor closes its attached client and the starter's outer session. The pane runs with the operator's ordinary user permissions.

## Site settings and mail history

The site root in this starter is `config/`, the directory containing `workplace.json`. Shell works with no credentials or settings file. To set private defaults, create `config/.env` with `(umask 077 && touch config/.env) && chmod 600 config/.env`. Enter one literal `NAME=value` per line. Git ignores this file.

On a site with mail enabled, the frame starts and stops the carrier with the floor. A fresh build creates the archive at `config/comms/`, beside `config/BUILD/`. Rebuilding preserves mail history. To choose another directory, set `WORKPLACE_COMMS_DIR=team-mail` in `config/.env` **before the first mail-enabled build** and add `/config/team-mail/` to your own `.gitignore`. Existing workplaces keep their registered archive. To back up a running site's delivery state, stop the floors and follow the frame’s instructions for saving the archive, state directory and any physical client mailboxes. [Mail storage and backup](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/comms.md)

For a seat configured to use a provider API key, its `RUNTIME.typify` declares `auth : claude-api`, `auth : codex-api`, or `auth : agy-api`. These declarations request `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `GEMINI_API_KEY`, respectively. Enable the frame’s Runtime layer and configure the seat’s view before using these declarations. Supply the selected value through the private site defaults or a narrower runtime setting. Seats using their existing CLI sign-in can keep that mode. The starter’s shell runs with the operator’s file permissions, so use an enforced floor when seats need filesystem isolation. [Runtime settings](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/homes-runtime.md)

## Three examples

Run the examples in order, each after the one before, in the folder `my-workplace` and in the terminal where you ran the start, after leaving tmux. To see a result, open `./terminal` again.

Each example changes a few files and then runs the same commands. `plan` comes first: if it prints an error, stop there, fix the file and run `plan` again, and the workplace keeps running as it was. Then `down` and `unbuild` stop the workplace and clear the old build, and `build`, `up` and `status` start it again.

### A second seat

A seat takes two files and one line. The first file names the seat's folder and holds the line `agent : none`, which says that no kind of agent works in the seat: a kind, declared in a file of its own, would describe a program that works there by itself and what it may see. The second file names the seat's command. The line adds the seat to the room. Here a second seat, Middle, joins the room Main and gets its own folder, which `.keep` holds in git if you commit it:

```sh
mkdir -p seats/middle 'config/programs/OFFICE[home]/ROOM[main]/SEAT[middle]/run'
touch seats/middle/.keep
printf '%s\n' 'agent : none' 'directory : seats/middle' > 'config/programs/OFFICE[home]/ROOM[main]/SEAT[middle]/DIRECTORIES.typify'
printf '%s\n' 'command : ["bash"]' > 'config/programs/OFFICE[home]/ROOM[main]/SEAT[middle]/run/START.typify'
printf '%s\n' 'seat : Middle = home / main / middle' >> config/programs/STRUCTURE.typify
./workplace plan
./workplace down foundation
./workplace unbuild
./workplace build
./workplace up foundation
./workplace status foundation
```

`status` now also shows `ok      seat/Middle`, and the room is split in two.

### Another command for a seat

A seat runs the command in its `run/START.typify`. Here Shell runs `top`, which lists the machine's busiest programs, in place of a shell:

```sh
printf '%s\n' 'command : ["top"]' > 'config/programs/OFFICE[home]/ROOM[main]/SEAT[shell]/run/START.typify'
./workplace plan
./workplace down foundation
./workplace unbuild
./workplace build
./workplace up foundation
./workplace status foundation
```

`status` still shows `ok      seat/Shell`, and that seat now shows `top`. When a seat's program ends, for example when you press q in `top`, the seat keeps its pane, `status` shows it as `gone` instead of `ok`, and `./workplace restart foundation Shell` starts it again.

### A second room

A room is one more line in `config/programs/STRUCTURE.typify`. Here a room Side joins the office, Middle's line names Side in place of Main, and Middle's folder of programs under `config/programs` moves to the new room's folder; its working folder `seats/middle` stays where it is. tmux shows the new room as a second window, which the bar at the bottom lists beside Main:

```sh
mkdir -p 'config/programs/OFFICE[home]/ROOM[side]'
mv 'config/programs/OFFICE[home]/ROOM[main]/SEAT[middle]' 'config/programs/OFFICE[home]/ROOM[side]/'
printf '%s\n' \
  'office : home = Home : foundation' \
  'room : home / main = Main : even-horizontal' \
  'room : home / side = Side : even-horizontal' \
  'seat : Shell = home / main / shell' \
  'seat : Middle = home / side / middle' \
  > config/programs/STRUCTURE.typify
./workplace plan
./workplace down foundation
./workplace unbuild
./workplace build
./workplace up foundation
./workplace status foundation
```

`status` shows `ok      seat/Middle` as before. From Terminal, hold Ctrl and tap b twice, then release Ctrl and press n. This moves to the next window, Side, where Middle now sits alone.

For a seat that launches a raw model harness through its dedicated adapter, see [Add an anonymous base-model seat](examples/raw-completion.md). It starts from a separate fresh clone.

For native Claude, Codex or Antigravity CLI seats, the Start v4 declaration accepts `harness : claude`, `harness : codex` or `harness : agy`. Declare a named agent kind in `config/programs/KINDS.typify` (for example `kind : claude`) and select it in the seat’s `DIRECTORIES.typify` (for example `agent : claude`, instead of `agent : none`), then bind the selector in `config/programs/HARNESSES.typify` to the corresponding `frame/adapters/NAME/bin/workplace-adapt-NAME` absolute path and the `--workplace-seat-v1` argument (adapter checks require Python 3 on the host). Each adapter launches its installed CLI on the seat’s terminal. Shell’s direct Bash startup remains the default. [Seat adapter guide](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/handbook/Write-a-seat-adapter.md)

## Adding a published office

Brainstorm Matrix and Simulation Matrix each publish a `workplace/` export alongside their standalone method. Both can run on Foundation with one site binding for the packaged Claude adapter. The example installs both offices beside Shell and keeps each role’s model, effort, tools and startup prompt. [Add the two Matrix offices](examples/matrix-offices.md) · [Frame office manifest](https://github.com/CMZN-Consulting/tmux-workplace/blob/main/docs/offices.md)

For the earlier Matrix exports that launch Claude directly, use the matching [Foundation revision and guide](https://github.com/CMZN-Consulting/tmux-workplace-foundation/tree/6c78b09ccc220ef37802a91de51b53f194c31c80).

## The stop

When you are done, stop the workplace and clear its build:

```sh
./workplace down foundation
./workplace unbuild
```

`down` ends the tmux session and its seats. `unbuild` removes `config/BUILD`. Tmux Workplace also keeps a small folder of its own state for the workplace in your user's state folder, and `unbuild` leaves it there.

## What is in this repository

The floor names its configuration file in `config/workplace.json`. The outer Terminal reads its own configuration when it starts. Sites can use the same floor settings. The site source contains the plan. Hostnames, SSH identities and the choice of headquarters belong to the workplace inventory.

| File                                                                     | Purpose                                                                  |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| `workplace`                                                              | Fetches and checks the pinned frame, then runs the requested command     |
| `terminal`                                                               | Opens or rejoins the outer Terminal server                               |
| `config/workplace.json`                                                  | Declares the Foundation floor and its language layers                    |
| `config/floors/foundation.tmux.conf`                                     | tmux settings for Foundation                                             |
| `config/terminal/terminal.tmux.conf`                                     | tmux settings for Terminal                                               |
| `config/layers/Structure.typify`                                         | The syntax for offices on floors, rooms and seats                        |
| `config/layers/Host.typify`                                              | The syntax for floors, environment and seat commands                     |
| `config/layers/Agents.typify`                                            | The pinned frame’s seat directory and agent declarations                 |
| `config/programs/STRUCTURE.typify`                                       | Home, Main and Shell                                                     |
| `config/programs/OFFICE[home]/ROOM[main]/SEAT[shell]/DIRECTORIES.typify` | Selects the shell’s directory                                            |
| `config/programs/OFFICE[home]/ROOM[main]/SEAT[shell]/run/START.typify`   | Starts Bash                                                              |
| `seats/shell/.keep`                                                      | Keeps the seat’s empty starting directory in Git                         |
| `README.md`                                                              | Setup and customization                                                  |
| `.github/workflows/ci.yml`                                               | Tests the site on two tmux versions and runs these examples              |
| `package.json`                                                           | Formatter commands and dependency                                        |
| `bun.lock`                                                               | Pinned formatter dependencies                                            |
| `.gitignore`                                                             | Excludes generated builds, runtime files and downloaded tools            |
| `LICENSE`                                                                | Apache License 2.0                                                       |
| `NOTICE`                                                                 | Attribution notice                                                       |
| `examples/matrix-offices.md`                                             | Adds two Matrix offices with one shared Claude adapter                   |
| `examples/raw-completion.md`                                             | Adds an optional raw-completion seat beside Shell                        |
| `tests/matrix-offices.py`                                                | Starts both office exports and checks every native role argument in tmux |
| `tests/raw-completion.sh`                                                | Exercises the raw adapter, harness and shell in a disposable workplace   |
| `tests/raw-endpoint.py`                                                  | Serves and records the loopback HTTP calls for the raw seat test         |
| `scripts/format-site.py`                                                 | Runs the formatter against the assembled site and its tracked files      |
| `tests/format-site.sh`                                                   | Checks formatting and failure handling with a second seat                |

## Formatting

Install Python 3.10 or later, Racket and Bun alongside the starter prerequisites. Run `./workplace --help` to fetch the pinned frame and `bun install --frozen-lockfile` for the formatter. Check out Typify v1.0.1 with `git clone --branch v1.0.1 --depth 1 https://github.com/CMZN-Consulting/typify .tools/typify`, or point `FORMATTER_TYPIFY_SOURCE` at an existing checkout of that release. Run `raco make .tools/typify/src/main.rkt` to speed up reader startup when using the default location.

`bun run format:check` checks the tracked site and `bun run format` applies the shared formatter. The pinned frame assembles a temporary copy with its own generated root and the layers selected in `config/workplace.json`. The formatter formats those programs with the release's native printer and checks that every program still has the same meaning in the full site. Add new source files to Git before running either command.

## License

Tmux Workplace Foundation is distributed under the Apache License, Version 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
