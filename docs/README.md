# Docs (public contributor surface)

This repository ships a curated, token-light documentation set for Fairy Ring revision 377 (Decision 011).

| Included here | Lives in companion repos |
|---|---|
| Public [`AGENTS.md`](../AGENTS.md) & [`CONTRIBUTING.md`](../CONTRIBUTING.md) | Content scripts, configs, maps & compiled tests → [`FR-content`](https://github.com/Fairy-Ring/FR-content) |
| Research method (`research/METHOD.md`), authenticity stance, [`deviations.md`](research/deviations.md) & [`period-faults.md`](research/period-faults.md) | Server cycle, protocol, compiler & packer → [`FR-engine`](https://github.com/Fairy-Ring/FR-engine) |
| Architecture decisions (`001`–`019`) | Browser TypeScript client → [`FR-client-ts`](https://github.com/Fairy-Ring/FR-client-ts) |
| RuneScript language & runtime manual (`research/runescript/`) | Full maintainer session logs & raw captures stay in the private vault |
| Public progress chronicle (`progress/index.html`) & Open Accuracy Gaps (`progress/gaps.html`, `gaps.json`) | |

**Live board:** [fairy-ring.github.io](https://fairy-ring.github.io/) · **Open Accuracy Gaps:** [fairy-ring.github.io/gaps.html](https://fairy-ring.github.io/gaps.html) (`gaps.json`).

Need scoped historical context on a specific quest, skill, or minigame? Open a **Context request** issue in this repository.

## Runbooks

| Runbook | Purpose |
|---|---|
| [`runbooks/vendor-layout.md`](runbooks/vendor-layout.md) | Cloning `FR-content`, `FR-engine`, and `FR-client-ts` |
| [`runbooks/isolation.md`](runbooks/isolation.md) | Ports (`81` / `43595` / `8899`) & environment isolation |
| [`runbooks/smoke-start.md`](runbooks/smoke-start.md) | Checking, packing, testing, and starting a local rev-377 engine |
| [`runbooks/playable.md`](runbooks/playable.md) | Running the decompiled Java 377 client against the engine |
| [`runbooks/client-ts.md`](runbooks/client-ts.md) | Building and serving `FR-client-ts` |

## Research & authenticity

- [`research/METHOD.md`](research/METHOD.md) — research registry format and confidence labels (`VERIFIED`, `CANDIDATE`, `UNKNOWN`, `DEVIATION`)
- [`research/authenticity-stance.md`](research/authenticity-stance.md) — source ladder and era boundaries
- [`research/deviations.md`](research/deviations.md) — deliberate departures from May 2006 behavior
- [`research/period-faults.md`](research/period-faults.md) — preserved original 2006 bugs (do not "fix" as regressions)
- [`research/softpass.md`](research/softpass.md) — rule against claiming live proof from `setvar` seeding
- [`research/PROVENANCE-UPSTREAM-PINS.md`](research/PROVENANCE-UPSTREAM-PINS.md) — upstream LostCityRS fork SHAs
- [`research/runescript/README.md`](research/runescript/README.md) — RuneScript language & runtime manual
