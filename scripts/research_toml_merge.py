#!/usr/bin/env python3
"""Block-wise three-way merge of the research registries (sources.toml, subjects.toml).

Git's line merge can drop or misplace `[[source]]` / `[[subject]]` table headers when two
research branches each add entries. This merges by block identity (`id = "..."`) instead.

Usage (from the vault root, during or instead of `git merge`):
    python3 scripts/research_toml_merge.py BASE OURS THEIRS docs/research/sources.toml [...more paths]
BASE, OURS and THEIRS are git revisions. Each path is rewritten in the working tree as:
    OURS's header and block order, plus THEIRS's changes relative to BASE:
    - a block new in THEIRS is appended in THEIRS's order;
    - a block THEIRS changed is taken from THEIRS when OURS left it as in BASE;
    - a block THEIRS deleted is deleted when OURS left it as in BASE.
A block that both sides changed differently is a conflict: the script prints the ids and exits 1
without writing that file. To resolve such a conflict in favour of OURS, name the ids, comma-separated,
in the environment variable RESEARCH_TOML_KEEP_OURS; an id that is not named stays a conflict.
Afterwards run `python3 scripts/research_lint.py` and `git add` the paths.
"""
import os
import re
import subprocess
import sys

HEADER = re.compile(r"^\[\[(source|subject)\]\]\s*$")
ID = re.compile(r'^id\s*=\s*"([^"]+)"')


def show(rev: str, path: str) -> str:
    return subprocess.run(["git", "show", f"{rev}:{path}"], check=True, capture_output=True, text=True).stdout


def split(text: str):
    """Return (preamble, [(id, block_text)]); each block runs from its header to the next header."""
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if HEADER.match(line)]
    if not starts:
        return text, []
    preamble = "".join(lines[: starts[0]])
    blocks = []
    for n, start in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        body = "".join(lines[start:end])
        ids = [m.group(1) for line in lines[start:end] if (m := ID.match(line))]
        if len(ids) != 1:
            raise SystemExit(f"block at line {start + 1} has {len(ids)} id lines")
        blocks.append((ids[0], body.rstrip("\n") + "\n"))
    seen = set()
    for block_id, _ in blocks:
        if block_id in seen:
            raise SystemExit(f"duplicate id {block_id}")
        seen.add(block_id)
    return preamble, blocks


def merge(base: str, ours: str, theirs: str):
    _, base_blocks = split(base)
    preamble, our_blocks = split(ours)
    _, their_blocks = split(theirs)
    b, o, t = dict(base_blocks), dict(our_blocks), dict(their_blocks)
    conflicts, result = [], []
    for block_id, body in our_blocks:
        if block_id in b and block_id not in t:
            if body == b[block_id]:
                continue  # deleted by theirs, untouched by ours
            conflicts.append(block_id)
        elif block_id in t and t[block_id] != b.get(block_id) and t[block_id] != body:
            if body == b.get(block_id):
                body = t[block_id]
            else:
                conflicts.append(block_id)
        result.append(body)
    for block_id, body in their_blocks:
        if block_id not in o and block_id not in b:
            result.append(body)
    return preamble + "\n".join(result), conflicts


def main() -> int:
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    base, ours, theirs, *paths = sys.argv[1:]
    keep_ours = {name for name in os.environ.get("RESEARCH_TOML_KEEP_OURS", "").split(",") if name}
    status = 0
    for path in paths:
        text, conflicts = merge(show(base, path), show(ours, path), show(theirs, path))
        kept = [block_id for block_id in conflicts if block_id in keep_ours]
        conflicts = [block_id for block_id in conflicts if block_id not in keep_ours]
        if kept:
            print(f"{path}: kept OURS for: {', '.join(kept)}")
        if conflicts:
            print(f"{path}: conflicting blocks: {', '.join(conflicts)}")
            status = 1
            continue
        with open(path, "w") as handle:
            handle.write(text)
        print(f"{path}: {text.count(chr(10) + '[[') + text.startswith('[[')} blocks written")
    return status


if __name__ == "__main__":
    sys.exit(main())
