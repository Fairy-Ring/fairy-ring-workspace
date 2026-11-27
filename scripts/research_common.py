"""Shared loading code for the research tools (lint, UNKNOWN lister, dialogue drift check).

Needs Python 3.11 or later (tomllib). When started on an older interpreter,
`require_modern_python()` runs the same command again under the first
python3.11+ it finds, so `python3 scripts/research_lint.py` works on a
machine whose default python3 is old.

Also holds the dialogue record format: the front-matter split and the body
grammar parser. The linter and the drift check read records through it.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
from pathlib import Path
from typing import Any

SUBJECT_KINDS = ("quest", "miniquest", "skill", "minigame", "area", "system", "engine", "client", "tooling")
SUBJECT_STATUSES = ("active", "archived")
LABELS = ("VERIFIED", "CANDIDATE", "UNKNOWN", "DEVIATION")
RUNGS = ("cache", "java-client", "period-media", "official-dated", "lc-branch", "early-2007", "modern-wiki", "operator", "other")
SOURCE_STATUSES = ("live", "dead", "archived-only", "local-only")

RESEARCH_DIR = "docs/research"
SUBJECTS_TOML = f"{RESEARCH_DIR}/subjects.toml"
SOURCES_TOML = f"{RESEARCH_DIR}/sources.toml"
FACTS_DIR = f"{RESEARCH_DIR}/facts"
DIALOGUE_DIR = f"{RESEARCH_DIR}/dialogue"
NOTES_DIR = f"{RESEARCH_DIR}/subjects"
ALLOWLIST = f"{RESEARCH_DIR}/legacy-allowlist.txt"
DEVIATIONS = f"{RESEARCH_DIR}/deviations.md"


def require_modern_python() -> None:
    if sys.version_info >= (3, 11):
        return
    if os.environ.get("RESEARCH_TOOLS_REEXEC") == "1":
        sys.exit("research tools need Python 3.11 or later (tomllib)")
    for name in ("python3.15", "python3.14", "python3.13", "python3.12", "python3.11"):
        found = shutil.which(name) or (f"/opt/homebrew/bin/{name}" if os.path.exists(f"/opt/homebrew/bin/{name}") else None)
        if found:
            os.environ["RESEARCH_TOOLS_REEXEC"] = "1"
            os.execv(found, [found, *sys.argv])
    sys.exit("research tools need Python 3.11 or later (tomllib); none found")


require_modern_python()

import tomllib  # noqa: E402  (after the version check on purpose)


def default_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_toml(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Return (data, error). A missing file is an error."""
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle), None
    except FileNotFoundError:
        return None, "file not found"
    except tomllib.TOMLDecodeError as exc:
        return None, f"TOML syntax error: {exc}"


def as_text(value: Any) -> str:
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    return str(value)


