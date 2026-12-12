# SPDX-License-Identifier: Apache-2.0
"""Run the lesson notebooks and keep their outputs honest.

    python tools/lessons.py refresh day-02/*.ipynb   # run in place: real outputs, a new "Tested on" line
    python tools/lessons.py check                    # run every lesson, fail if an output differs from the file

`check` is what CI runs against the latest krishiv on PyPI. Every code cell must run, and every output it prints
must equal the output stored in the notebook, so a krishiv release that changes what a lesson shows is flagged
before a reader sees it. Temporary folders (`<tmp>`) and generated file ids (`<uuid>`) are masked on both sides
before the comparison, so a cell that prints them is still compared. Cells tagged `varies` (the version print, timings, analyzed plans)
are run but not compared. A cell that fails on purpose carries the `raises-exception` tag; for it the error type
and message are compared, so a release where it stops failing is flagged too.

When `check` flags a lesson, read the difference, fix the lesson text if the new output needs it, then `refresh`
that notebook and commit both.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import glob
import os
import platform
import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

ROOT = Path(__file__).resolve().parent.parent
ANSI = re.compile(r"\x1b\[[0-9;]*m")
TESTED_ON_TAG = "tested-on"
VARIES_TAG = "varies"
TESTED_ON = re.compile(r"Tested on krishiv (\S+?),")
# What differs run to run in an otherwise stable output: a `tempfile.mkdtemp` folder (any parent, so a run with
# TMPDIR set compares with one without) and a generated file id such as the UUID in a Parquet part-file name.
VARIABLE = (
    (re.compile(r"(?:/[\w.-]+)*/tmp[a-z0-9_]{8}(?![\w])"), "<tmp>"),
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"), "<uuid>"),
)


def krishiv_version() -> str:
    import krishiv

    return krishiv.__version__


def rel(path: Path) -> str:
    """The path as shown in reports: relative to the repository when it is inside it."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def lesson_paths(args: list[str]) -> list[Path]:
    if args:
        return [Path(a).resolve() for a in args]
    return [Path(p) for p in sorted(glob.glob(str(ROOT / "day-*" / "*.ipynb")))]


def execute(path: Path) -> nbformat.NotebookNode:
    """Run every cell in a fresh kernel, from the notebook's own folder (lessons read ../data/)."""
    nb = nbformat.read(path, as_version=4)
    client = NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(path.parent)}})
    client.execute()
    return nb


def tags(cell: nbformat.NotebookNode) -> list[str]:
    return list(cell.get("metadata", {}).get("tags", []))


def merged(outputs: list) -> list:
    """The outputs with consecutive chunks of one stream joined: the kernel may split a print anywhere, run to run."""
    out: list = []
    for o in outputs:
        if o["output_type"] == "stream" and out and out[-1]["output_type"] == "stream" and out[-1]["name"] == o["name"]:
            out[-1] = nbformat.v4.new_output("stream", name=o["name"], text=out[-1]["text"] + o["text"])
        else:
            out.append(o)
    return out


def shown(cell: nbformat.NotebookNode) -> str:
    """What a reader sees under a code cell, as plain text."""
    parts = []
    for out in merged(cell.get("outputs", [])):
        kind = out["output_type"]
        if kind == "stream":
            parts.append(f"[{out['name']}]\n{out['text']}")
        elif kind in ("execute_result", "display_data"):
            parts.append(out.get("data", {}).get("text/plain", ""))
        elif kind == "error":
            parts.append(f"[error] {out['ename']}: {out['evalue']}")
    text = ANSI.sub("", "\n".join(parts)).rstrip()
    for pattern, mask in VARIABLE:
        text = pattern.sub(mask, text)
    return text


def tidy(nb: nbformat.NotebookNode) -> None:
    """Drop per-run timing metadata and keep an error to its last line, as a reader needs it."""
    for cell in nb.cells:
        cell.get("metadata", {}).pop("execution", None)
        if "outputs" in cell:
            cell["outputs"] = merged(cell["outputs"])
        for out in cell.get("outputs", []):
            if out["output_type"] == "error":
                out["traceback"] = [f"\x1b[31m{out['ename']}\x1b[39m: {out['evalue']}"]


