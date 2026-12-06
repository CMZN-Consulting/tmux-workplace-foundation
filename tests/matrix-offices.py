"""Run the two-office guide with a local Claude stand-in and verify the live pane argv."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
# The last direct-command exports provide an independent oracle for the role vectors.
BASELINES = {
    "brainstorm": ("25a8da27b031f8cef2c6ab924e28b37818d5abdb", 7),
    "simulation": ("2c7e2015f47fb875079cf0482f6d1d08538027cb", 11),
}
STAND_IN = """#!/usr/bin/env python3
import json
import os
from pathlib import Path
import signal
import sys

receipt = Path(__file__).with_name(str(os.getpid()))
data = [sys.argv[1:], str(Path.cwd()), all(os.isatty(fd) for fd in (0, 1, 2))]
pending = receipt.with_suffix(".writing")
pending.write_text(json.dumps(data))
pending.replace(receipt)
signal.pause()
"""


def verify(temp, mirrors):
    site = temp / "site"
    site.mkdir()
    for name in ("config", "seats", "examples"):
        shutil.copytree(
            ROOT / name,
            site / name,
            ignore=shutil.ignore_patterns("BUILD", "PLAN", ".env", "comms"),
        )
    shutil.copy2(ROOT / "workplace", site / "workplace")
    if (ROOT / "frame").exists():
        (site / "frame").symlink_to(ROOT / "frame", target_is_directory=True)
    home, bindir = temp / "home", temp / "bin"
    home.mkdir()
    bindir.mkdir()
    fake = bindir / "claude"
    fake.write_text(STAND_IN)
    fake.chmod(0o755)
    env = {
        "HOME": str(home),
        "XDG_STATE_HOME": str(temp / "state"),
        "PATH": str(bindir) + os.pathsep + os.environ["PATH"],
        "LANG": "C",
        "TERM": "xterm-256color",
        "GIT_TERMINAL_PROMPT": "0",
    }

    def run(*cmd, capture=False):
        return subprocess.run(
            cmd,
            cwd=site,
            env=env,
            text=True,
            check=True,
            stdout=subprocess.PIPE if capture else None,
        ).stdout

    guide = (site / "examples/matrix-offices.md").read_text()
    if mirrors:
        urls = re.findall(r"^git clone (\S+) matrices/\S+$", guide, re.MULTILINE)
        for url, mirror in zip(urls, mirrors, strict=True):
            run(
                "git",
                "config",
                "--global",
                f"url.{mirror.resolve().as_uri()}.insteadOf",
                url,
            )
    blocks = re.findall(r"^```sh\n(.*?)^```$", guide, re.MULTILINE | re.DOTALL)
    if len(blocks) != 2:
        raise ValueError("expected the two install and registration command blocks")
    for block in blocks:
        run("bash", "-eu", "-o", "pipefail", "-c", block)

    expected = {}
    core_tools = 0
    for office, (baseline, count) in BASELINES.items():
        method = site / f"matrices/{office}-matrix"
        notices = site / "config/office-notices" / office
        for name in ("LICENSE.md", "README.md"):
            assert (notices / name).read_bytes() == (method / name).read_bytes()
        starts = sorted((method / "workplace").rglob("START.typify"))
        assert len(starts) == count
        for start in starts:
            original = run(
                "git",
                "-C",
                method,
                "show",
                f"{baseline}:{start.relative_to(method)}",
                capture=True,
            ).strip()
            native, *args = json.loads(original.removeprefix("command : "))
            assert native == "claude"
            role = args[args.index("-n") + 1]
            assert role not in expected
            if office == "simulation" and role.startswith("S Core"):
                assert args[args.index("--tools") + 1] == "Read,Write"
                # Claude's variadic --tools would also consume the final role prompt.
                args.insert(-1, "--")
                core_tools += 1
            expected[role] = (args, str(method))
    assert len(expected) == 18 and core_tools == 6

    run("./workplace", "build")
    for name in ("LICENSE", "NOTICE"):
        assert (site / "config/BUILD" / name).read_bytes() == (
            site / "frame" / name
        ).read_bytes()
    try:
        run("./workplace", "up", "foundation")
        status = run("./workplace", "status", "foundation", capture=True).splitlines()
        assert {
            line.removeprefix("ok      seat/")
            for line in status
            if line.startswith("ok      seat/")
        } == (set(expected) | {"Shell"}), status
        socket = run(
            "jq",
            "-er",
            '.slots[(["socket-path"] | tojson)]',
            "config/BUILD/RUN/foundation/state.json",
            capture=True,
        ).strip()
        panes = run(
            "tmux",
            "-N",
            "-S",
            socket,
            "list-panes",
            "-a",
            "-F",
            "#{pane_title}|#{pane_pid}|#{pane_current_command}",
            capture=True,
        ).splitlines()
        assert len(panes) == 19
        actual = set()
        for pane in panes:
            name, pid, command = pane.split("|")
            assert name not in actual
            actual.add(name)
            if name == "Shell":
                assert command == "bash"
                continue
            receipt = bindir / pid
            for _ in range(100):
                if receipt.is_file():
                    break
                time.sleep(0.1)
            args, directory, tty = json.loads(receipt.read_text())
            assert (args, directory) == expected[name], (name, args, directory)
            assert tty, f"missing terminal on {name}"
        assert actual == set(expected) | {"Shell"}
        print(
            "PASS 19 live panes, 18 native argument vectors and TTYs, six Read,Write cores, one Bash"
        )
    finally:
        run("./workplace", "down", "foundation")


if __name__ == "__main__":
    mirrors = list(map(Path, sys.argv[1:]))
    if len(mirrors) not in (0, 2):
        sys.exit(
            "usage: python3 tests/matrix-offices.py [BRAINSTORM_CHECKOUT SIMULATION_CHECKOUT]"
        )
    with tempfile.TemporaryDirectory() as directory:
        verify(Path(directory), mirrors)
