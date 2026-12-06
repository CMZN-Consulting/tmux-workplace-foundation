#!/usr/bin/env python3
"""Run the shared formatter with the same declaration order and program paths as the site."""

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path("config")
HEADER = b"#lang typify\n"


# Typify 1.0.1 checks an individual program without its enclosing programs. The
# tree command below validates those dependencies. Call the same native printer
# as `typify fmt` after the shared formatter has taken its byte snapshot.
NATIVE_PROGRAM = """(begin
  (define args (vector->list (current-command-line-arguments)))
  (define source (car args))
  (define (native module function) (dynamic-require (build-path source module) function))
  (define languages ((native "language.rkt" 'read-declarations) (file->string (cadr args))))
  (define prefix ((native "language.rkt" 'language-comment) (hash-ref languages (caddr args))))
  (when (regexp-match? #rx"[ \t]" prefix) (error 'fmt "comment prefix contains a blank"))
  (void (write-bytes ((native "fmt.rkt" 'canonical-bytes) (file->bytes (cadddr args)) prefix))))"""


def site_reader(arguments, site):
    modules = Path(os.environ["FORMATTER_TYPIFY_SOURCE"]) / "src"
    if arguments[:2] == ["fmt", "--"] and len(arguments) == 5:
        declarations, language, program = arguments[2:]
        for name in (declarations, program):
            path = Path(name)
            if path.read_bytes() != (site / path).read_bytes():
                raise ValueError(
                    f"{path}: formatter snapshot differs from the checked tree"
                )
        command = [
            "racket",
            "-l",
            "racket/base",
            "-l",
            "racket/file",
            "-e",
            NATIVE_PROGRAM,
            "--",
            str(modules),
            declarations,
            language,
            program,
        ]
    else:
        command = ["racket", str(modules / "main.rkt"), *arguments]
    os.execvp(command[0], command)


def run(args, cwd, **options):
    return subprocess.run(args, cwd=cwd, check=True, **options)


def scratch_env():
    # Hook-local Git variables describe the caller's repository, never a scratch checkout.
    return {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    } | {
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
    }


def stage(directory, paths=(".",)):
    env = scratch_env()
    run(["git", "init", "--quiet", "--template=", "."], directory, env=env)
    run(
        [
            "git",
            "-c",
            "core.autocrlf=false",
            "--literal-pathspecs",
            "add",
            "--force",
            "--all",
            "--",
            *paths,
        ],
        directory,
        env=env,
    )


def apply_formatter(formatter, cwd, options=()):
    environment = scratch_env() | {
        "FORMATTER_TYPIFY": str(Path(__file__).resolve()),
        "FOUNDATION_FORMAT_INPUT": str(cwd),
    }
    result = subprocess.run(
        [formatter, "write", *options],
        cwd=cwd,
        stdout=subprocess.PIPE,
        text=True,
        env=environment,
    )
    if result.returncode:
        print(result.stdout, end="", file=sys.stderr)
        raise ValueError(f"shared formatter exited with {result.returncode}")


def checked_tree(reader, declarations, site):
    discovery = subprocess.run(
        [*reader, "tree", declarations, ".", "--json"], cwd=site, stdout=subprocess.PIPE
    )
    if discovery.returncode not in (0, 1):
        raise ValueError(f"Typify tree exited with {discovery.returncode}")
    tree = json.loads(discovery.stdout)
    for issue in tree["diagnostics"]:
        if issue["severity"] == "error":
            raise ValueError(f"{issue['file']}: {issue['message']}")
    # Reader origins contain source line numbers, which can move when blank lines collapse.
    return [
        {key: value for key, value in item.items() if key != "origins"}
        for item in tree["programs"]
    ]