def tested_on_line(version: str) -> str:
    today = dt.datetime.now(dt.UTC).date().isoformat()
    python = ".".join(platform.python_version_tuple()[:2])
    return f"*Tested on krishiv {version}, from PyPI, with Python {python} on {today}. Every output below is from that run.*"


def refresh(paths: list[Path]) -> int:
    version = krishiv_version()
    for path in paths:
        nb = execute(path)
        tidy(nb)
        marked = [c for c in nb.cells if TESTED_ON_TAG in tags(c)]
        if len(marked) != 1:
            print(
                f"{rel(path)}: needs exactly one markdown cell tagged {TESTED_ON_TAG!r}", file=sys.stderr
            )
            return 1
        marked[0].source = tested_on_line(version)
        nbformat.write(nb, path)
        print(f"refreshed {rel(path)} on krishiv {version}")
    return 0


def compare(path: Path, version: str) -> tuple[list[str], list[str]]:
    """Return (problems, notes) for one lesson."""
    name = rel(path)
    stored = nbformat.read(path, as_version=4)
    problems: list[str] = []
    notes: list[str] = []
    marked = [c for c in stored.cells if TESTED_ON_TAG in tags(c)]
    if len(marked) != 1:
        problems.append(f"{name}: needs exactly one markdown cell tagged {TESTED_ON_TAG!r}")
    else:
        m = TESTED_ON.search(marked[0].source)
        if not m:
            problems.append(f"{name}: the {TESTED_ON_TAG!r} cell has no 'Tested on krishiv X,' line")
        elif m.group(1) != version:
            notes.append(f"{name}: tested on krishiv {m.group(1)}, latest is {version}; outputs compared below")
    try:
        ran = execute(path)
    except CellExecutionError as err:
        problems.append(f"{name}: a cell failed on krishiv {version}:\n{ANSI.sub('', str(err))[-2000:]}")
        return problems, notes
    code = [(i, c) for i, c in enumerate(stored.cells) if c.cell_type == "code"]
    for i, before in code:
        if VARIES_TAG in tags(before):
            continue
        old, new = shown(before), shown(ran.cells[i])
        if old != new:
            diff = "\n".join(
                difflib.unified_diff(
                    old.splitlines(), new.splitlines(), "in the notebook", f"krishiv {version}", lineterm=""
                )
            )
            source = before.source.splitlines()[0] if before.source else ""
            problems.append(f"{name}: cell {i} (`{source}`) shows a different output:\n{diff}")
    return problems, notes


def check(paths: list[Path], summary: str | None) -> int:
    if not paths:
        print("no lesson notebooks found", file=sys.stderr)
        return 1
    version = krishiv_version()
    problems: list[str] = []
    notes: list[str] = []
    for path in paths:
        p, n = compare(path, version)
        status = "changed" if p else "same"
        print(f"{rel(path)}: {status}")
        problems += p
        notes += n
    for n in notes:
        print(f"note: {n}")
    for p in problems:
        print(f"\n{p}", file=sys.stderr)
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## Lessons on krishiv {version}\n\n")
            f.write(
                f"{len(paths) - len({p.split(':')[0] for p in problems})} of {len(paths)} lessons show the same output.\n\n"
            )
            for p in problems:
                f.write(f"```text\n{p}\n```\n\n")
            for n in notes:
                f.write(f"- {n}\n")
    if problems:
        print(
            f"\n{len(problems)} problem(s): run `python tools/lessons.py refresh <notebook>` after checking the lesson text"
        )
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("refresh", help="run notebooks in place and stamp the Tested on line")
    r.add_argument("notebooks", nargs="+")
    c = sub.add_parser("check", help="run notebooks and compare outputs with the stored ones")
    c.add_argument("notebooks", nargs="*")
    c.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY"), help="append a markdown report here")
    args = parser.parse_args()
    if args.command == "refresh":
        return refresh(lesson_paths(args.notebooks))
    return check(lesson_paths(args.notebooks), args.summary)


if __name__ == "__main__":
    sys.exit(main())
