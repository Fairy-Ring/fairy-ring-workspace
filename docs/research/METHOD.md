Status: Accepted
Date: 2026-11-03

# How research is recorded

This file owns the rules for recording research in the vault. `AGENTS.md` owns the labels (VERIFIED, CANDIDATE, UNKNOWN, DEVIATION) and the source ladder. `docs/research/authenticity-stance.md` owns the policy behind them. `docs/research/deviations.md` owns the list of deviations. This file does not restate them.

The unit of knowledge is a **subject**. Each subject has one note (reasoning), one facts file (machine-readable claims), any number of dialogue records (the wording of conversations) and rows in one shared sources registry. Git is the history. Files hold current text only.

## Files

| Path | Holds |
|---|---|
| `docs/research/subjects.toml` | The subject registry. |
| `docs/research/subjects/<subject>.md` | Reasoning and narrative for one subject. |
| `docs/research/facts/<subject>.toml` | The facts of one subject. |
| `docs/research/dialogue/<subject>/<slug>.md` | One dialogue record: the wording of one conversation (see Dialogue records). |
| `docs/research/sources.toml` | Every source any fact or dialogue record cites. |
| `docs/research/legacy-allowlist.txt` | Old Markdown notes that may stay until they are converted. It only shrinks. |

Do not add any other Markdown under `docs/research/`. The linter rejects it. The only Markdown that is legal there is this file, the subject notes, the dialogue records and the old notes in `legacy-allowlist.txt`.

## Subjects

A subject is one thing the project builds or studies: a quest, a skill, an area, an engine system. It has an `id` in kebab-case. The registry row names the `kind` (quest, miniquest, skill, minigame, area, system, engine, client, tooling), the `content_paths` in the content repository, the `note`, the `facts` file and a `status` (active or archived).

Add a subject only when all of these are true:

1. The thing has its own implementation path or its own open question.
2. No registered subject already covers it. Merge into the existing subject when in doubt.
3. The row, the note and the facts file arrive in the same commit.

The paths are fixed: the note is `docs/research/subjects/<id>.md` and the facts file is `docs/research/facts/<id>.toml`. Set `status = "archived"` when the subject is finished. Do not delete it.

## What enters the repository

Session output does not enter `docs/`. This covers reports, logs, hop notes, receipts, screenshots, run narratives and plans of work. It goes to the evidence root (the archived evidence report (`<request-id>/`)).

Only edits to a subject's files enter `docs/research/`: its note, its facts file, its dialogue records, `sources.toml` and `subjects.toml`. The deviations ledger changes only through its own rules (see Deviation anchors). A session that learns something new edits those files. The session report links the commit.

Existing reports and plans stay where they are. A fact may cite one as a source (see Sources). Its narrative is not copied.

## The subject note

The note has the sections `## Scope`, `## Current understanding`, `## Decisions and deviations` and `## Open questions`. It gives reasoning. It names facts and dialogue records by id in backticks (for example `` `haunted-mine.release-date` `` and `` `haunted-mine.dlg.zealot-talk` ``). It does not restate values or wording. Every UNKNOWN fact and every UNKNOWN dialogue record of the subject appears under Open questions. The linter checks that every id the note names exists, and that every UNKNOWN item is listed.

## Facts

A fact is one `[[fact]]` table in `docs/research/facts/<subject>.toml`.

| Key | Rule |
|---|---|
| `id` | `<subject>.<kebab-slug>`. Unique. Never reuse an id for a different claim. |
| `claim` | One sentence that can be true or false. |
| `value` | The value (text, number, list or table). Required unless the label is UNKNOWN. Forbidden for UNKNOWN. |
| `label` | VERIFIED, CANDIDATE, UNKNOWN or DEVIATION. |
| `sources` | Source ids. Add a locator after `#` (a file and line, a pack key, a section). VERIFIED and CANDIDATE need at least one. VERIFIED cannot rest on operator sources alone (see Sources). |
| `era` | Required for CANDIDATE. State the basis, the era adjustment (what later change was subtracted) and the uncertainty. Optional elsewhere. |
| `implemented` | Optional. Where the content implements the fact (see Implementation pointers). |
| `searched` | Required for UNKNOWN (see Searches that found nothing). |
| `conflicts` | Optional. The rejected values (see Conflicts). |
| `deviation_ref` | Required for DEVIATION. Optional for any other label: use it when the deviations ledger has a row for the same difference. `docs/research/deviations.md#dev-<subject>-<slug>`. The anchor must exist in that file (see Deviation anchors). |
| `dialogue` | Optional. Ids of the dialogue records that hold the wording this fact is about (see Dialogue records). The records must belong to the same subject. |
| `notes` | Optional. Short. |

