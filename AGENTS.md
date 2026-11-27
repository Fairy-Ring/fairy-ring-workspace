# Agent Entrypoint — Fairy Ring Workspace (Revision 377)

> **Public contributor surface.** The maintainer vault keeps internal lab/host rules separately; edit `docs/export/AGENTS.md` in the vault to update this exported root `AGENTS.md`.

**Brand:** **Fairy Ring** — independent pre-EoC RS2 preservation derived from Lost City / LostCityRS open-source work (`NOTICE.md`, Decision 009). Never present Fairy Ring as official Lost City, and never push or open PRs against `LostCityRS/*`.
**Current target:** **revision 377** (~2 May 2006).
**Next target (separate track, after 377 is frozen):** **revision 468** (August 2007; Decision 019 — no complete rev-410 cache survives).

## 1. Repository boundaries (each repo has its own `AGENTS.md`)

| Repository | Role | Authority / Gate |
|---|---|---|
| [`FR-content`](https://github.com/Fairy-Ring/FR-content) | RuneScript quests, NPCs, items, skills, minigames, interfaces, compiled tests | 2006 sources + 377 cache, exact `config`/`versionlist` SHA-256s, `rs2check`, `check-varp-transmit`, `varp-scope` |
| [`FR-engine`](https://github.com/Fairy-Ring/FR-engine) | TypeScript server engine, protocol, RuneScript compiler/LSP, packer | Client-Java 377 protocol (`ClientGameProt377.test.ts`), `npm test`, `rs2check-verify` |
| [`FR-client-ts`](https://github.com/Fairy-Ring/FR-client-ts) | Pure 1:1 Client-Java 377 → TypeScript browser client | **Client-Java 377** (not 289), `bun test`, **zero bot or harness hooks** (Decision 004) |
| **`fairy-ring-workspace`** (this tree) | Process docs, authenticity stance, decisions, runbooks, progress board | Decision 011 thin public surface |

## 2. Accuracy ladder (non-negotiable)

| Label | Meaning |
|---|---|
| **VERIFIED** | Directly supported by a pre-2 May 2006 source (period guides/captures, official 2006 KB, or authentic 377 cache/map/interface/Client-Java files). |
| **CANDIDATE** | Source-backed inference: cited Lost City branch or earliest Old School RuneScape behavior checked for post-2007 rewrites. |
| **UNKNOWN** | No adequate source survives. Keep explicit with named constants and comments; never present a guess or engineering default as authentic. |
| **DEVIATION** | Deliberate departure from a known 2006 source. Requires maintainer authorization and an entry in `docs/research/deviations.md`. |

Core rules:
1. **Never invent 2006 dialogue** or copy post-rewrite OSRS/RS3 dialogue verbatim.
2. **Never silently "repair" a documented period fault** without maintainer approval.
3. **Never alter client-visible cache fields** (`client/config` and `versionlist` SHA-256s must stay byte-identical on `FR-content` `rs2-r377`).
4. **Falsifiable proof:** every bugfix or accuracy upgrade must include a test that **fails before the fix and passes after**. Never weaken an assertion or patch gameplay to satisfy a test.
5. **No save-migration baggage:** beta saves will be wiped before anything is final.

## 3. Finding specific accuracy gaps to work on

Browse the generated **Open Accuracy Gaps** catalog at [fairy-ring.github.io/gaps.html](https://fairy-ring.github.io/gaps.html) (or fetch `gaps.json` directly for coding agents). Every entry gives the exact `UNKNOWN`/`CANDIDATE` fact ID, current script location, and what sources were already searched so you don't duplicate prior research.

## 4. Local layout & ports

| Service | Default port |
|---|---:|
| Web / WebSocket (`client-ts` / `rs2b0t` / `274bot` WSS) | **81** |
| Game TCP (native Java client) | **43595** |
| Management | **8899** |
| Node id / revision | **37** / **377** |

Cache downloads stay local and are never committed: OpenRS2 id **657** = RS2 build **377** (not OpenRS2 id `377`, which is OSRS). See `cache/README.md` and `vendor/README.md`.

## 5. Key docs in this workspace

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — contributor expectations & honest review policy
- [`docs/research/authenticity-stance.md`](docs/research/authenticity-stance.md) — full historical accuracy policy
- [`docs/research/deviations.md`](docs/research/deviations.md) — authorized departures from period behavior
- [`docs/research/runescript/README.md`](docs/research/runescript/README.md) — RuneScript language & runtime notes
- [`docs/decisions/`](docs/decisions/) — architecture & boundary decisions (004, 009, 010, 011)
- [`docs/progress/index.html`](docs/progress/index.html) — rev-377 progress board

Need deeper context on a named unit? Open a scoped **Context request** issue here — do not invent missing history.
