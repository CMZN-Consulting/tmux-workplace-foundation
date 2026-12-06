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

Open `./terminal` from an ordinary terminal window to start or rejoin Terminal. For a headless start, run `./terminal --detached`. Press Ctrl-b, then d to detach the outer client. To send a tmux prefix to the floor, press Ctrl-b, then b. Stopping the floor closes its attached client and the starter's outer session. The pane runs with the operator's ordinary user permissions.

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

`status` shows `ok      seat/Middle` as before. From Terminal, press Ctrl-b, then b, then n to move to the next window, Side, where Middle now sits alone.

For an example using a named harness, see [Add an anonymous base-model seat](examples/raw-completion.md). It starts from a separate fresh clone.

## The stop

When you are done, stop the workplace and clear its build:

```sh
./workplace down foundation
./workplace unbuild
```

`down` ends the tmux session and its seats. `unbuild` removes `config/BUILD`. 🏢 also keeps a small folder of its own state for the workplace in your user's state folder, and `unbuild` leaves it there.

## What is in this repository

The floor names its configuration file in `config/workplace.json`. The outer Terminal reads its own configuration when it starts. Sites can use the same floor settings. The site source contains the plan. Hostnames, SSH identities and the choice of headquarters belong to the workplace inventory.

| File                                                                     | Purpose                                                                |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| `workplace`                                                              | Fetches and checks the pinned frame, then runs the requested command   |
| `terminal`                                                               | Opens or rejoins the outer Terminal server                             |
| `config/workplace.json`                                                  | Declares the Foundation floor and its language layers                  |
| `config/floors/foundation.tmux.conf`                                     | tmux settings for Foundation                                           |
| `config/terminal/terminal.tmux.conf`                                     | tmux settings for Terminal                                             |
| `config/layers/Structure.typify`                                         | The syntax for offices on floors, rooms and seats                      |
| `config/layers/Host.typify`                                              | The syntax for floors, environment and seat commands                   |
| `config/layers/Agents.typify`                                            | The pinned frame’s seat directory and agent declarations               |
| `config/programs/STRUCTURE.typify`                                       | Home, Main and Shell                                                   |
| `config/programs/OFFICE[home]/ROOM[main]/SEAT[shell]/DIRECTORIES.typify` | Selects the shell’s directory                                          |
| `config/programs/OFFICE[home]/ROOM[main]/SEAT[shell]/run/START.typify`   | Starts Bash                                                            |
| `seats/shell/.keep`                                                      | Keeps the seat’s empty starting directory in Git                       |
| `README.md`                                                              | Setup and customization                                                |
| `.github/workflows/ci.yml`                                               | Tests the site on two tmux versions and runs these examples            |
| `package.json`                                                           | Formatter commands and dependency                                      |
| `bun.lock`                                                               | Pinned formatter dependencies                                          |
| `.gitignore`                                                             | Excludes generated builds, runtime files and downloaded tools          |
| `LICENSE`                                                                | Apache License 2.0                                                     |
| `examples/raw-completion.md`                                             | Adds an optional raw-completion seat beside Shell                      |
| `tests/raw-completion.sh`                                                | Exercises the optional seat in a disposable clone with a dummy harness |
| `scripts/format-site.py`                                                 | Runs the formatter against the assembled site and its tracked files    |
| `tests/format-site.sh`                                                   | Checks formatting and failure handling with a second seat              |

## Formatting

Install Racket and Bun alongside the starter prerequisites. Run `./workplace --help` to fetch the pinned frame and `bun install --frozen-lockfile` for the formatter. Check out Typify v1.0.1 with `git clone --branch v1.0.1 --depth 1 https://github.com/CMZN-Consulting/typify .tools/typify`, or point `FORMATTER_TYPIFY_SOURCE` at an existing checkout of that release. Run `raco make .tools/typify/src/main.rkt` to speed up reader startup when using the default location.

`bun run format:check` checks the tracked site and `bun run format` applies the shared formatter. The pinned frame assembles a temporary copy with its own generated root and the layers selected in `config/workplace.json`. The formatter formats those programs with the release's native printer and checks that every program still has the same meaning in the full site. Add new source files to Git before running either command.
