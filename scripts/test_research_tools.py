"""Tests for research_lint.py, research_unknowns.py and research_dialogue_check.py.

    python3 -m pytest scripts/test_research_tools.py
    python3 scripts/test_research_tools.py          # plain asserts, no pytest needed
"""
from __future__ import annotations

import io
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_common  # noqa: E402,F401  (re-runs under python3.11+ when needed)
import research_lint  # noqa: E402
import research_unknowns  # noqa: E402
import research_dialogue_check  # noqa: E402

SUBJECTS = """\
[[subject]]
id = "demo-quest"
title = "Demo Quest"
kind = "quest"
content_paths = ["scripts/quests/quest_demo"]
note = "docs/research/subjects/demo-quest.md"
facts = "docs/research/facts/demo-quest.toml"
status = "active"
"""

SOURCES = """\
[[source]]
id = "src.demo-cache"
title = "Demo cache"
rung = "cache"
status = "local-only"
local_path = "docs/research/sample.txt"
sha256 = "{sha}"

[[source]]
id = "src.demo-guide"
title = "Demo guide"
url = "https://example.invalid/guide"
rung = "early-2007"
status = "dead"
retrieved = 2026-11-03

[[source]]
id = "src.demo-operator"
title = "Operator recollection about the demo greeting"
published = 2026-09-08
rung = "operator"
status = "local-only"
local_path = "docs/research/sample.txt"
sha256 = "{sha}"
notes = "The operator said so."
"""

FACTS = """\
[[fact]]
id = "demo-quest.start-npc"
claim = "The start NPC is Demo."
value = "npc 1"
label = "VERIFIED"
sources = ["src.demo-cache#npc.pack:1"]
dialogue = ["demo-quest.dlg.greeting"]

[[fact]]
id = "demo-quest.reward"
claim = "The reward is 1 QP."
value = 1
label = "CANDIDATE"
sources = ["src.demo-guide"]
era = "2007 guide; no later change known."
conflicts = [{ source = "src.demo-guide", value = 2, note = "older note said 2" }]

[[fact]]
id = "demo-quest.timer"
claim = "The timer length."
label = "UNKNOWN"
searched = [{ date = 2026-11-03, checked = "guide and cache", result = "silent" }]

[[fact]]
id = "demo-quest.caption"
claim = "The caption is shortened."
value = "short"
label = "DEVIATION"
deviation_ref = "docs/research/deviations.md#dev-demo-quest-caption"
"""

NOTE = """\
# Demo Quest

## Scope
Start NPC `demo-quest.start-npc`.

## Current understanding
Reward `demo-quest.reward`.

## Decisions and deviations
Caption `demo-quest.caption`.
Greeting `demo-quest.dlg.greeting`.

## Open questions
- `demo-quest.timer`
"""

RECORD = """\
+++
id = "demo-quest.dlg.greeting"
subject = "demo-quest"
speakers = ["Player", "Demo"]
label = "CANDIDATE"
sources = ["src.demo-guide#greeting", "src.demo-operator"]
era = "2007 guide; the Start-quest overlay is replaced by a menu."
implemented = ["scripts/quests/quest_demo/demo.rs2:1-9@abc1234"]
deviation_ref = "docs/research/deviations.md#dev-demo-quest-caption"
notes = "Demo."
+++
# A greeting.
[if the player has not started the quest]
Demo: Hello, <displayname>.
> 1. Hello.
    Player: Hello.
    [goto bye]
> 2. Go away.
    Player: Go away.
    Demo: Rude.
[end]

[label bye]
Demo: Goodbye.
"""


def sha_of(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode()).hexdigest()