Write a live proof as a fact when it changes what we believe or what is safe to claim. Give the run id, the account or hash, the pinned revisions and the disclosed fixtures in `value` or `era`. A passed proof is VERIFIED for the product behavior. It never raises a historical claim above CANDIDATE.

## Sources

A source is one `[[source]]` table in `docs/research/sources.toml`. Register every URL, archive capture, retained artifact, pack file, report and legacy note that a fact cites.

| Key | Rule |
|---|---|
| `id` | `src.<kebab-slug>`. Unique. |
| `title` | Plain title. |
| `url`, `archive_url` | `live` and `dead` sources need `url`. `archived-only` needs `archive_url`. |
| `published` | A date or a revision. For a capture, the capture date. |
| `rung` | One of cache, java-client, period-media, official-dated, lc-branch, early-2007, modern-wiki, operator, other. Pick the rung of the source as it exists, not the rung you hope it supports. `operator` is not on the ladder in `AGENTS.md`: see Operator sources. |
| `retrieved` | The date you read it (YYYY-MM-DD). |
| `local_path` | A retained file in this repository. Needs `sha256`. The linter checks the hash. |
| `git_ref` | `<repo>@<commit>:<path>` for a file read at a pinned commit (repo: vault, content, engine, client-java, client-ts). Needs `sha256` of the blob. The linter checks it when the repository is present. |
| `sha256` | Hash of the retained artifact. Needed with `local_path` or `git_ref`. Also record it for a retained artifact kept on the evidence disk. |
| `status` | `live`, `dead`, `archived-only` or `local-only`. `local-only` needs `local_path` or `git_ref`. |
| `notes` | Retrieval limits, what the source does not say, and where retained raw copies live. |

A dead link or a search snippet does not verify old contents. Register a dead source with `status = "dead"` and say what it was supposed to hold.

Reports and plans are evidence snapshots. Cite them as `local-only` sources with `local_path`. Legacy research notes that this method replaces are cited with `git_ref`, so a later deletion loses nothing.

### Operator sources

An operator source records what the operator remembers about how the game behaved. It is a recollection, not a retained primary source. Register it with `rung = "operator"`, `published` (the date of the statement), `status = "local-only"` and a `local_path` or `git_ref` that keeps the words of the statement (a note, a report or a message copy). Quote the statement in `notes`.

A fact or dialogue record that cites only operator sources is UNKNOWN (operator 2026-11-17; before that date it was "at most CANDIDATE", and records written under the old rule are relabelled in one pass). Say in `era` that it is the operator's guess or recollection and that the operator is the only evidence. When a period source later backs the statement the label can become VERIFIED, and when Old School behavior backs it, CANDIDATE: cite both sources and decide the label again. The linter rejects VERIFIED for an operator-only record today; rejecting CANDIDATE comes with the relabelling pass.

## Searches that found nothing

For archive search procedures, see [Finding period sources](../runbooks/period-source-search.md).

Record a failed search on the UNKNOWN fact, in `searched`. Each entry has:

- `date`: when you looked.
- `checked`: what you checked. Name the queries, the URLs, the archive routes and the local corpus you used.
- `result`: what came back (silent, HTTP 403, no snapshot, snippet only).
- `sources` (optional): ids of dead or partial sources you registered.

Register every dead URL as a source with `status = "dead"` or `"archived-only"`. Then no later session chases it again. Reopen a search only with a new lead (a new source class, a new archive route, a new date range). Add a new `searched` entry for the new attempt. Do not edit the old entries.

An UNKNOWN fact never carries a value. If a product default exists, name it in `notes` and state that it is not a source-backed value.

## From UNKNOWN to CANDIDATE or VERIFIED

1. Find a source on the ladder in `AGENTS.md`. Register it.
2. Change the label in the same edit. Remove nothing else from the fact: keep the `searched` entries as the history of the search.
3. Add `value` and `sources`.
4. Use CANDIDATE when the source needs an era adjustment or is an inference (later guide, 2007 base, neighbouring revision). Fill `era`.
5. Use VERIFIED only when a cited source directly supports the claim. State its revision or date and its limits in `era` or `notes`.
6. If the new source disagrees with an older one, follow the Conflicts rule.
7. Update the subject note. Remove the id from Open questions.