class Registry:
    """Everything the tools read, without judging it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.errors: list[str] = []
        self.subjects: list[dict[str, Any]] = []
        self.sources: list[dict[str, Any]] = []
        self.facts: list[tuple[str, dict[str, Any]]] = []  # (facts file relative path, fact)
        self.dialogue: list["DialogueRecord"] = []

    def error(self, where: str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def load(self) -> "Registry":
        data, err = read_toml(self.root / SUBJECTS_TOML)
        if err:
            self.error(SUBJECTS_TOML, err)
        else:
            self.subjects = list(data.get("subject", []))
        data, err = read_toml(self.root / SOURCES_TOML)
        if err:
            self.error(SOURCES_TOML, err)
        else:
            self.sources = list(data.get("source", []))
        facts_dir = self.root / FACTS_DIR
        for path in sorted(facts_dir.glob("*.toml")) if facts_dir.is_dir() else []:
            rel = path.relative_to(self.root).as_posix()
            data, err = read_toml(path)
            if err:
                self.error(rel, err)
                continue
            for fact in data.get("fact", []):
                self.facts.append((rel, fact))
        self.dialogue = [read_dialogue_record(self.root, path) for path in dialogue_paths(self.root)]
        return self


# --------------------------------------------------------------------------
# Dialogue records: docs/research/dialogue/<subject>/<slug>.md
# --------------------------------------------------------------------------

import re  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402

LABEL_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
SPEAKER_LINE = re.compile(r"^([A-Z][A-Za-z0-9.' -]*): (\S.*)$")
OPTION_LINE = re.compile(r"^> (\d+)\. (\S.*)$")
IF_LINE = re.compile(r"^\[if (\S.*)\]$")
GOTO_LINE = re.compile(r"^\[goto ([^\]\s]+)\]$")
LABEL_LINE = re.compile(r"^\[label ([^\]\s]+)\]$")
RESERVED_SPEAKERS = ("Player", "Game")


@dataclass
class DialogueLine:
    """One line of a record body. kind: blank, comment, say, option, if, end, goto, label."""

    lineno: int  # 1-based line number in the file
    depth: int  # indent in units of 4 spaces
    kind: str
    speaker: str = ""  # say
    text: str = ""  # say and option text; the condition of if; the name of goto and label; comment text
    number: int = 0  # option number


def split_front_matter(text: str) -> tuple[str | None, str, int, str | None]:
    """Return (front matter TOML text, body text, body start line, error).

    The file starts with a `+++` line, then TOML, then a `+++` line. The body is everything after.
    """
    lines = text.split("\n")
    if lines[0] != "+++":
        return None, text, 1, "the first line must be '+++' (TOML front matter)"
    for index in range(1, len(lines)):
        if lines[index] == "+++":
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1 :]), index + 2, None
    return None, text, 1, "front matter is not closed by a second '+++' line"


def parse_dialogue_body(body: str, first_lineno: int) -> tuple[list[DialogueLine], list[tuple[int, str]]]:
    """Parse a record body. Returns (lines, errors). An error is (line number, message)."""
    lines: list[DialogueLine] = []
    errors: list[tuple[int, str]] = []
    raw_lines = body.split("\n")
    if raw_lines and raw_lines[-1] == "":
        raw_lines.pop()  # the final newline
    for offset, raw in enumerate(raw_lines):
        lineno = first_lineno + offset
        if raw == "":
            lines.append(DialogueLine(lineno, 0, "blank"))
            continue
        if "\t" in raw:
            errors.append((lineno, "tab character; indent with 4 spaces"))
            continue
        if raw != raw.rstrip():
            errors.append((lineno, "trailing whitespace"))
            continue
        stripped = raw.lstrip(" ")
        spaces = len(raw) - len(stripped)
        if spaces % 4:
            errors.append((lineno, "indent must be a multiple of 4 spaces"))
            continue
        depth = spaces // 4
        if stripped.startswith("#"):
            lines.append(DialogueLine(lineno, depth, "comment", text=stripped[1:].strip()))
        elif stripped.startswith("["):
            if stripped == "[end]":
                lines.append(DialogueLine(lineno, depth, "end"))
            elif (m := IF_LINE.match(stripped)) is not None:
                lines.append(DialogueLine(lineno, depth, "if", text=m.group(1)))
            elif (m := GOTO_LINE.match(stripped)) is not None:
                lines.append(DialogueLine(lineno, depth, "goto", text=m.group(1)))
            elif (m := LABEL_LINE.match(stripped)) is not None:
                lines.append(DialogueLine(lineno, depth, "label", text=m.group(1)))
            else:
                errors.append((lineno, "unknown directive; the directives are [if <condition>], [end], [goto <label>] and [label <name>]"))
        elif stripped.startswith(">"):
            m = OPTION_LINE.match(stripped)
            if m is None:
                errors.append((lineno, "option line must look like '> <number>. <text>'"))
            else:
                lines.append(DialogueLine(lineno, depth, "option", text=m.group(2), number=int(m.group(1))))
        else:
            m = SPEAKER_LINE.match(stripped)
            if m is None:
                errors.append((lineno, "line does not match the dialogue grammar (expected 'Speaker: text', an option, a directive, a comment or a blank line)"))
            else:
                lines.append(DialogueLine(lineno, depth, "say", speaker=m.group(1), text=m.group(2)))
    errors.extend(check_dialogue_structure(lines))
    errors.sort()
    return lines, errors


def check_dialogue_structure(lines: list[DialogueLine]) -> list[tuple[int, str]]:
    """Indentation, option numbering and branches, [if]/[end] pairing, label and goto rules."""
    errors: list[tuple[int, str]] = []
    significant = [l for l in lines if l.kind not in ("blank", "comment")]
    labels: dict[str, int] = {}
    gotos: list[DialogueLine] = []
    open_ifs: list[DialogueLine] = []
    last_at_depth: dict[int, DialogueLine] = {}
    previous: DialogueLine | None = None
    for line in significant:
        depth = line.depth
        if previous is None:
            if depth != 0:
                errors.append((line.lineno, "the first line must not be indented"))
        elif depth > previous.depth and (previous.kind != "option" or depth != previous.depth + 1):
            errors.append((line.lineno, "indent grows by one level only, and only directly under an option line"))
        for open_if in [i for i in open_ifs if i.depth > depth]:
            errors.append((open_if.lineno, "[if] is not closed by [end] before its branch ends"))
            open_ifs.remove(open_if)
        for deeper in [d for d in last_at_depth if d > depth]:
            del last_at_depth[deeper]
        if line.kind == "option":
            before = last_at_depth.get(depth)
            if before is not None and before.kind == "option":
                if line.number != before.number + 1:
                    errors.append((line.lineno, f"option number {line.number} should be {before.number + 1}"))
            elif line.number != 1:
                errors.append((line.lineno, "the first option of a menu must be number 1"))
        elif line.kind == "if":
            open_ifs.append(line)
        elif line.kind == "end":
            matching = [i for i in open_ifs if i.depth == depth]
            if not matching:
                errors.append((line.lineno, "[end] has no open [if] at this indent"))
            else:
                open_ifs.remove(matching[-1])
        elif line.kind == "label":
            if not LABEL_NAME.match(line.text):
                errors.append((line.lineno, f"label name '{line.text}' must use lowercase letters, digits, '-' and '_' and start with a letter"))
            if line.text in labels:
                errors.append((line.lineno, f"duplicate label '{line.text}'"))
            labels[line.text] = line.lineno
        elif line.kind == "goto":
            gotos.append(line)
        last_at_depth[depth] = line
        previous = line
    for open_if in open_ifs:
        errors.append((open_if.lineno, "[if] is not closed by [end]"))
    for goto in gotos:
        if goto.text not in labels:
            errors.append((goto.lineno, f"[goto {goto.text}] names no [label] in this file"))
    for index, line in enumerate(significant):
        if line.kind == "option":
            following = significant[index + 1] if index + 1 < len(significant) else None
            if following is None or following.depth <= line.depth:
                errors.append((line.lineno, "option has no branch (indent the branch 4 spaces under it)"))
    return errors


@dataclass
class DialogueRecord:
    """A record file as read from disk, before any judgement."""

    rel: str  # path relative to the vault root
    subject_dir: str  # the <subject> directory name
    slug: str  # file stem
    front: dict[str, Any] | None = None
    front_error: str | None = None
    body_lines: list[DialogueLine] = field(default_factory=list)
    body_errors: list[tuple[int, str]] = field(default_factory=list)

    def speech(self) -> list[DialogueLine]:
        return [l for l in self.body_lines if l.kind in ("say", "option")]


def read_dialogue_record(root: Path, path: Path) -> DialogueRecord:
    rel = path.relative_to(root).as_posix()
    record = DialogueRecord(rel=rel, subject_dir=path.parent.name, slug=path.stem)
    text = path.read_text(encoding="utf-8")
    front_text, body, body_start, error = split_front_matter(text)
    if error is not None:
        record.front_error = error
        return record
    try:
        record.front = tomllib.loads(front_text or "")
    except tomllib.TOMLDecodeError as exc:
        record.front_error = f"front matter TOML syntax error: {exc}"
        return record
    record.body_lines, record.body_errors = parse_dialogue_body(body, body_start)
    return record


def dialogue_paths(root: Path) -> list[Path]:
    """Every `docs/research/dialogue/<subject>/<slug>.md` file, sorted."""
    base = root / DIALOGUE_DIR
    return sorted(base.glob("*/*.md")) if base.is_dir() else []