def build(tmp: Path) -> Path:
    """A tree that passes the linter."""
    root = tmp / "vault"
    research = root / "docs/research"
    (research / "facts").mkdir(parents=True)
    (research / "subjects").mkdir()
    (research / "sample.txt").write_text("sample\n")
    (research / "deviations.md").write_text('# Deviations\n\n<a id="dev-demo-quest-caption"></a>\n\n## Demo deviation\n')
    (research / "legacy-allowlist.txt").write_text("# legacy\ndocs/research/deviations.md\n")
    (research / "subjects.toml").write_text(SUBJECTS)
    (research / "sources.toml").write_text(SOURCES.format(sha=sha_of("sample\n")))
    (research / "facts/demo-quest.toml").write_text(FACTS)
    (research / "subjects/demo-quest.md").write_text(NOTE)
    (research / "dialogue/demo-quest").mkdir(parents=True)
    (research / "dialogue/demo-quest/greeting.md").write_text(RECORD)
    return root


def lint(root: Path) -> tuple[int, str]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = research_lint.Linter(root, None).run()
    return code, buffer.getvalue()


def edit(root: Path, rel: str, old: str, new: str) -> None:
    path = root / rel
    text = path.read_text()
    assert old in text, f"test setup: '{old}' not in {rel}"
    path.write_text(text.replace(old, new, 1))


def rejects(tmp: Path, rel: str, old: str, new: str, expect: str) -> None:
    root = build(tmp)
    edit(root, rel, old, new)
    code, out = lint(root)
    assert code == 1, f"expected exit 1, got {code}\n{out}"
    assert expect in out, f"expected '{expect}' in output\n{out}"


FACTS_PATH = "docs/research/facts/demo-quest.toml"
SOURCES_PATH = "docs/research/sources.toml"
SUBJECTS_PATH = "docs/research/subjects.toml"
NOTE_PATH = "docs/research/subjects/demo-quest.md"
RECORD_PATH = "docs/research/dialogue/demo-quest/greeting.md"
DEVIATIONS_PATH = "docs/research/deviations.md"

UNKNOWN_RECORD = """\
+++
id = "demo-quest.dlg.greeting"
subject = "demo-quest"
speakers = ["Demo"]
label = "UNKNOWN"
searched = [{ date = 2026-11-03, checked = "guide and cache", result = "silent" }]
notes = "The greeting is not known."
+++
# No wording is known.
"""


def test_good_tree_passes(tmp_path: Path) -> None:
    code, out = lint(build(tmp_path))
    assert code == 0, out
    assert "0 errors" in out


def test_toml_syntax_error(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'label = "UNKNOWN"', 'label = "UNKNOWN', "TOML syntax error")


def test_bad_label(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'label = "VERIFIED"', 'label = "PROBABLY"', "label must be one of")


def test_bad_kind_status_rung(tmp_path: Path) -> None:
    rejects(tmp_path, SUBJECTS_PATH, 'kind = "quest"', 'kind = "thing"', "kind must be one of")
    rejects(tmp_path / "b", SUBJECTS_PATH, 'status = "active"', 'status = "paused"', "status must be one of")
    rejects(tmp_path / "c", SOURCES_PATH, 'rung = "cache"', 'rung = "rumour"', "rung must be one of")
    rejects(tmp_path / "d", SOURCES_PATH, 'status = "dead"', 'status = "gone"', "status must be one of")


def test_subject_id_must_be_kebab_case(tmp_path: Path) -> None:
    rejects(tmp_path, SUBJECTS_PATH, 'id = "demo-quest"', 'id = "Demo_Quest"', "kebab-case")


def test_duplicate_ids(tmp_path: Path) -> None:
    rejects(tmp_path, SUBJECTS_PATH, SUBJECTS, SUBJECTS + "\n" + SUBJECTS, "duplicate subject id")
    rejects(tmp_path / "b", SOURCES_PATH, 'id = "src.demo-guide"', 'id = "src.demo-cache"', "duplicate source id")
    rejects(tmp_path / "c", FACTS_PATH, 'id = "demo-quest.reward"', 'id = "demo-quest.start-npc"', "duplicate fact id")


def test_fact_id_prefix_must_match_file(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'id = "demo-quest.reward"', 'id = "other.reward"', "id must be 'demo-quest.<kebab-slug>'")


def test_fact_source_must_exist(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'sources = ["src.demo-guide"]', 'sources = ["src.nope#x"]', "unknown source 'src.nope'")


def test_conflict_source_must_exist(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'source = "src.demo-guide", value = 2', 'source = "src.ghost", value = 2', "unknown source 'src.ghost'")