def site_outputs(site, formatter, reader, layers, programs, fragments, originals):
    # The reader formats each nonblank line in place and compresses blank runs. Record the
    # layer bounds in nonblank lines so a rewritten assembled file can be split back safely.
    spans = []
    for layer in layers:
        lines = originals[layer].splitlines()
        body = lines[1:]
        spans.append(
            (
                sum(bool(line.strip()) for line in body),
                bool(body and not body[0].strip()),
            )
        )
    declarations = "LanguageDeclarations.typify"
    (site.parent / declarations).rename(site / declarations)
    stage(site, [declarations, *(str(path.relative_to(CONFIG)) for path in programs)])
    expected = checked_tree(reader, declarations, site)
    bindings = {
        r["path"]: r["language"]
        for r in expected
        if r["status"] in ("present", "guarded")
    }
    options = []
    for p in programs:
        rel = str(p.relative_to(CONFIG))
        if rel not in bindings:
            raise ValueError(
                f"{p}: no matching program language in the selected layers"
            )
        options.extend(["--typify-program", declarations, bindings[rel], rel])
    apply_formatter(formatter, site, options)
    if checked_tree(reader, declarations, site) != expected:
        raise ValueError("formatting changed the meanings of programs in the site")
    lines = (site / declarations).read_bytes().splitlines(keepends=True)
    if not lines or lines.pop(0) != HEADER:
        raise ValueError("formatted declarations lost their header")
    solid = [i for i, line in enumerate(lines) if line.strip()]
    if sum(count for count, _ in spans) != len(solid):
        raise ValueError("formatted declarations changed the number of statements")
    outputs = {}
    start = 0
    for layer, (count, leading_gap) in zip(layers, spans, strict=True):
        if count:
            body = b"".join(lines[solid[start] : solid[start + count - 1] + 1])
            outputs[layer] = HEADER + (b"\n" if leading_gap else b"") + body
        else:
            outputs[layer] = HEADER
        start += count
    for assembled, source in programs.items():
        data = (site / assembled.relative_to(CONFIG)).read_bytes()
        if fragments and assembled == CONFIG / "programs/STRUCTURE.typify":
            # The frame appends each export in order and gives its first line a floor.
            # Write each piece to its own source. A second build must mount it just once.
            lines = data.splitlines(keepends=True)
            for fragment, floor in reversed(fragments):
                count = len(originals[fragment].splitlines())
                block = lines[-count:]
                del lines[-count:]
                mount = f" : {floor}\n".encode()
                if len(block) != count or not block[0].endswith(mount):
                    raise ValueError(f"{fragment}: cannot recover its mounted office")
                block[0] = block[0].removesuffix(mount) + b"\n"
                outputs[fragment] = b"".join(block)
            data = b"".join(lines)
        if source is not None:
            outputs[source] = data
    return outputs


