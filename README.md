# Fairy Ring

**Independent** preservation engineering for RuneScape 2 **revision 377 (~2 May 2006)**: playable end-to-end world, byte-identical 377 client caches, and an open accuracy ledger for every remaining gap.

| | |
|---|---|
| **Public name** | **Fairy Ring** |
| **Current target** | **Revision 377** (~2 May 2006) — next planned track after 377 freezes is **468** (Decision 019) |
| **This repository** | Public documentation, decisions, authenticity rules, RuneScript manual, progress board, and helper scripts |
| **Product repositories** | [`FR-content`](https://github.com/Fairy-Ring/FR-content) · [`FR-engine`](https://github.com/Fairy-Ring/FR-engine) · [`FR-client-ts`](https://github.com/Fairy-Ring/FR-client-ts) |
| **Live progress & gaps** | [fairy-ring.github.io](https://fairy-ring.github.io/) · [Open Accuracy Gaps](https://fairy-ring.github.io/gaps.html) ([`gaps.json`](https://fairy-ring.github.io/gaps.json)) |

## Derived from Lost City — not Lost City

Fairy Ring builds on open work from **Lost City / LostCityRS** (`Content`, `Engine-TS`, `Client-TS`, `Client-Java`) under their original licenses and attribution ([`NOTICE.md`](NOTICE.md), Decision 009). It is an independent fork and is **not** official Lost City, not endorsed by LostCityRS or Jagex, and never pushes or opens PRs against `LostCityRS/*`.

**RuneScape** is a trademark of Jagex Ltd. Period cache blobs and Jagex assets are **not** redistributed in git.

## AI use & accuracy bar

We use AI tools and coding agents openly as part of development alongside human review, compiled tests, and headed live verification. AI does not lower the authenticity bar:

- Every researched claim carries an explicit confidence label (`VERIFIED`, `CANDIDATE`, `UNKNOWN`, or `DEVIATION`) defined in [`docs/research/METHOD.md`](docs/research/METHOD.md).
- Intentional departures live in [`docs/research/deviations.md`](docs/research/deviations.md); preserved 2006 bugs live in [`docs/research/period-faults.md`](docs/research/period-faults.md).
- Every remaining `UNKNOWN` engineering default and `CANDIDATE` fallback is published openly on [fairy-ring.github.io/gaps.html](https://fairy-ring.github.io/gaps.html) so humans and agents can narrow them down with primary 2006 evidence.

## Start here

| Audience | Path |
|---|---|
| **Coding agents** | [`AGENTS.md`](AGENTS.md) (and the repo-local `AGENTS.md` in `FR-content` / `FR-engine` / `FR-client-ts`) |
| **Contributors** | [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`NOTICE.md`](NOTICE.md) |
| **Docs index** | [`docs/README.md`](docs/README.md) |
| **Research & labels** | [`docs/research/METHOD.md`](docs/research/METHOD.md) · [`docs/research/authenticity-stance.md`](docs/research/authenticity-stance.md) |
| **Deviations & 2006 faults** | [`docs/research/deviations.md`](docs/research/deviations.md) · [`docs/research/period-faults.md`](docs/research/period-faults.md) |
| **RuneScript manual** | [`docs/research/runescript/README.md`](docs/research/runescript/README.md) |
| **Architecture decisions** | [`docs/decisions/`](docs/decisions/) (`004`, `009`, `010`, `011`, `017`, `018`, `019`) |
| **Public progress board** | [`docs/progress/index.html`](docs/progress/index.html) · [`docs/progress/gaps.html`](docs/progress/gaps.html) |

## Quickstart (clone → check → pack → run)

`FR-engine` expects `FR-content` as a sibling directory named `content` (`BUILD_SRC_DIR=../content`):

```bash
mkdir -p fairy-ring && cd fairy-ring
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-engine.git engine
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-content.git content
# optional browser client:
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-client-ts.git client-ts

# 1. Install engine dependencies and type-check all RuneScript sources (non-writing)
cd engine
npm install
npx tsx tools/rs2check.ts --content ../content

# 2. Build the full rev-377 pack (while the engine is stopped)
BUILD_SRC_DIR=../content BUILD_VERIFY=false npm run build

# 3. Run the offline compiled-content regression suite
cd ../content
npm test

# 4. Run the local world (isolated ports: web 81, game 43595, management 8899)
cd ../engine
npm start
```

See [`docs/runbooks/vendor-layout.md`](docs/runbooks/vendor-layout.md), [`docs/runbooks/isolation.md`](docs/runbooks/isolation.md), [`docs/runbooks/smoke-start.md`](docs/runbooks/smoke-start.md), and [`cache/README.md`](cache/README.md) (OpenRS2 id **657** is RS2 build 377 — never use `/caches/runescape/377/`, which is OSRS 2014).

## License

- **This repository** (docs and scripts authored here): [MIT](LICENSE).
- **Product repositories / Lost City–originated trees:** their upstream licenses and notices; not re-licensed as original work of this project.
- **Jagex assets:** not covered by MIT; see [`NOTICE.md`](NOTICE.md).
