#!/usr/bin/env python3
"""Report drift between dialogue records and the content scripts that implement them.

    python3 scripts/research_dialogue_check.py --content-root DIR
    python3 scripts/research_dialogue_check.py --content-root DIR --subject haunted-mine
    python3 scripts/research_dialogue_check.py --content-root DIR --record haunted-mine.dlg.zealot-talk
    python3 scripts/research_dialogue_check.py --content-root DIR --messages      # also compare Game lines (mes, ~mesbox)
    python3 scripts/research_dialogue_check.py --content-root DIR --summary-only

For each record with an `implemented` field, the tool reads those script files (or line
ranges) in the content checkout, pulls out the spoken text of the chat calls, and compares
it with the record. It lists record lines the script lacks and script lines the record lacks.

It reports only. The exit code is 0 after a normal run, whatever it finds. It is not part of
research_lint.py. The comparison rules are in docs/research/METHOD.md (Dialogue records).

Read: ~chatnpc("..."), ~chatplayer("..."), ~chatnpc_specific(name, npc, "..."),
~p_choice2 .. ~p_choice5 (the option captions) and ~p_choiceN_header (the header text is ignored).
With --messages: mes("...") and ~mesbox("..."). A call whose text is not a string literal cannot
be read. The tool counts those and says so.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_common as rc  # noqa: E402

IMPLEMENTED = re.compile(r"^([A-Za-z0-9_./+-]+?)(?::([0-9]+)(?:-([0-9]+))?)?(?:@([0-9a-f]{7,40}))?$")
CHAT_CALL = re.compile(r"~(chatnpc_specific|chatnpc|chatplayer|p_choice[2-5](?:_header)?|mesbox)\s*\(")
MES_CALL = re.compile(r"(?<![\w~.])(mes)\s*\(")
TEXT_GENDER = re.compile(r'<text_gender\(\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)>')
TAG = re.compile(r"<[^<>]*>")
TAG_START = re.compile(r"<[A-Za-z_]")
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})

KINDS = ("npc", "player", "option", "game")


@dataclass
class Arg:
    is_string: bool
    text: str = ""


@dataclass
class Call:
    name: str
    line: int
    args: list[Arg] = field(default_factory=list)


@dataclass
class Item:
    """One compared line. `where` is a record line number or a script `file:line`."""

    kind: str
    text: str  # normalised
    shown: str  # as written, for the report
    where: str


# ------------------------------------------------------------------ script side
def blank_comments(source: str) -> str:
    """Replace // and /* */ comments with spaces, keeping every character position and line break."""
    out: list[str] = []
    i = 0
    n = len(source)
    in_string = False
    in_tag = False
    while i < n:
        c = source[i]
        if in_string:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(source[i + 1])
                i += 2
                continue
            if in_tag:
                if c == ">":
                    in_tag = False
            elif c == "<" and TAG_START.match(source[i : i + 2] or ""):
                in_tag = True
            elif c == '"':
                in_string = False
            elif c == "\n":
                in_string = False  # an unterminated string never runs past its line
            i += 1
            continue
        if c == '"':
            in_string = True
            out.append(c)
            i += 1
        elif source.startswith("//", i):
            while i < n and source[i] != "\n":
                out.append(" ")
                i += 1
        elif source.startswith("/*", i):
            end = source.find("*/", i + 2)
            end = n if end < 0 else end + 2
            out.extend(ch if ch == "\n" else " " for ch in source[i:end])
            i = end
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_string(source: str, start: int) -> tuple[str, int]:
    """`start` is the index of the opening quote. Returns (text, index after the closing quote).

    A quote inside a <tag> does not close the string: `<text_gender("a", "b")>` is one tag.
    """
    i = start + 1
    n = len(source)
    in_tag = False
    chars: list[str] = []
    while i < n:
        c = source[i]
        if c == "\\" and i + 1 < n:
            chars.append(source[i + 1])
            i += 2
            continue
        if in_tag:
            if c == ">":
                in_tag = False
        elif c == "<" and i + 1 < n and TAG_START.match(source[i : i + 2]):
            in_tag = True
        elif c == '"':
            return "".join(chars), i + 1
        elif c == "\n":
            break
        chars.append(c)
        i += 1
    return "".join(chars), i