Going back is also legal. Evidence that fails review turns a CANDIDATE back into UNKNOWN or into a fact with a conflict entry. Say why in the commit message.

## Conflicts

Keep the newest evidence-backed value in `value`. Move the other values into `conflicts`. Each entry has the rejected `value`, its `source` and a short `note` that says why it lost. A conflict never hides inside prose. When two values have equal standing, keep both as separate facts and say so in the note.

## Implementation pointers

`implemented` lists where the content implements the fact. Each entry is one of:

- `<content path>`, `<content path>:<line>` or `<content path>:<first>-<last>`, optionally followed by `@<commit>` (the content commit the line numbers belong to). The path is relative to the content repository.
- `commit:<sha>` when the change has no stable file position.

Pin a commit whenever you give a line number. The linter checks that the path exists when it can see the content repository.

## Dialogue records

A dialogue record holds the wording of one conversation: what each speaker says, the menus and the branches. It holds the wording that we believe, with later changes subtracted. It exists before the script is written and after. The script implements the record. The record does not describe the script. Compare them with the drift check (see Running the tools).

The file is `docs/research/dialogue/<subject>/<slug>.md`. `<subject>` is a registered subject id. `<slug>` is kebab-case. The file has TOML front matter between two `+++` lines, then the body.

| Key | Rule |
|---|---|
| `id` | `<subject>.dlg.<slug>`. Unique among all facts and records. |
| `subject` | The subject id. It must equal the directory name. |
| `speakers` | List of every speaker the body uses, no more and no fewer (an UNKNOWN record may list speakers it does not show). `Player` is the player. `Game` is a game message, not spoken by a character. Any other name is the name in the chat header. |
| `label` | VERIFIED, CANDIDATE, UNKNOWN or DEVIATION. One label for the whole record. Split a conversation whose parts have different labels into two records. |
| `sources` | Source ids with an optional locator after `#`. VERIFIED and CANDIDATE need at least one. VERIFIED cannot rest on operator sources alone. |
| `era` | Required for CANDIDATE. State the basis, the era adjustment (the later changes you subtracted, and the lines you changed to do it) and the uncertainty. |
| `implemented` | Optional. A list of content script entries (see below). |
| `searched` | Required for UNKNOWN. Same entries as on a fact. |
| `deviation_ref` | Required for DEVIATION. Optional otherwise. Same rule as on a fact. |
| `notes` | Optional. Short. |

The label rules are those of a fact. UNKNOWN means the wording is not known: the body holds comments only, because the method never invents wording. Every other label needs at least one line of wording.

### Body grammar

The body is plain text. Every line is one of these forms. The linter rejects any other line.

| Line | Form |
|---|---|
| Speech | `Speaker: text`. The speaker name starts with a capital letter and uses letters, digits, spaces, `.`, `'` and `-`. The text is not empty. |
| Option | `> N. text`. N counts from 1 inside one menu. The text is the caption of the option. |
| Branch | The lines of an option, indented 4 spaces more than the option. A branch can hold options. Every option needs a branch. |
| Condition | `[if <condition>]` and `[end]`. The condition is free text. There is no else: write a second `[if]`. The `[end]` stands at the indent of its `[if]`, and an `[if]` closes before its branch ends. |
| Label | `[label <name>]`. The name uses lowercase letters, digits, `-` and `_`, and starts with a letter. It is unique in the file. |
| Jump | `[goto <name>]`. The label must exist in the same file. |
| Comment | `# text`. Use it for actions, menu titles and era notes. |
| Blank | An empty line. |

No line has trailing white space or a tab. Indent only with spaces, in steps of 4. A line indents deeper only directly under an option.

Read the body from top to bottom. A menu offers its options and the player takes one. A branch ends the conversation unless its last line is `[goto]`. A condition block runs when the condition holds. A record with several separate scenes (talk once, talk again, fail) writes each scene as its own `[if <when>]` block. A `[label]` section runs only when a `[goto]` jumps to it.

Write the text as it appears in the chat box. Where the source wraps one sentence over two rows, join the rows into one line. Write the player's name as `<displayname>`, the tag the scripts use. Where the script chooses by gender with `<text_gender("a", "b")>`, write the tag the same way when the source gives both variants. When the source gives one variant, write that variant, and say in `era` that the other is not known. Write a menu option with the caption the player sees. Where the source shows a Start-quest overlay, write its player lines as menu captions and say so in `era`.