def format_tree(mode):
    checkout = Path(
        os.environ.get("FORMATTER_TYPIFY_SOURCE", ROOT / ".tools/typify")
    ).resolve()
    modules = checkout / "src"
    if not (modules / "fmt.rkt").is_file():
        raise ValueError(
            "set FORMATTER_TYPIFY_SOURCE to a Typify 1.0.1 source checkout"
        )
    os.environ["FORMATTER_TYPIFY_SOURCE"] = str(checkout)
    reader = ["racket", str(modules / "main.rkt")]
    version = run(
        [*reader, "--version"], ROOT, capture_output=True, text=True
    ).stdout.strip()
    if (
        version
        != "1.0.1 sha256:a2882c2c2c436752117e33e1708ce6677f3ef5441e2601d4aa8f9d8109fc3436"
    ):
        raise ValueError(f"expected the Typify 1.0.1 release sources, got {version}")
    formatter = ROOT / "node_modules/.bin/formatter"
    tracked = run(
        ["git", "ls-files", "--stage", "-z"], ROOT, stdout=subprocess.PIPE
    ).stdout
    with tempfile.TemporaryDirectory(prefix="foundation-format-") as tmp:
        general = Path(tmp) / "repo"
        assembled = Path(tmp) / "assembled"
        general.mkdir()
        assembled.mkdir()
        originals = {}
        for entry in tracked.rstrip(b"\0").split(b"\0"):
            info, raw = entry.split(b"\t", 1)
            git_mode, _, index_stage = info.split()
            p = Path(os.fsdecode(raw))
            source = ROOT / p
            if index_stage != b"0" or source.parent.resolve() != source.parent:
                raise ValueError(f"{p}: unresolved index entry or linked parent")
            target = general / p
            if git_mode == b"160000":
                continue  # gitlink contents belong to the nested repository
            if git_mode == b"120000" and source.is_symlink():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(os.readlink(source))
                continue
            if not stat.S_ISREG(source.lstat().st_mode):
                raise ValueError(f"{p}: expected a tracked regular file")
            originals[p] = source.read_bytes()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(originals[p])
            shutil.copymode(source, target)
        if CONFIG / "workplace.json" not in originals:
            raise ValueError("config/workplace.json must be a tracked regular file")
        manifest = json.loads(originals[CONFIG / "workplace.json"])
        layers = [CONFIG / p for p in manifest["layers"]]
        if len(set(layers)) != len(layers) or any(p not in originals for p in layers):
            raise ValueError(
                "each selected layer must name a unique tracked regular file"
            )
        programs = {
            p: p
            for p in originals
            if p.is_relative_to(CONFIG / "programs")
            and p.suffix == ".typify"
            and p not in layers
        }

        frame = ROOT / "frame/bin/workplace"
        if not frame.is_file():
            raise ValueError("run ./workplace --help to install the pinned frame")
        run(
            [ROOT / "workplace", "--help"],
            ROOT,
            env=scratch_env(),
            stdout=subprocess.DEVNULL,
        )
        assemble = 'source "$1"; root="$2"; clone="$root/config"; assemble "$3"'
        run(
            ["bash", "-ec", assemble, "format-site", frame, general, assembled],
            general,
            env=scratch_env(),
        )
        # assemble() validated the manifest and the complete tracked export packages.
        fragments = []
        for office in manifest.get("offices", []):
            root = CONFIG / office["source"]
            fragment = root / "STRUCTURE.typify"
            fragments.append((fragment, office["floor"]))
            for source in originals:
                if source != fragment and source.is_relative_to(root):
                    programs[CONFIG / "programs" / source.relative_to(root)] = source
        if fragments:
            programs.setdefault(CONFIG / "programs/STRUCTURE.typify", None)
        outputs = site_outputs(
            assembled / "tree",
            formatter,
            reader,
            layers,
            programs,
            fragments,
            originals,
        )
        for path in outputs:
            (general / path).unlink()
        stage(general)
        apply_formatter(formatter, general)
        changes = {}
        for p, original in originals.items():
            formatted = outputs[p] if p in outputs else (general / p).read_bytes()
            if formatted != original:
                changes[p] = formatted
        print(
            f"{len(changes)} file(s) need formatting"
            if mode == "check"
            else f"{len(changes)} file(s) to format"
        )
        for path in changes:
            print(path)
        if mode == "check":
            return int(bool(changes))
        for p, original in originals.items():
            dest = ROOT / p
            info = dest.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or dest.parent.resolve() != dest.parent
                or (p in changes and info.st_nlink != 1)
                or dest.read_bytes() != original
            ):
                raise ValueError(f"{p}: input changed or linked before publication")
        for p, formatted in changes.items():
            dest = ROOT / p
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as handle:
                temp = Path(handle.name)
                try:
                    handle.write(formatted)
                    handle.flush()
                    shutil.copymode(dest, temp)
                    os.replace(temp, dest)
                finally:
                    temp.unlink(missing_ok=True)
        return 0


if __name__ == "__main__":
    if "FOUNDATION_FORMAT_INPUT" in os.environ:
        site_reader(sys.argv[1:], Path(os.environ["FOUNDATION_FORMAT_INPUT"]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "write"])
    try:
        sys.exit(format_tree(parser.parse_args().mode))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"format-site: {error}", file=sys.stderr)
        sys.exit(2)