def test_unknown_requires_searched(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'searched = [{ date = 2026-11-03, checked = "guide and cache", result = "silent" }]\n', "", "UNKNOWN needs 'searched'")


def test_unknown_must_not_have_value(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'claim = "The timer length."\n', 'claim = "The timer length."\nvalue = 12\n', "UNKNOWN must not carry a value")


def test_deviation_requires_deviation_ref(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'deviation_ref = "docs/research/deviations.md#dev-demo-quest-caption"\n', "", "DEVIATION needs deviation_ref")


def test_deviation_ref_must_exist_in_deviations_md(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, "#dev-demo-quest-caption", "#dev-demo-quest-nothing", "deviation_ref anchor 'dev-demo-quest-nothing' not found in docs/research/deviations.md")


def test_candidate_requires_era_and_verified_requires_source(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'era = "2007 guide; no later change known."\n', "", "CANDIDATE needs 'era'")
    rejects(tmp_path / "b", FACTS_PATH, 'sources = ["src.demo-cache#npc.pack:1"]', "sources = []", "VERIFIED needs at least one source")


def test_unregistered_facts_file(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/facts/stray.toml").write_text("")
    code, out = lint(root)
    assert code == 1 and "facts file is not registered" in out, out


def test_unregistered_subject_note(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/subjects/stray.md").write_text("# Stray\n")
    code, out = lint(root)
    assert code == 1 and "subject note is not registered" in out, out


def test_registered_path_must_exist(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / NOTE_PATH).unlink()
    code, out = lint(root)
    assert code == 1 and "registered note file" in out, out
    root2 = build(tmp_path / "b")
    (root2 / FACTS_PATH).unlink()
    code, out = lint(root2)
    assert code == 1 and "registered facts file" in out, out


def test_note_must_not_cite_missing_fact(tmp_path: Path) -> None:
    rejects(tmp_path, NOTE_PATH, "Start NPC `demo-quest.start-npc`.", "Start NPC `demo-quest.ghost`.", "unknown fact id 'demo-quest.ghost'")


def test_note_must_list_every_unknown(tmp_path: Path) -> None:
    rejects(tmp_path, NOTE_PATH, "- `demo-quest.timer`", "- nothing", "is not listed under '## Open questions'")


def test_note_needs_all_sections(tmp_path: Path) -> None:
    rejects(tmp_path, NOTE_PATH, "## Decisions and deviations", "## Decisions", "missing section '## Decisions and deviations'")


def test_new_markdown_outside_subjects_is_rejected(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/fresh-note-next-377.md").write_text("# New\n")
    code, out = lint(root)
    assert code == 1 and "new Markdown outside docs/research/subjects/" in out, out


def test_legacy_markdown_in_allowlist_is_accepted(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/old-note-377.md").write_text("# Old\n")
    (root / "docs/research/legacy-allowlist.txt").write_text("docs/research/deviations.md\ndocs/research/old-note-377.md\n")
    code, out = lint(root)
    assert code == 0, out


def test_stale_allowlist_entry_is_rejected(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/legacy-allowlist.txt").write_text("docs/research/deviations.md\ndocs/research/gone.md\n")
    code, out = lint(root)
    assert code == 1 and "stale entry 'docs/research/gone.md'" in out, out


def test_source_sha256_must_match_local_file(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/sample.txt").write_text("changed\n")
    code, out = lint(root)
    assert code == 1 and "sha256 does not match" in out, out


def test_unknown_keys_are_rejected(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'claim = "The reward is 1 QP."', 'claim = "The reward is 1 QP."\nclam = "typo"', "unknown key 'clam'")


def test_unknowns_tool_lists_searched_text(tmp_path: Path) -> None:
    root = build(tmp_path)
    groups = research_unknowns.collect(root, None)
    markdown = research_unknowns.render_markdown(groups)
    assert "demo-quest.timer" in markdown and "guide and cache" in markdown and "silent" in markdown
    assert "demo-quest.reward" not in markdown
    tsv = research_unknowns.render_tsv(groups).splitlines()
    assert tsv[0].split("\t")[:2] == ["subject", "fact_id"]
    assert len(tsv) == 2 and tsv[1].startswith("demo-quest\tdemo-quest.timer\t")


def test_content_paths_are_checked_when_a_content_root_is_given(tmp_path: Path) -> None:
    root = build(tmp_path)
    content = tmp_path / "content"
    content.mkdir()
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = research_lint.Linter(root, content).run()
    assert code == 1 and "content path 'scripts/quests/quest_demo' does not exist" in buffer.getvalue(), buffer.getvalue()
    (content / "scripts/quests/quest_demo").mkdir(parents=True)
    (content / "scripts/quests/quest_demo/demo.rs2").write_text("// demo\n")
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = research_lint.Linter(root, content).run()
    assert code == 0, buffer.getvalue()


def test_implemented_entries_must_have_a_valid_shape(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'value = "npc 1"\n', 'value = "npc 1"\nimplemented = ["not a path at all"]\n', "is not '<content path>[:line][@commit]'")


def test_git_ref_must_name_a_repo_and_commit(tmp_path: Path) -> None:
    rejects(tmp_path, SOURCES_PATH, 'status = "dead"', 'status = "local-only"\ngit_ref = "abc:file.md"\nsha256 = "' + "0" * 64 + '"', "git_ref must look like <repo>@<commit>:<path>")



def rejects_all(tmp: Path, rel: str, pairs: list[tuple[str, str]], expects: list[str]) -> None:
    """Apply several edits, then expect exit 1 and every message."""
    root = build(tmp)
    for old, new in pairs:
        edit(root, rel, old, new)
    code, out = lint(root)
    assert code == 1, f"expected exit 1, got {code}\n{out}"
    for expect in expects:
        assert expect in out, f"expected '{expect}' in output\n{out}"


def lint_with_content(root: Path, content: Path) -> tuple[int, str]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = research_lint.Linter(root, content).run()
    return code, buffer.getvalue()


def test_dialogue_record_is_accepted_and_its_script_path_is_checked(tmp_path: Path) -> None:
    root = build(tmp_path)
    content = tmp_path / "content"
    (content / "scripts/quests/quest_demo").mkdir(parents=True)
    code, out = lint_with_content(root, content)
    assert code == 1 and "implemented path 'scripts/quests/quest_demo/demo.rs2' does not exist" in out, out
    (content / "scripts/quests/quest_demo/demo.rs2").write_text("// demo\n")
    code, out = lint_with_content(root, content)
    assert code == 0 and "1 dialogue records" in out, out


def test_dialogue_directory_must_belong_to_a_registered_subject(tmp_path: Path) -> None:
    root = build(tmp_path)
    other = root / "docs/research/dialogue/other"
    other.mkdir()
    (other / "greeting.md").write_text(RECORD.replace("demo-quest.dlg", "other.dlg").replace('subject = "demo-quest"', 'subject = "other"'))
    code, out = lint(root)
    assert code == 1 and "dialogue directory 'other' belongs to no registered subject" in out, out


def test_dialogue_directory_holds_only_records(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / "docs/research/dialogue/demo-quest/notes.txt").write_text("stray\n")
    code, out = lint(root)
    assert code == 1 and "unexpected file under docs/research/dialogue/" in out, out
    root2 = build(tmp_path / "b")
    (root2 / "docs/research/dialogue/loose.md").write_text("# loose\n")
    code, out = lint(root2)
    assert code == 1 and "unexpected file under docs/research/dialogue/" in out, out


def test_dialogue_front_matter_is_checked(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, "+++\nid =", "id =", "the first line must be '+++'")
    rejects(tmp_path / "b", RECORD_PATH, "+++\n# A greeting.", "# A greeting.", "not closed by a second '+++'")
    rejects(tmp_path / "c", RECORD_PATH, 'label = "CANDIDATE"', 'label = "CANDIDATE', "front matter TOML syntax error")
    rejects(tmp_path / "d", RECORD_PATH, 'subject = "demo-quest"\n', 'subject = "demo-quest"\nclam = 1\n', "unknown key 'clam'")


def test_dialogue_id_and_subject_must_match_the_path(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, 'id = "demo-quest.dlg.greeting"', 'id = "demo-quest.dlg.hello"', "id must be 'demo-quest.dlg.greeting'")
    rejects(tmp_path / "b", RECORD_PATH, 'subject = "demo-quest"\n', 'subject = "other"\n', "subject must be 'demo-quest'")


def test_dialogue_ids_are_unique_across_facts_and_records(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'id = "demo-quest.reward"', 'id = "demo-quest.dlg.greeting"', "duplicate id")
    root = build(tmp_path / "b")
    (root / "docs/research/dialogue/demo-quest/hello.md").write_text(RECORD)
    code, out = lint(root)
    assert code == 1 and "duplicate id" in out, out


def test_dialogue_label_and_source_rules(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, 'label = "CANDIDATE"', 'label = "PROBABLY"', "label must be one of")
    rejects(tmp_path / "b", RECORD_PATH, '"src.demo-guide#greeting"', '"src.ghost#greeting"', "unknown source 'src.ghost'")
    rejects_all(tmp_path / "c", RECORD_PATH, [('label = "CANDIDATE"', 'label = "VERIFIED"'), ('sources = ["src.demo-guide#greeting", "src.demo-operator"]', "sources = []")], ["VERIFIED needs at least one source"])
    rejects(tmp_path / "d", RECORD_PATH, 'era = "2007 guide; the Start-quest overlay is replaced by a menu."\n', "", "CANDIDATE needs 'era'")
    rejects_all(tmp_path / "e", RECORD_PATH, [('label = "CANDIDATE"', 'label = "DEVIATION"'), ('deviation_ref = "docs/research/deviations.md#dev-demo-quest-caption"\n', "")], ["DEVIATION needs deviation_ref"])


def test_unknown_record_needs_searched_and_carries_no_wording(tmp_path: Path) -> None:
    rejects_all(tmp_path, RECORD_PATH, [('label = "CANDIDATE"', 'label = "UNKNOWN"')], ["UNKNOWN needs 'searched'", "UNKNOWN must not carry wording"])


def test_record_without_wording_is_rejected(tmp_path: Path) -> None:
    root = build(tmp_path)
    head = RECORD.split("+++\n# A greeting.")[0]
    (root / RECORD_PATH).write_text(head + "+++\n# Only a comment.\n")
    code, out = lint(root)
    assert code == 1 and "the body holds no wording" in out, out


def test_dialogue_deviation_ref_must_name_an_existing_anchor(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, "#dev-demo-quest-caption", "#dev-demo-quest-nothing", "deviation_ref anchor 'dev-demo-quest-nothing' not found")
    rejects(tmp_path / "b", FACTS_PATH, "#dev-demo-quest-caption", "#Demo deviation", "deviation_ref must look like")


def test_speakers_must_match_the_body(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, 'speakers = ["Player", "Demo"]', 'speakers = ["Player"]', "speaker 'Demo' is not listed in 'speakers'")
    rejects(tmp_path / "b", RECORD_PATH, 'speakers = ["Player", "Demo"]', 'speakers = ["Player", "Demo", "Ghost"]', "speaker 'Ghost' is listed but never speaks")
    rejects(tmp_path / "c", RECORD_PATH, 'speakers = ["Player", "Demo"]', 'speakers = "Demo"', "'speakers' must be a non-empty list")


def test_dialogue_body_must_match_the_grammar(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, "    Demo: Rude.", "    rude line", "does not match the dialogue grammar")
    rejects(tmp_path / "b", RECORD_PATH, "    Demo: Rude.", "      Demo: Rude.", "indent must be a multiple of 4 spaces")
    rejects(tmp_path / "c", RECORD_PATH, "    Demo: Rude.", "\tDemo: Rude.", "tab character")
    rejects(tmp_path / "d", RECORD_PATH, "Demo: Goodbye.", "Demo: Goodbye. ", "trailing whitespace")
    rejects(tmp_path / "e", RECORD_PATH, "[goto bye]", "[jump bye]", "unknown directive")
    rejects(tmp_path / "f", RECORD_PATH, "> 1. Hello.", ">1 Hello.", "option line must look like")


def test_dialogue_options_branches_and_indent(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, "> 2. Go away.", "> 3. Go away.", "option number 3 should be 2")
    rejects(tmp_path / "b", RECORD_PATH, "> 1. Hello.\n    Player: Hello.\n    [goto bye]\n", "> 1. Hello.\n", "option has no branch")
    rejects(tmp_path / "c", RECORD_PATH, "Demo: Hello, <displayname>.\n", "Demo: Hello, <displayname>.\n    Demo: Deeper.\n", "indent grows by one level only")
    rejects(tmp_path / "d", RECORD_PATH, "> 1. Hello.", "> 2. Hello.", "the first option of a menu must be number 1")


def test_dialogue_conditions_labels_and_jumps(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, "[end]\n", "", "[if] is not closed by [end]")
    rejects(tmp_path / "b", RECORD_PATH, "Demo: Goodbye.\n", "Demo: Goodbye.\n[end]\n", "[end] has no open [if] at this indent")
    rejects(tmp_path / "c", RECORD_PATH, "[goto bye]", "[goto nowhere]", "[goto nowhere] names no [label] in this file")
    rejects(tmp_path / "d", RECORD_PATH, "[label bye]\n", "[label bye]\nDemo: Hi.\n[label bye]\n", "duplicate label 'bye'")
    rejects(tmp_path / "e", RECORD_PATH, "[label bye]", "[label Bye Bye]", "unknown directive")


def test_fact_dialogue_must_name_existing_records(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'dialogue = ["demo-quest.dlg.greeting"]', 'dialogue = ["demo-quest.dlg.ghost"]', "dialogue names unknown record 'demo-quest.dlg.ghost'")
    rejects(tmp_path / "b", FACTS_PATH, 'dialogue = ["demo-quest.dlg.greeting"]', "dialogue = []", "'dialogue' must be a non-empty list")


def test_dialogue_implemented_entries_must_have_a_valid_shape(tmp_path: Path) -> None:
    rejects(tmp_path, RECORD_PATH, 'implemented = ["scripts/quests/quest_demo/demo.rs2:1-9@abc1234"]', 'implemented = ["not a path"]', "is not '<content path>[:first[-last]][@commit]'")
    rejects(tmp_path / "b", RECORD_PATH, ":1-9@abc1234", ":9-1@abc1234", "empty or backwards line range")
    rejects(tmp_path / "c", RECORD_PATH, 'implemented = ["scripts/quests/quest_demo/demo.rs2:1-9@abc1234"]', 'implemented = "demo.rs2"', "'implemented' must be a non-empty list")


def test_note_must_name_existing_dialogue_records_and_list_unknown_ones(tmp_path: Path) -> None:
    rejects(tmp_path, NOTE_PATH, "Greeting `demo-quest.dlg.greeting`.", "Greeting `demo-quest.dlg.ghost`.", "references unknown dialogue record 'demo-quest.dlg.ghost'")
    root = build(tmp_path / "b")
    (root / RECORD_PATH).write_text(UNKNOWN_RECORD)
    code, out = lint(root)
    assert code == 1 and "UNKNOWN dialogue record 'demo-quest.dlg.greeting' is not listed under '## Open questions'" in out, out
    edit(root, NOTE_PATH, "- `demo-quest.timer`", "- `demo-quest.timer`\n- `demo-quest.dlg.greeting`")
    code, out = lint(root)
    assert code == 0, out


def test_operator_source_rules(tmp_path: Path) -> None:
    rejects(tmp_path, SOURCES_PATH, "published = 2026-09-08\n", "", "an operator source needs 'published'")
    rejects(tmp_path / "b", SOURCES_PATH, 'rung = "operator"\nstatus = "local-only"\nlocal_path = "docs/research/sample.txt"', 'rung = "operator"\nstatus = "dead"\nurl = "https://example.invalid/op"', "an operator source must have status 'local-only'")
    rejects(tmp_path / "c", SOURCES_PATH, 'rung = "operator"\nstatus = "local-only"\nlocal_path = "docs/research/sample.txt"', 'rung = "operator"\nstatus = "local-only"', "an operator source needs local_path or git_ref")


def test_operator_only_evidence_is_at_most_candidate(tmp_path: Path) -> None:
    rejects(tmp_path, FACTS_PATH, 'sources = ["src.demo-cache#npc.pack:1"]', 'sources = ["src.demo-operator"]', "VERIFIED cannot rest on operator sources alone")
    rejects_all(tmp_path / "b", RECORD_PATH, [('label = "CANDIDATE"', 'label = "VERIFIED"'), ('sources = ["src.demo-guide#greeting", "src.demo-operator"]', 'sources = ["src.demo-operator"]')], ["VERIFIED cannot rest on operator sources alone"])
    root = build(tmp_path / "c")
    edit(root, FACTS_PATH, 'sources = ["src.demo-guide"]\nera', 'sources = ["src.demo-operator"]\nera')
    code, out = lint(root)
    assert code == 0, out


def test_deviation_anchors_must_be_well_formed_unique_and_named_after_a_subject(tmp_path: Path) -> None:
    anchor = '<a id="dev-demo-quest-caption"></a>'
    rejects(tmp_path, DEVIATIONS_PATH, anchor, anchor + '\n<a id="dev-demo-quest-caption"></a>', "duplicate anchor id")
    rejects(tmp_path / "b", DEVIATIONS_PATH, anchor, anchor + '\n<a id="dev-nosuch-thing"></a>', "anchor id must start with dev-<registered subject id>-")
    rejects(tmp_path / "c", DEVIATIONS_PATH, anchor, anchor + '\n<a id="dev-Bad_Id"></a>', "anchor id must look like dev-<subject>-<slug>")


def test_unknowns_tool_lists_unknown_dialogue_records(tmp_path: Path) -> None:
    root = build(tmp_path)
    (root / RECORD_PATH).write_text(UNKNOWN_RECORD)
    markdown = research_unknowns.render_markdown(research_unknowns.collect(root, None))
    assert "demo-quest.dlg.greeting" in markdown and "The greeting is not known." in markdown and "guide and cache" in markdown, markdown


DRIFT_SCRIPT = """\
[opnpc1,demo]
~chatnpc("<p,happy>Hello, <displayname>.");   // greeting
// ~chatnpc("<p,happy>Commented out.");
def_int $o = ~p_choice2("Hello.", 1, "Go away.", 2);
~chatplayer("<p,neutral>Hello.");
~chatnpc("<p,angry>Goodbye|forever.");
~chatnpc("<p,quiz>Extra line only in the script.");
~chatnpc_specific("Demo", demo, "<p,sad>Dear <text_gender("sir", "madam")>, hello again");
mes("A game message.");
"""


def run_drift(root: Path, content: Path, *extra: str) -> tuple[int, str]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = research_dialogue_check.main(["--root", str(root), "--content-root", str(content), *extra])
    return code, buffer.getvalue()


def test_dialogue_drift_check_reports_both_directions_and_exits_zero(tmp_path: Path) -> None:
    root = build(tmp_path)
    content = tmp_path / "content"
    script = content / "scripts/quests/quest_demo/demo.rs2"
    script.parent.mkdir(parents=True)
    script.write_text(DRIFT_SCRIPT)
    code, out = run_drift(root, content)
    assert code == 0, out
    record_part, _, script_part = out.partition("in the script, not in the record:")
    assert "Hello, {name}." not in out  # matched: tags and the displayname token are normalised
    assert "Rude." in record_part and "Go away." in record_part and "Goodbye." in record_part
    assert "Goodbye forever." in script_part and "Extra line only in the script." in script_part
    assert "Dear {sir/madam}, hello again" in script_part
    assert "Commented out" not in out and "A game message." not in out
    assert "summary: 1 records compared" in out
    code, out = run_drift(root, content, "--messages")
    assert code == 0 and "[game]" in out and "A game message." in out, out


def test_dialogue_drift_check_honours_line_ranges(tmp_path: Path) -> None:
    root = build(tmp_path)
    edit(root, RECORD_PATH, "demo.rs2:1-9@abc1234", "demo.rs2:3-5@abc1234")
    content = tmp_path / "content"
    script = content / "scripts/quests/quest_demo/demo.rs2"
    script.parent.mkdir(parents=True)
    script.write_text(DRIFT_SCRIPT)
    code, out = run_drift(root, content)
    assert code == 0, out
    assert "in the script, not in the record:" not in out  # the lines outside the range 3-5 are not read
    assert "Extra line only in the script." not in out


def test_dialogue_drift_check_counts_a_different_box_split_as_no_drift(tmp_path: Path) -> None:
    root = build(tmp_path)
    edit(root, RECORD_PATH, "Demo: Goodbye.", "Demo: Goodbye forever.")
    content = tmp_path / "content"
    script = content / "scripts/quests/quest_demo/demo.rs2"
    script.parent.mkdir(parents=True)
    script.write_text(DRIFT_SCRIPT.replace('~chatnpc("<p,angry>Goodbye|forever.");', '~chatnpc("<p,angry>Goodbye");\n~chatnpc("<p,angry>forever.");'))
    code, out = run_drift(root, content)
    assert code == 0, out
    assert "matched across a different box split 1" in out, out
    assert "Goodbye forever." not in out.replace("matched across a different box split", "")


def test_dialogue_check_reads_nested_quotes_and_unreadable_calls(tmp_path: Path) -> None:
    calls = research_dialogue_check.find_calls('~chatnpc("<p,happy>Certainly <text_gender("sirrah", "milady")>! Yes.");\n~chatnpc($variable);\n')
    items, unreadable = research_dialogue_check.script_items(calls, "x.rs2", 1, None, False)
    assert [i.text for i in items] == ["Certainly {sirrah/milady}! Yes."]
    assert unreadable == 1


def test_dialogue_check_ignores_a_missing_implemented_field(tmp_path: Path) -> None:
    root = build(tmp_path)
    edit(root, RECORD_PATH, 'implemented = ["scripts/quests/quest_demo/demo.rs2:1-9@abc1234"]\n', "")
    content = tmp_path / "content"
    content.mkdir()
    code, out = run_drift(root, content)
    assert code == 0 and "0 records compared" in out and "demo-quest.dlg.greeting" in out, out



def test_unknowns_tool_json_and_html_scrub_local_paths(tmp_path: Path) -> None:
    import json
    root = build(tmp_path)
    home_p = "/" + "Users/alice/local.txt"
    vol_p = "/" + "Volumes/scratch/log.txt"
    secret_p = "/" + "Users/alice/secret.rs2"
    edit(
        root,
        FACTS_PATH,
        'claim = "The timer length."',
        f'claim = "The timer length."\nnotes = "Checked {home_p} and {vol_p}."\nimplemented = ["scripts/demo.rs2:10", "{secret_p}"]',
    )
    open_groups = research_unknowns.collect(root, None, research_unknowns.allowed_labels("open"))
    payload = json.loads(research_unknowns.render_json(open_groups))
    assert payload["schema"] == "fairy-ring.accuracy-gaps.v1"
    assert payload["by_label"]["UNKNOWN"] >= 1 and payload["by_label"]["CANDIDATE"] >= 1
    raw_json = research_unknowns.render_json(open_groups)
    assert home_p not in raw_json and vol_p not in raw_json and secret_p not in raw_json
    assert "scripts/demo.rs2:10" in raw_json
    html_doc = research_unknowns.render_html(open_groups)
    assert "Open Accuracy Gaps" in html_doc and home_p not in html_doc and vol_p not in html_doc

def _run_all() -> int:
    failures = 0
    names = sorted(n for n in globals() if n.startswith("test_"))
    for name in names:
        tmp = Path(tempfile.mkdtemp(prefix="research-tools-"))
        try:
            globals()[name](tmp)
            print(f"PASS {name}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL {name}: {exc}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{len(names) - failures}/{len(names)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(_run_all())