def read_args(source: str, open_paren: int) -> tuple[list[Arg], int]:
    """Read call arguments after the `(` at `open_paren`. Returns (args, index after the `)`)."""
    args: list[Arg] = []
    i = open_paren + 1
    n = len(source)
    while i < n:
        while i < n and source[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        if source[i] == ")":
            return args, i + 1
        if source[i] == '"':
            text, i = read_string(source, i)
            while i < n and source[i] in " \t\r\n":
                i += 1
            if i < n and source[i] in ",)":
                args.append(Arg(True, text))
            else:  # a string followed by more tokens is not a plain literal
                depth = 0
                while i < n and not (depth == 0 and source[i] in ",)"):
                    depth += (source[i] == "(") - (source[i] == ")")
                    i += 1
                args.append(Arg(False))
        else:
            depth = 0
            while i < n and not (depth == 0 and source[i] in ",)"):
                if source[i] == '"':
                    _, i = read_string(source, i)
                    continue
                depth += (source[i] == "(") - (source[i] == ")")
                i += 1
            args.append(Arg(False))
        if i < n and source[i] == ",":
            i += 1
    return args, i


def find_calls(source: str) -> list[Call]:
    clean = blank_comments(source)
    calls: list[Call] = []
    for pattern in (CHAT_CALL, MES_CALL):
        for match in pattern.finditer(clean):
            args, _ = read_args(clean, match.end() - 1)
            calls.append(Call(match.group(1), clean.count("\n", 0, match.start()) + 1, args))
    calls.sort(key=lambda c: c.line)
    return calls


def script_items(calls: list[Call], label: str, first: int, last: int | None, messages: bool) -> tuple[list[Item], int]:
    """Spoken text of the calls whose line lies in [first, last]. Returns (items, unreadable call count)."""
    items: list[Item] = []
    unreadable = 0
    for call in calls:
        if call.line < first or (last is not None and call.line > last):
            continue
        where = f"{label}:{call.line}"
        picks: list[tuple[str, Arg | None]] = []
        if call.name == "chatnpc":
            picks = [("npc", call.args[0] if call.args else None)]
        elif call.name == "chatnpc_specific":
            picks = [("npc", call.args[2] if len(call.args) > 2 else None)]
        elif call.name == "chatplayer":
            picks = [("player", call.args[0] if call.args else None)]
        elif call.name.startswith("p_choice"):
            count = int(call.name[len("p_choice")])
            picks = [("option", call.args[2 * k] if 2 * k < len(call.args) else None) for k in range(count)]
        elif call.name in ("mes", "mesbox"):
            if not messages:
                continue
            picks = [("game", call.args[0] if call.args else None)]
        for kind, arg in picks:
            if arg is None or not arg.is_string:
                unreadable += 1
                continue
            items.append(Item(kind, normalise(arg.text), arg.text, where))
    return items, unreadable


# ------------------------------------------------------------------ both sides
def normalise(text: str) -> str:
    """Make record text and script text comparable.

    - `<text_gender("a", "b")>` becomes `{a/b}` (a record writes the tag exactly as the script does).
    - `<displayname>` becomes `{name}` (a record writes `<displayname>` too).
    - every other `<...>` tag is removed (`<p,happy>`, `<br>`).
    - `|` (a forced line break in a chat box) becomes a space.
    - curly quotes become straight quotes; runs of white space become one space.
    """
    text = TEXT_GENDER.sub(lambda m: "{" + m.group(1) + "/" + m.group(2) + "}", text)
    text = text.replace("<displayname>", "{name}")
    text = TAG.sub("", text)
    text = text.replace("|", " ").translate(QUOTES)
    return " ".join(text.split())


def record_items(record: rc.DialogueRecord, messages: bool) -> list[Item]:
    items: list[Item] = []
    for line in record.body_lines:
        if line.kind == "option":
            kind = "option"
        elif line.kind == "say":
            kind = "player" if line.speaker == "Player" else "game" if line.speaker == "Game" else "npc"
        else:
            continue
        if kind == "game" and not messages:
            continue
        items.append(Item(kind, normalise(line.text), line.text, f"line {line.lineno}"))
    return items


# --------------------------------------------------------------------- driver
def content_head(content_root: Path) -> str | None:
    result = subprocess.run(["git", "-C", str(content_root), "rev-parse", "HEAD"], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


@dataclass
class Report:
    record_id: str
    implemented: list[str]
    record_count: int = 0
    script_count: int = 0
    matched: int = 0
    split_matched: int = 0  # lines that match only after joining neighbouring lines (a different chat-box split)
    only_record: list[Item] = field(default_factory=list)
    only_script: list[Item] = field(default_factory=list)
    unreadable: int = 0
    notes: list[str] = field(default_factory=list)


def check_record(record: rc.DialogueRecord, content_root: Path, head: str | None, messages: bool) -> Report | None:
    front = record.front or {}
    entries = front.get("implemented")
    rid = front.get("id", record.rel)
    if not isinstance(entries, list) or not entries:
        return None
    report = Report(str(rid), [e for e in entries if isinstance(e, str)])
    script: list[Item] = []
    cache: dict[str, str] = {}
    for entry in report.implemented:
        match = IMPLEMENTED.match(entry)
        if match is None:
            report.notes.append(f"implemented entry '{entry}' has no readable shape")
            continue
        path, first, last, commit = match.group(1), match.group(2), match.group(3), match.group(4)
        file = content_root / path
        if not file.is_file():
            report.notes.append(f"implemented file '{path}' is missing in the content checkout")
            continue
        if commit and head and not head.startswith(commit) and not commit.startswith(head):
            report.notes.append(f"'{entry}' is pinned to {commit} but the content checkout is at {head[:9]}; the line range may have moved")
        if path not in cache:
            cache[path] = file.read_text(encoding="utf-8")
        low = int(first) if first else 1
        high = int(last) if last else None
        items, unreadable = script_items(find_calls(cache[path]), path, low, high, messages)
        script.extend(items)
        report.unreadable += unreadable
    mine = record_items(record, messages)
    script_keys = {(i.kind, i.text) for i in script}
    record_keys = {(i.kind, i.text) for i in mine}
    report.record_count = len(record_keys)
    report.script_count = len(script_keys)
    report.matched = len(record_keys & script_keys)
    record_windows, script_hit = split_matched(mine, script_keys)
    script_windows, record_hit = split_matched(script, record_keys)
    report.split_matched = len(record_windows | record_hit)
    seen: set[tuple[str, str]] = set()
    for item in mine:
        key = (item.kind, item.text)
        if key not in script_keys and key not in record_windows and key not in record_hit and key not in seen:
            report.only_record.append(item)
        seen.add(key)
    seen = set()
    for item in script:
        key = (item.kind, item.text)
        if key not in record_keys and key not in script_windows and key not in script_hit and key not in seen:
            report.only_script.append(item)
        seen.add(key)
    return report


def split_matched(items: list[Item], other: set[tuple[str, str]], longest: int = 8) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Find runs of 2..`longest` neighbouring unmatched items of one kind whose joined text is one line of the other side.

    Returns (keys of the items in such runs, keys of the other-side lines they match).
    Two chat boxes on one side and one box on the other say the same words. That is a difference in
    the box split, not in the wording, so it is counted apart from the drift lists.
    """
    unmatched = [(item.kind, item.text) not in other for item in items]
    in_runs: set[tuple[str, str]] = set()
    targets: set[tuple[str, str]] = set()
    for start in range(len(items)):
        for size in range(2, longest + 1):
            end = start + size
            if end > len(items):
                break
            window = items[start:end]
            if not all(unmatched[start:end]) or len({w.kind for w in window}) != 1:
                break
            joined = (window[0].kind, " ".join(w.text for w in window))
            if joined in other:
                in_runs.update((w.kind, w.text) for w in window)
                targets.add(joined)
    return in_runs, targets


def print_report(report: Report, summary_only: bool) -> None:
    clean = not report.only_record and not report.only_script
    status = "no drift" if clean else f"{len(report.only_record)} record-only, {len(report.only_script)} script-only"
    print(f"{report.record_id}: {status}")
    print(f"  implemented: {', '.join(report.implemented)}")
    print(f"  distinct lines: record {report.record_count}, script {report.script_count}, matched {report.matched}, matched across a different box split {report.split_matched}; script calls with non-literal text: {report.unreadable}")
    for note in report.notes:
        print(f"  note: {note}")
    if summary_only:
        return
    if report.only_record:
        print("  in the record, not in the script:")
        for item in report.only_record:
            print(f"    [{item.kind}] ({item.where}) {item.text}")
    if report.only_script:
        print("  in the script, not in the record:")
        for item in report.only_script:
            print(f"    [{item.kind}] ({item.where}) {item.text}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=rc.default_root(), help="vault root (default: parent of scripts/)")
    parser.add_argument("--content-root", type=Path, required=True, help="content repository checkout")
    parser.add_argument("--subject", default=None, help="only this subject id")
    parser.add_argument("--record", default=None, help="only this record id")
    parser.add_argument("--messages", action="store_true", help="also compare Game lines (mes and ~mesbox)")
    parser.add_argument("--summary-only", action="store_true", help="print the counts, not the line lists")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    content_root = args.content_root.resolve()
    if not content_root.is_dir():
        print(f"content root '{content_root}' is not a directory", file=sys.stderr)
        return 2
    head = content_head(content_root)
    reg = rc.Registry(root).load()
    print(f"research_dialogue_check: content root {content_root}, HEAD {head[:9] if head else 'unknown (not a git checkout)'}, Game lines {'compared' if args.messages else 'not compared (use --messages)'}")
    reports: list[Report] = []
    skipped_unimplemented: list[str] = []
    skipped_invalid: list[str] = []
    for record in reg.dialogue:
        front = record.front or {}
        rid = str(front.get("id", record.rel))
        if (args.subject and record.subject_dir != args.subject) or (args.record and rid != args.record):
            continue
        if record.front_error is not None or record.body_errors:
            skipped_invalid.append(rid)
            continue
        report = check_record(record, content_root, head, args.messages)
        if report is None:
            skipped_unimplemented.append(rid)
            continue
        reports.append(report)
        print_report(report, args.summary_only)
    clean = sum(1 for r in reports if not r.only_record and not r.only_script)
    print(
        f"summary: {len(reports)} records compared, {clean} without drift; "
        f"{sum(len(r.only_record) for r in reports)} record lines missing from scripts, "
        f"{sum(len(r.only_script) for r in reports)} script lines missing from records, "
        f"{sum(r.split_matched for r in reports)} lines matched across a different box split, "
        f"{sum(r.unreadable for r in reports)} script calls with unreadable text; "
        f"{len(skipped_unimplemented)} records have no 'implemented' field"
        + (f"; {len(skipped_invalid)} records skipped because they do not parse (run research_lint.py): {', '.join(skipped_invalid)}" if skipped_invalid else "")
    )
    if skipped_unimplemented:
        print("not implemented (no comparison): " + ", ".join(skipped_unimplemented))
    return 0


if __name__ == "__main__":
    sys.exit(main())
