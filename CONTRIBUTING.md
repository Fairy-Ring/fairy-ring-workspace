# Contributing — Fairy Ring

Thank you for helping preserve **RuneScape 2 revision 377** (~2 May 2006).

**Brand:** **Fairy Ring** is an independent open-source project derived from Lost City / LostCityRS work (`NOTICE.md`, Decision 009). It is **not** official Lost City and is **not** endorsed by Jagex Ltd. Never push or open pull requests against `LostCityRS/*`.

## Honest disclaimer

We **do not claim** that the current 377 world is period-perfect or complete. Playable beta content still carries explicitly labelled `UNKNOWN` engineering defaults and `CANDIDATE` 2007-base fallbacks. Humans and coding agents both make mistakes — our process keeps every gap visible so anyone can help narrow it with evidence.

## Everyone is welcome (humans & coding agents)

We evaluate issues and PRs on **evidence, correctness, and falsifiable tests**, not on whether a human or a coding agent drafted them.

If you are pointing a coding agent at Fairy Ring:
1. Send it to the right repository below — each repo carries its own concise `AGENTS.md` and structured GitHub templates.
2. Point it at a specific gap in [Open Accuracy Gaps](https://fairy-ring.github.io/gaps.html) (`gaps.json`) or a specific in-game `::bug` report.

## Where to file issues and PRs

| Repository | Scope | Best issues / PRs |
|---|---|---|
| [**`FR-content`**](https://github.com/Fairy-Ring/FR-content) | Quests, NPCs, items, RuneScript gameplay, dialogues, skills, minigames, compiled tests | In-game `::bug` reports, 2006 historical evidence (no coding required), 377 cache/interface polish, targeted RuneScript PRs |
| [**`FR-engine`**](https://github.com/Fairy-Ring/FR-engine) | Server cycle, rev-377 protocol, RuneScript compiler/LSP, packer, collision/regions | Client-Java 377 packet parity, compiler/packer bugs, runtime primitives |
| [**`FR-client-ts`**](https://github.com/Fairy-Ring/FR-client-ts) | Pure 1:1 Client-Java 377 → TypeScript browser client | Java 377 parity bugs (strict purity fence: **no bot or harness hooks**) |
| **`fairy-ring-workspace`** | Process docs, authenticity stance, decisions, runbooks | Scoped research context requests & doc fixes |

## Review & merge policy (honest expectations)

- **Issues** (reproducible bugs, dated 2006 sources, and 377 cache/interface observations) are always welcome.
- **Pull requests** are welcome as concrete proposals. Review and merge are **best-effort** — small, well-cited PRs with a compiled test that **fails before the fix and passes after** are fastest to merge.
- **Beta saves will be wiped** before anything is final; do not add save-migration code.

## Accuracy & verification bar

- **Labels:** `VERIFIED` (pre-2 May 2006 source or authentic 377 cache/Java client), `CANDIDATE` (cited Lost City branch or history-checked OSRS 2007-base), `UNKNOWN` (explicit engineering default), `DEVIATION` (maintainer-approved departure in `docs/research/deviations.md`).
- **No invented 2006 dialogue** and no verbatim post-rewrite OSRS/RS3 text.
- **Byte-identical 377 client cache:** `FR-content` builds must keep exact `client/config` and `versionlist` SHA-256s unchanged (see `FR-content/AGENTS.md`).
- **Clean repos:** never commit OpenRS2 cache blobs, generated `pack/` outputs, `.env`, keys, local machine paths, or wiki-API `user`/`comment` metadata.

## License

Source scripts and docs in this workspace are under [LICENSE](LICENSE) (MIT) unless noted otherwise. Jagex game assets are not covered by MIT; see [NOTICE.md](NOTICE.md).