### Implementation entries

`implemented` lists the content scripts that implement the record. Each entry is `<content path>`, `<content path>:<first>` or `<content path>:<first>-<last>`, optionally followed by `@<commit>`. Without a line number the whole file counts. With `:<first>` the script counts from that line to the end of the file. With `:<first>-<last>` only those lines count. Use a range to cut one conversation out of a file that holds several. Pin a commit whenever you give a line number. The linter checks that each path is a file when it can see the content repository.

### Drift check

`scripts/research_dialogue_check.py --content-root <dir>` compares each record that has `implemented` with its scripts. It reports only. It always exits 0 after a normal run, and it is not part of the linter.

It reads these calls in the script: `~chatnpc`, `~chatplayer`, `~chatnpc_specific` (the third argument), the option captions of `~p_choice2` to `~p_choice5` (and of the `_header` forms; the header text is ignored). With `--messages` it also reads `mes` and `~mesbox` as `Game` lines. A call whose text is not a string literal cannot be read. The tool counts those calls and says so.

It compares the lines in four classes: NPC speech, player speech, options and (with `--messages`) game messages. Before it compares, it makes both sides alike: `<displayname>` becomes one fixed token, a `<text_gender("a", "b")>` tag keeps both variants, every other `<...>` tag is removed, `|` becomes a space, curly quotes become straight quotes and runs of white space become one space. It compares the set of distinct lines, not their order. If two chat boxes on one side say the same words as one box on the other, the tool counts that as a different box split, not as drift. It then lists the record lines that the script lacks and the script lines that the record lacks.

A difference is a question, not an error. The script may be wrong, the record may be wrong, or the project may have chosen the difference on purpose. In that case, name the ledger row in `deviation_ref`.

## Deviation anchors

Each row or section of `docs/research/deviations.md` that concerns a registered subject has a stable anchor. The anchor is `<a id="dev-<subject>-<slug>"></a>`. In a table row, put it at the start of the first cell. Before a heading, put it on a line of its own and leave one blank line after it. The id uses lowercase letters, digits and `-`, starts with `dev-` and a registered subject id, and is unique in the file. Do not change an id once a fact or record names it. Edit the row text instead.

A fact or record names a row with `deviation_ref = "docs/research/deviations.md#dev-<subject>-<slug>"`. The linter checks that the anchor exists. Rows that concern a subject that is not registered yet have no anchor. Add the anchor when the subject is registered.

## Legacy notes

The notes that exist before this method stay legal through `legacy-allowlist.txt`, which never grows. Converting a subject:

1. Write its facts, note and dialogue records; run the linter.
2. Prove coverage: one row per labeled line (any line containing VERIFIED, CANDIDATE, UNKNOWN or DEVIATION) in the subject's source notes, mapped to the fact that states that line's content, or dropped with one reason: `duplicate:<fact>` (the fact already states it), `process-only` (only about how a test or session ran), `superseded:<fact or source>` (newer evidence replaces it), or `other-subject:<subject>`. A mapping must be checked line by line; a keyword or filename match is not a mapping. A cache or map fact inside a test instruction (an NPC id, a coordinate, a loc) is not process-only: record it as a fact or keep the note.
3. An independent review samples the coverage rows and spot-checks facts before anything is deleted.
4. Delete a note only when all its labeled lines map or drop with the first three reasons, it has at least one labeled line, and no live file (script, tool, current document) depends on it; then remove its line from the allowlist. Notes with `other-subject` lines or without labeled lines stay until their remaining content is converted.

## Running the tools

```
python3 scripts/research_lint.py                        # exit 1 on any error
python3 scripts/research_lint.py --content-root DIR     # also check content paths, implemented paths and pinned blobs
python3 scripts/research_unknowns.py                    # Markdown list of every UNKNOWN fact and record, grouped by subject
python3 scripts/research_unknowns.py --format tsv       # same, as TSV
python3 scripts/research_unknowns.py --subject <id>
python3 scripts/research_dialogue_check.py --content-root DIR   # report drift between records and scripts (exit 0)
python3 scripts/research_dialogue_check.py --content-root DIR --record <id> --messages
python3 scripts/test_research_tools.py                  # tests (also collected by pytest)
```

The tools need Python 3.11 or later. They start a newer interpreter when the default one is older.

Run the linter before every commit that touches `docs/research/`. The orchestrator runs it before every push of the documents repository.
