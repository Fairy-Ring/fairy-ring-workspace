#!/usr/bin/env python3
"""Lint the research registry: docs/research/{subjects,sources}.toml, facts/*.toml, subjects/*.md, dialogue/<subject>/*.md.

Exit 1 when any error is found. The rules are in docs/research/METHOD.md.

    python3 scripts/research_lint.py [--root DIR] [--content-root DIR]
    python3 scripts/research_lint.py --init-allowlist     # first run only
    python3 scripts/research_lint.py --prune-allowlist    # drop entries whose file is gone
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_common as rc  # noqa: E402

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SOURCE_ID = re.compile(r"^src\.[a-z0-9]+(-[a-z0-9]+)*$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
GIT_REF = re.compile(r"^(?:vault|content|engine|client-java|client-ts)@[0-9a-f]{7,40}:[^\s:][^\s]*$")
# content path, optional line, optional @commit   |   commit:<sha>
IMPLEMENTED = re.compile(r"^(?:commit:[0-9a-f]{7,40}|[A-Za-z0-9_./+-]+(?::[0-9]+(?:-[0-9]+)?)?(?:@[0-9a-f]{7,40})?)$")
DATE_TEXT = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NOTE_SECTIONS = ("Scope", "Current understanding", "Decisions and deviations", "Open questions")
FILE_EXTENSIONS = {"md", "toml", "rs2", "txt", "py", "tsv", "json", "loc", "varp", "constant", "if"}
# Rule documents that live under docs/research/ by the operator's decision; not research notes.
PERMANENT_MARKDOWN = {"docs/research/METHOD.md", "docs/research/period-faults.md"}

SUBJECT_KEYS = {"id", "title", "kind", "content_paths", "note", "facts", "status"}
SOURCE_KEYS = {"id", "title", "url", "archive_url", "published", "rung", "retrieved", "local_path", "sha256", "git_ref", "status", "notes"}
FACT_KEYS = {"id", "claim", "value", "label", "sources", "era", "implemented", "searched", "conflicts", "deviation_ref", "dialogue", "notes"}
SEARCHED_KEYS = {"date", "checked", "result", "sources"}
CONFLICT_KEYS = {"source", "value", "note"}
DIALOGUE_KEYS = {"id", "subject", "speakers", "label", "sources", "era", "implemented", "searched", "deviation_ref", "notes"}
DEV_ANCHOR = re.compile(r"^dev-[a-z0-9]+(?:-[a-z0-9]+)*$")
DEV_ANCHOR_TAG = re.compile(r'<a id="(dev-[^"]*)"></a>')
# content path, optional :first or :first-last, optional @commit
DIALOGUE_IMPLEMENTED = re.compile(r"^([A-Za-z0-9_./+-]+?)(?::([0-9]+)(?:-([0-9]+))?)?(?:@([0-9a-f]{7,40}))?$")
SPEAKER_NAME = re.compile(r"^[A-Z][A-Za-z0-9.' -]*$")


class Linter:
    def __init__(self, root: Path, content_root: Path | None) -> None:
        self.root = root
        self.content_root = content_root
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.seen_ids: set[str] = set()  # ids of facts and dialogue records: one namespace
        self.dialogue_ids: dict[str, str] = {}  # dialogue record id -> subject directory
        self.unknown_dialogue: dict[str, str] = {}  # id of an UNKNOWN dialogue record -> subject directory
        self._anchors: set[str] | None = None

    def err(self, where: str, message: str) -> None:
        self.errors.append(f"ERROR {where}: {message}")

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f"WARN  {where}: {message}")

    # ---------------------------------------------------------------- helpers
    def check_keys(self, where: str, table: dict[str, Any], allowed: set[str]) -> None:
        for key in table:
            if key not in allowed:
                self.err(where, f"unknown key '{key}' (allowed: {', '.join(sorted(allowed))})")

    def need_str(self, where: str, table: dict[str, Any], key: str) -> str | None:
        value = table.get(key)
        if not isinstance(value, str) or not value.strip():
            self.err(where, f"'{key}' is required and must be a non-empty string")
            return None
        return value

    def need_date(self, where: str, key: str, value: Any) -> bool:
        if isinstance(value, dt.date) and not isinstance(value, dt.datetime):
            return True
        if isinstance(value, str) and DATE_TEXT.match(value):
            return True
        self.err(where, f"'{key}' must be a date YYYY-MM-DD")
        return False

    # --------------------------------------------------------------- subjects
    def lint_subjects(self, reg: rc.Registry) -> dict[str, dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for index, subject in enumerate(reg.subjects):
            where = f"{rc.SUBJECTS_TOML} subject[{index}]"
            self.check_keys(where, subject, SUBJECT_KEYS)
            sid = self.need_str(where, subject, "id")
            if sid is not None:
                where = f"{rc.SUBJECTS_TOML} subject '{sid}'"
                if not KEBAB.match(sid):
                    self.err(where, "id must be kebab-case")
                if sid in seen:
                    self.err(where, "duplicate subject id")
                else:
                    seen[sid] = subject
            self.need_str(where, subject, "title")
            kind = subject.get("kind")
            if kind not in rc.SUBJECT_KINDS:
                self.err(where, f"kind must be one of {', '.join(rc.SUBJECT_KINDS)}")
            status = subject.get("status")
            if status not in rc.SUBJECT_STATUSES:
                self.err(where, f"status must be one of {', '.join(rc.SUBJECT_STATUSES)}")
            paths = subject.get("content_paths")
            if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p for p in paths):
                self.err(where, "content_paths must be a non-empty list of content-repo paths")
            elif self.content_root is not None:
                for path in paths:
                    if not (self.content_root / path).exists():
                        self.err(where, f"content path '{path}' does not exist under {self.content_root}")
            if sid is not None:
                for key, expected in (("note", f"{rc.NOTES_DIR}/{sid}.md"), ("facts", f"{rc.FACTS_DIR}/{sid}.toml")):
                    value = self.need_str(where, subject, key)
                    if value is None:
                        continue
                    if value != expected:
                        self.err(where, f"'{key}' must be '{expected}'")
                    if not (self.root / value).is_file():
                        self.err(where, f"registered {key} file '{value}' does not exist")
        return seen

    # ---------------------------------------------------------------- sources
    def lint_sources(self, reg: rc.Registry) -> dict[str, dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for index, source in enumerate(reg.sources):
            where = f"{rc.SOURCES_TOML} source[{index}]"
            self.check_keys(where, source, SOURCE_KEYS)
            sid = self.need_str(where, source, "id")
            if sid is not None:
                where = f"{rc.SOURCES_TOML} source '{sid}'"
                if not SOURCE_ID.match(sid):
                    self.err(where, "id must look like src.<kebab-slug>")
                if sid in seen:
                    self.err(where, "duplicate source id")
                else:
                    seen[sid] = source
            self.need_str(where, source, "title")
            if source.get("rung") not in rc.RUNGS:
                self.err(where, f"rung must be one of {', '.join(rc.RUNGS)}")
            status = source.get("status")
            if status not in rc.SOURCE_STATUSES:
                self.err(where, f"status must be one of {', '.join(rc.SOURCE_STATUSES)}")
            if source.get("rung") == "operator":
                if not source.get("published"):
                    self.err(where, "an operator source needs 'published' (the date of the statement)")
                if not (source.get("local_path") or source.get("git_ref")):
                    self.err(where, "an operator source needs local_path or git_ref (the retained record of the statement)")
                if status != "local-only":
                    self.err(where, "an operator source must have status 'local-only'")
            if "retrieved" in source:
                self.need_date(where, "retrieved", source["retrieved"])
            if "published" in source and not isinstance(source["published"], (str, dt.date)):
                self.err(where, "'published' must be a date or a text such as a revision")
            has_url = bool(source.get("url"))
            has_archive = bool(source.get("archive_url"))
            has_local = bool(source.get("local_path")) or bool(source.get("git_ref"))
            if status in ("live", "dead") and not has_url:
                self.err(where, f"status '{status}' needs a url")
            if status == "archived-only" and not has_archive:
                self.err(where, "status 'archived-only' needs an archive_url")
            if status == "local-only" and not has_local:
                self.err(where, "status 'local-only' needs a local_path or git_ref")
            digest = source.get("sha256")
            if digest is not None and not (isinstance(digest, str) and SHA256.match(digest)):
                self.err(where, "sha256 must be 64 lowercase hex characters")
            if source.get("local_path") and not digest:
                self.err(where, "a source with local_path needs sha256")
            if source.get("git_ref"):
                if not (isinstance(source["git_ref"], str) and GIT_REF.match(source["git_ref"])):
                    self.err(where, "git_ref must look like <repo>@<commit>:<path> (repo: vault, content, engine, client-java, client-ts)")
                else:
                    self.verify_git_ref(where, source["git_ref"], digest)
                if not digest:
                    self.err(where, "a source with git_ref needs sha256")
            local = source.get("local_path")
            if isinstance(local, str) and local and not local.startswith("/"):
                target = self.root / local
                if not target.is_file():
                    self.err(where, f"local_path '{local}' does not exist")
                elif isinstance(digest, str) and SHA256.match(digest):
                    actual = hashlib.sha256(target.read_bytes()).hexdigest()
                    if actual != digest:
                        self.err(where, f"sha256 does not match '{local}' (file is {actual})")
        return seen

    def verify_git_ref(self, where: str, ref: str, digest: Any) -> None:
        """Check the blob hash when the repository is available here; otherwise skip."""
        repo, _, rest = ref.partition("@")
        commit, _, path = rest.partition(":")
        repo_dir = {"vault": self.root, "content": self.content_root, "client-java": self.root / "vendor" / "client-java"}.get(repo)
        if repo_dir is None or not (repo_dir / ".git").exists() or not isinstance(digest, str) or not SHA256.match(digest):
            return
        result = subprocess.run(["git", "-C", str(repo_dir), "show", f"{commit}:{path}"], capture_output=True)
        if result.returncode != 0:
            self.err(where, f"git_ref '{ref}' cannot be read in {repo_dir}")
        elif hashlib.sha256(result.stdout).hexdigest() != digest:
            self.err(where, f"sha256 does not match git_ref '{ref}'")

    # ------------------------------------------------------------------ facts
    def check_source_refs(self, where: str, refs: Any, sources: dict[str, Any], what: str) -> None:
        if not isinstance(refs, list) or not all(isinstance(r, str) for r in refs):
            self.err(where, f"{what} must be a list of source ids")
            return
        for ref in refs:
            base = ref.split("#", 1)[0]
            if base not in sources:
                self.err(where, f"{what} names unknown source '{base}'")
            if "#" in ref and not ref.split("#", 1)[1].strip():
                self.err(where, f"{what} entry '{ref}' has an empty locator")

    def lint_facts(self, reg: rc.Registry, subjects: dict[str, Any], sources: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        by_subject: dict[str, list[dict[str, Any]]] = {}
        seen = self.seen_ids
        for rel, fact in reg.facts:
            file_subject = Path(rel).stem
            fid = fact.get("id") if isinstance(fact.get("id"), str) else None
            where = f"{rel} fact '{fid or '?'}'"
            self.check_keys(where, fact, FACT_KEYS)
            if fid is None:
                self.err(where, "'id' is required")
                continue
            prefix, _, slug = fid.partition(".")
            if prefix != file_subject or not KEBAB.match(slug or "!"):
                self.err(where, f"id must be '{file_subject}.<kebab-slug>'")
            if fid in seen:
                self.err(where, "duplicate fact id")
            seen.add(fid)
            by_subject.setdefault(file_subject, []).append(fact)
            self.need_str(where, fact, "claim")
            label = fact.get("label")
            if label not in rc.LABELS:
                self.err(where, f"label must be one of {', '.join(rc.LABELS)}")
            refs = fact.get("sources", [])
            self.check_source_refs(where, refs, sources, "sources")
            if label in ("VERIFIED", "CANDIDATE") and not refs:
                self.err(where, f"{label} needs at least one source")
            if label == "VERIFIED" and self.operator_only(refs, sources):
                self.err(where, "VERIFIED cannot rest on operator sources alone (at most CANDIDATE)")
            if label == "UNKNOWN":
                if "value" in fact:
                    self.err(where, "UNKNOWN must not carry a value (never invent one)")
                self.lint_searched(where, fact, sources, required=True)
            else:
                if "value" not in fact:
                    self.err(where, "'value' is required unless the label is UNKNOWN")
                if "searched" in fact:
                    self.lint_searched(where, fact, sources, required=False)
            if label == "CANDIDATE" and not (isinstance(fact.get("era"), str) and fact["era"].strip()):
                self.err(where, "CANDIDATE needs 'era' (basis, era adjustment, uncertainty)")
            self.check_deviation_ref(where, fact, required=label == "DEVIATION")
            if "era" in fact and not isinstance(fact["era"], str):
                self.err(where, "'era' must be text")
            if "notes" in fact and not isinstance(fact["notes"], str):
                self.err(where, "'notes' must be text")
            self.lint_implemented(where, fact)
            self.lint_conflicts(where, fact, sources)
            self.lint_fact_dialogue(where, fact, file_subject)
        return by_subject

    def lint_searched(self, where: str, fact: dict[str, Any], sources: dict[str, Any], required: bool) -> None:
        searched = fact.get("searched")
        if searched is None:
            if required:
                self.err(where, "UNKNOWN needs 'searched' (date and what was checked)")
            return
        if not isinstance(searched, list) or not searched or not all(isinstance(s, dict) for s in searched):
            self.err(where, "'searched' must be a non-empty list of tables {date, checked, result?, sources?}")
            return
        for entry in searched:
            self.check_keys(f"{where} searched", entry, SEARCHED_KEYS)
            if "date" not in entry:
                self.err(where, "each 'searched' entry needs 'date'")
            else:
                self.need_date(f"{where} searched", "date", entry["date"])
            if not (isinstance(entry.get("checked"), str) and entry["checked"].strip()):
                self.err(where, "each 'searched' entry needs 'checked' (what was looked at)")
            if "sources" in entry:
                self.check_source_refs(where, entry["sources"], sources, "searched.sources")

    def deviation_anchors(self) -> set[str] | None:
        """The `<a id="dev-...">` anchors in deviations.md, or None when the file is missing."""
        if self._anchors is None:
            path = self.root / rc.DEVIATIONS
            if not path.is_file():
                return None
            self._anchors = set(DEV_ANCHOR_TAG.findall(path.read_text(encoding="utf-8")))
        return self._anchors

    def check_deviation_ref(self, where: str, item: dict[str, Any], required: bool) -> None:
        """`deviation_ref` points at a stable anchor in the ledger. Optional on any label; required for DEVIATION."""
        if "deviation_ref" not in item:
            if required:
                self.err(where, f"DEVIATION needs deviation_ref '{rc.DEVIATIONS}#dev-<subject>-<slug>'")
            return
        ref = item["deviation_ref"]
        prefix = f"{rc.DEVIATIONS}#"
        if not (isinstance(ref, str) and ref.startswith(prefix) and DEV_ANCHOR.match(ref[len(prefix):])):
            self.err(where, f"deviation_ref must look like '{rc.DEVIATIONS}#dev-<subject>-<slug>'")
            return
        anchor = ref[len(prefix):]
        anchors = self.deviation_anchors()
        if anchors is None:
            self.err(where, f"deviation_ref cannot be checked: {rc.DEVIATIONS} is missing")
        elif anchor not in anchors:
            self.err(where, f"deviation_ref anchor '{anchor}' not found in {rc.DEVIATIONS}")

    @staticmethod
    def operator_only(refs: Any, sources: dict[str, Any]) -> bool:
        """True when every known source cited is an operator recollection."""
        if not isinstance(refs, list):
            return False
        cited = [sources[r.split("#", 1)[0]] for r in refs if isinstance(r, str) and r.split("#", 1)[0] in sources]
        return bool(cited) and all(s.get("rung") == "operator" for s in cited)

    def lint_implemented(self, where: str, fact: dict[str, Any]) -> None:
        if "implemented" not in fact:
            return
        items = fact["implemented"]
        if not isinstance(items, list) or not all(isinstance(i, str) for i in items):
            self.err(where, "'implemented' must be a list of '<content path>[:line][@commit]' or 'commit:<sha>'")
            return
        for item in items:
            if not IMPLEMENTED.match(item):
                self.err(where, f"implemented entry '{item}' is not '<content path>[:line][@commit]' or 'commit:<sha>'")
                continue
            if self.content_root is not None and not item.startswith("commit:"):
                path = item.split("@", 1)[0].split(":", 1)[0]
                if not (self.content_root / path).exists():
                    self.err(where, f"implemented path '{path}' does not exist under {self.content_root}")

    def lint_conflicts(self, where: str, fact: dict[str, Any], sources: dict[str, Any]) -> None:
        if "conflicts" not in fact:
            return
        conflicts = fact["conflicts"]
        if not isinstance(conflicts, list) or not conflicts or not all(isinstance(c, dict) for c in conflicts):
            self.err(where, "'conflicts' must be a non-empty list of tables {source, value, note?}")
            return
        for entry in conflicts:
            self.check_keys(f"{where} conflicts", entry, CONFLICT_KEYS)
            if "value" not in entry:
                self.err(where, "each conflict needs the rejected 'value'")
            if "source" not in entry:
                self.err(where, "each conflict needs a 'source'")
            else:
                self.check_source_refs(where, [entry["source"]], sources, "conflicts.source")

    def lint_fact_dialogue(self, where: str, fact: dict[str, Any], subject: str) -> None:
        if "dialogue" not in fact:
            return
        refs = fact["dialogue"]
        if not isinstance(refs, list) or not refs or not all(isinstance(r, str) for r in refs):
            self.err(where, "'dialogue' must be a non-empty list of dialogue record ids")
            return
        for ref in refs:
            if ref not in self.dialogue_ids:
                self.err(where, f"dialogue names unknown record '{ref}'")
            elif self.dialogue_ids[ref] != subject:
                self.err(where, f"dialogue record '{ref}' belongs to another subject")

    # --------------------------------------------------------------- dialogue
    def collect_dialogue_ids(self, reg: rc.Registry) -> None:
        for record in reg.dialogue:
            rid = record.front.get("id") if record.front else None
            if isinstance(rid, str):
                self.dialogue_ids[rid] = record.subject_dir
                if record.front.get("label") == "UNKNOWN":
                    self.unknown_dialogue[rid] = record.subject_dir

    def lint_dialogue(self, reg: rc.Registry, subjects: dict[str, Any], sources: dict[str, Any]) -> None:
        for record in reg.dialogue:
            where = record.rel
            if record.subject_dir not in subjects:
                self.err(where, f"dialogue directory '{record.subject_dir}' belongs to no registered subject")
            if not KEBAB.match(record.slug):
                self.err(where, "file name must be <kebab-slug>.md")
            if record.front_error is not None:
                self.err(where, record.front_error)
                continue
            front = record.front or {}
            self.check_keys(where, front, DIALOGUE_KEYS)
            rid = self.need_str(where, front, "id")
            if rid is not None:
                expected = f"{record.subject_dir}.dlg.{record.slug}"
                if rid != expected:
                    self.err(where, f"id must be '{expected}'")
                if rid in self.seen_ids:
                    self.err(where, "duplicate id (facts and dialogue records share one id namespace)")
                self.seen_ids.add(rid)
            subject = self.need_str(where, front, "subject")
            if subject is not None and subject != record.subject_dir:
                self.err(where, f"subject must be '{record.subject_dir}' (the directory name)")
            speakers = front.get("speakers")
            listed: list[str] = []
            if not isinstance(speakers, list) or not speakers or not all(isinstance(s, str) and SPEAKER_NAME.match(s) for s in speakers):
                self.err(where, "'speakers' must be a non-empty list of speaker names (capitalised; letters, digits, space, '.', \"'\", '-')")
            else:
                listed = list(speakers)
                if len(set(listed)) != len(listed):
                    self.err(where, "'speakers' lists a name twice")
            label = front.get("label")
            if label not in rc.LABELS:
                self.err(where, f"label must be one of {', '.join(rc.LABELS)}")
            refs = front.get("sources", [])
            self.check_source_refs(where, refs, sources, "sources")
            if label in ("VERIFIED", "CANDIDATE") and not refs:
                self.err(where, f"{label} needs at least one source")
            if label == "VERIFIED" and self.operator_only(refs, sources):
                self.err(where, "VERIFIED cannot rest on operator sources alone (at most CANDIDATE)")
            if label == "CANDIDATE" and not (isinstance(front.get("era"), str) and front["era"].strip()):
                self.err(where, "CANDIDATE needs 'era' (basis, era adjustment, uncertainty)")
            if label == "UNKNOWN":
                self.lint_searched(where, front, sources, required=True)
            elif "searched" in front:
                self.lint_searched(where, front, sources, required=False)
            self.check_deviation_ref(where, front, required=label == "DEVIATION")
            for key in ("era", "notes"):
                if key in front and not isinstance(front[key], str):
                    self.err(where, f"'{key}' must be text")
            self.lint_dialogue_implemented(where, front)
            for lineno, message in record.body_errors:
                self.err(f"{where}:{lineno}", message)
            used: set[str] = set()
            for line in record.body_lines:
                if line.kind == "say":
                    used.add(line.speaker)
                    if listed and line.speaker not in listed:
                        self.err(f"{where}:{line.lineno}", f"speaker '{line.speaker}' is not listed in 'speakers'")
            speech = record.speech()
            if label == "UNKNOWN":
                if speech:
                    self.err(where, "UNKNOWN must not carry wording (never invent it); the body may hold comments only")
            else:
                if not speech:
                    self.err(where, "the body holds no wording; use label UNKNOWN for a conversation whose wording is not known")
                for name in listed:
                    if name not in used:
                        self.err(where, f"speaker '{name}' is listed but never speaks")

    def lint_dialogue_implemented(self, where: str, front: dict[str, Any]) -> None:
        if "implemented" not in front:
            return
        items = front["implemented"]
        if not isinstance(items, list) or not items or not all(isinstance(i, str) for i in items):
            self.err(where, "'implemented' must be a non-empty list of '<content path>[:first[-last]][@commit]'")
            return
        for item in items:
            match = DIALOGUE_IMPLEMENTED.match(item)
            if match is None:
                self.err(where, f"implemented entry '{item}' is not '<content path>[:first[-last]][@commit]'")
                continue
            path, first, last = match.group(1), match.group(2), match.group(3)
            if first is not None and (int(first) < 1 or (last is not None and int(last) < int(first))):
                self.err(where, f"implemented entry '{item}' has an empty or backwards line range")
            if self.content_root is not None and not (self.content_root / path).is_file():
                self.err(where, f"implemented path '{path}' does not exist under {self.content_root}")

    def lint_deviation_ledger(self, subjects: dict[str, Any]) -> None:
        """Anchors in deviations.md: unique, well formed, and named after a registered subject."""
        path = self.root / rc.DEVIATIONS
        if not path.is_file():
            return
        seen: set[str] = set()
        for ident in DEV_ANCHOR_TAG.findall(path.read_text(encoding="utf-8")):
            where = f"{rc.DEVIATIONS} anchor '{ident}'"
            if not DEV_ANCHOR.match(ident):
                self.err(where, "anchor id must look like dev-<subject>-<slug> (lowercase, digits, '-')")
                continue
            if ident in seen:
                self.err(where, "duplicate anchor id")
            seen.add(ident)
            if not any(ident.startswith(f"dev-{sid}-") for sid in subjects):
                self.err(where, "anchor id must start with dev-<registered subject id>-")

    # ------------------------------------------------------------------ notes
    def lint_notes(self, subjects: dict[str, Any], by_subject: dict[str, list[dict[str, Any]]]) -> None:
        fact_ids = {f["id"] for facts in by_subject.values() for f in facts if isinstance(f.get("id"), str)}
        token = re.compile(r"`([a-z0-9-]+\.[a-z0-9-]+)`")
        token_dialogue = re.compile(r"`([a-z0-9-]+\.dlg\.[a-z0-9-]+)`")
        for sid, subject in subjects.items():
            rel = subject.get("note")
            path = self.root / rel if isinstance(rel, str) else None
            if path is None or not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            headings = {m.group(1).strip() for m in re.finditer(r"^## (.+)$", text, re.M)}
            for section in NOTE_SECTIONS:
                if section not in headings:
                    self.err(rel, f"missing section '## {section}'")
            mentioned: set[str] = set()
            for match in token.finditer(text):
                ref = match.group(1)
                prefix, _, slug = ref.partition(".")
                if slug in FILE_EXTENSIONS or prefix not in subjects:
                    continue
                mentioned.add(ref)
                if ref not in fact_ids:
                    self.err(rel, f"references unknown fact id '{ref}'")
            for match in token_dialogue.finditer(text):
                if match.group(1) not in self.dialogue_ids:
                    self.err(rel, f"references unknown dialogue record '{match.group(1)}'")
            open_text = self.section(text, "Open questions")
            for fact in by_subject.get(sid, []):
                if fact.get("label") == "UNKNOWN" and isinstance(fact.get("id"), str) and f"`{fact['id']}`" not in open_text:
                    self.err(rel, f"UNKNOWN fact '{fact['id']}' is not listed under '## Open questions'")
            for rid, record_subject in self.unknown_dialogue.items():
                if record_subject == sid and f"`{rid}`" not in open_text:
                    self.err(rel, f"UNKNOWN dialogue record '{rid}' is not listed under '## Open questions'")

    @staticmethod
    def section(text: str, name: str) -> str:
        match = re.search(rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        return match.group(1) if match else ""

    # ------------------------------------------------------- file registration
    def lint_registration(self, subjects: dict[str, Any], reg: rc.Registry) -> None:
        registered_facts = {s.get("facts") for s in subjects.values()}
        registered_notes = {s.get("note") for s in subjects.values()}
        facts_dir = self.root / rc.FACTS_DIR
        for path in sorted(facts_dir.glob("*.toml")) if facts_dir.is_dir() else []:
            rel = path.relative_to(self.root).as_posix()
            if rel not in registered_facts:
                self.err(rel, "facts file is not registered in subjects.toml")
        notes_dir = self.root / rc.NOTES_DIR
        for path in sorted(notes_dir.glob("*.md")) if notes_dir.is_dir() else []:
            rel = path.relative_to(self.root).as_posix()
            if rel not in registered_notes:
                self.err(rel, "subject note is not registered in subjects.toml")
        research = self.root / rc.RESEARCH_DIR
        if research.is_dir():
            for path in sorted(research.rglob("*.toml")):
                rel = path.relative_to(self.root).as_posix()
                if path.parent == facts_dir or (path.parent == research and path.name in ("subjects.toml", "sources.toml")):
                    continue
                self.err(rel, "unexpected TOML file; only subjects.toml, sources.toml and facts/<subject>.toml are allowed")
        dialogue_dir = self.root / rc.DIALOGUE_DIR
        if dialogue_dir.is_dir():
            for path in sorted(dialogue_dir.rglob("*")):
                rel = path.relative_to(self.root).as_posix()
                parts = path.relative_to(dialogue_dir).parts
                if path.is_dir() or path.name.startswith("."):
                    continue
                if len(parts) != 2 or path.suffix != ".md":
                    self.err(rel, f"unexpected file under {rc.DIALOGUE_DIR}/; only <subject>/<slug>.md records are allowed")

    def lint_markdown_allowlist(self) -> None:
        research = self.root / rc.RESEARCH_DIR
        if not research.is_dir():
            return
        allow_path = self.root / rc.ALLOWLIST
        if not allow_path.is_file():
            self.err(rc.ALLOWLIST, "legacy allowlist is missing (create once with --init-allowlist)")
            allowed: set[str] = set()
        else:
            allowed = {line.strip() for line in allow_path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}
        notes_prefix = f"{rc.NOTES_DIR}/"
        present: set[str] = set()
        for path in research.rglob("*.md"):
            rel = path.relative_to(self.root).as_posix()
            if rel.startswith(notes_prefix) and "/" not in rel[len(notes_prefix):]:
                continue
            if rel.startswith(f"{rc.DIALOGUE_DIR}/"):
                continue  # dialogue records are linted on their own
            present.add(rel)
            if rel not in allowed and rel not in PERMANENT_MARKDOWN:
                self.err(rel, "new Markdown outside docs/research/subjects/; record research in a subject note and its facts file (METHOD.md), not in a new file")
        for rel in sorted(allowed - present):
            self.err(rc.ALLOWLIST, f"stale entry '{rel}' (file is gone; remove the line)")

    # ------------------------------------------------------------------- main
    def run(self) -> int:
        reg = rc.Registry(self.root).load()
        for message in reg.errors:
            self.err(*message.split(": ", 1))
        subjects = self.lint_subjects(reg)
        sources = self.lint_sources(reg)
        self.collect_dialogue_ids(reg)
        by_subject = self.lint_facts(reg, subjects, sources)
        for sid in by_subject:
            if sid not in subjects:
                self.err(f"{rc.FACTS_DIR}/{sid}.toml", "facts file belongs to no registered subject")
        self.lint_dialogue(reg, subjects, sources)
        self.lint_deviation_ledger(subjects)
        self.lint_notes(subjects, by_subject)
        self.lint_registration(subjects, reg)
        self.lint_markdown_allowlist()
        used = {r.split("#", 1)[0] for _, f in reg.facts for r in f.get("sources", []) if isinstance(r, str)}
        used |= {c.get("source", "").split("#", 1)[0] for _, f in reg.facts for c in f.get("conflicts", []) if isinstance(c, dict)}
        used |= {r.split("#", 1)[0] for _, f in reg.facts for s in f.get("searched", []) if isinstance(s, dict) for r in s.get("sources", []) if isinstance(r, str)}
        for record in reg.dialogue:
            front = record.front or {}
            used |= {r.split("#", 1)[0] for r in front.get("sources", []) if isinstance(r, str)}
            used |= {r.split("#", 1)[0] for s in front.get("searched", []) if isinstance(s, dict) for r in s.get("sources", []) if isinstance(r, str)}
        for sid in sources:
            if sid not in used:
                self.warn(rc.SOURCES_TOML, f"source '{sid}' is cited by no fact or dialogue record")
        if self.content_root is None:
            self.warn("content", "content root not found; content_paths and implemented paths were not checked (use --content-root)")
        for line in self.warnings + self.errors:
            print(line)
        n_facts = len(reg.facts)
        print(f"research_lint: {len(subjects)} subjects, {len(sources)} sources, {n_facts} facts, {len(reg.dialogue)} dialogue records, {len(self.errors)} errors, {len(self.warnings)} warnings")
        return 1 if self.errors else 0


def markdown_under_research(root: Path) -> list[str]:
    research = root / rc.RESEARCH_DIR
    notes_prefix = f"{rc.NOTES_DIR}/"
    out = []
    for path in sorted(research.rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(notes_prefix) and "/" not in rel[len(notes_prefix):]:
            continue
        if rel.startswith(f"{rc.DIALOGUE_DIR}/"):
            continue
        if rel in PERMANENT_MARKDOWN:
            continue
        out.append(rel)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=rc.default_root(), help="vault root (default: parent of scripts/)")
    parser.add_argument("--content-root", type=Path, default=None, help="content repo checkout (default: $FR_CONTENT_ROOT or <root>/vendor/content)")
    parser.add_argument("--init-allowlist", action="store_true", help="write the legacy allowlist from the current tree (refuses if it exists)")
    parser.add_argument("--prune-allowlist", action="store_true", help="remove allowlist entries whose file is gone (never adds)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    allow_path = root / rc.ALLOWLIST
    if args.init_allowlist:
        if allow_path.exists():
            print(f"{rc.ALLOWLIST} exists; refusing to overwrite", file=sys.stderr)
            return 1
        header = "# Legacy research notes that may stay outside docs/research/subjects/ until converted.\n# Only ever shrinks: convert a note into a subject, delete it, then remove its line.\n"
        allow_path.write_text(header + "\n".join(markdown_under_research(root)) + "\n", encoding="utf-8")
        print(f"wrote {rc.ALLOWLIST}")
        return 0
    if args.prune_allowlist:
        keep = [l for l in allow_path.read_text(encoding="utf-8").splitlines() if l.startswith("#") or not l.strip() or (root / l.strip()).is_file()]
        allow_path.write_text("\n".join(keep) + "\n", encoding="utf-8")
        print(f"pruned {rc.ALLOWLIST}")
        return 0
    content_root = args.content_root
    if content_root is None:
        env = os.environ.get("FR_CONTENT_ROOT")
        candidate = Path(env) if env else root / "vendor" / "content"
        content_root = candidate if candidate.is_dir() else None
    return Linter(root, content_root).run()


if __name__ == "__main__":
    sys.exit(main())
