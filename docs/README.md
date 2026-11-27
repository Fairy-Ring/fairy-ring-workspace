# Docs (public contributor surface)

This workspace ships a curated, token-light documentation set (Decision 011).

| Included | Lives in companion repos |
|---|---|
| Public [`AGENTS.md`](../AGENTS.md) & [`CONTRIBUTING.md`](../CONTRIBUTING.md) | Content scripts, configs, maps & compiled tests → [`FR-content`](https://github.com/Fairy-Ring/FR-content) |
| Authenticity stance & authorized [`deviations.md`](research/deviations.md) | Server cycle, protocol, compiler & packer → [`FR-engine`](https://github.com/Fairy-Ring/FR-engine) |
| Architecture decisions (`004`, `009`, `010`, `011`) | Pure 1:1 Java 377 → TS browser client → [`FR-client-ts`](https://github.com/Fairy-Ring/FR-client-ts) |
| RuneScript manual & runtime notes (`research/runescript/`) | Full private session logs & evidence archives stay in the maintainer vault |
| Public progress board (`progress/index.html`) & Open Accuracy Gaps (`progress/gaps.html`) | |

**Public board:** [fairy-ring.github.io](https://fairy-ring.github.io/) · **Open Accuracy Gaps:** [fairy-ring.github.io/gaps.html](https://fairy-ring.github.io/gaps.html) (`gaps.json`).

Need deeper research context on a specific quest, skill, or minigame? Open a **Context request** issue in this repository.

## Runbooks

| Runbook | Purpose |
|---|---|
| [`runbooks/vendor-layout.md`](runbooks/vendor-layout.md) | Cloning `FR-content`, `FR-engine`, and `FR-client-ts` |
| [`runbooks/isolation.md`](runbooks/isolation.md) | Ports & environment isolation |
| [`runbooks/smoke-start.md`](runbooks/smoke-start.md) | Starting a local rev-377 engine |
| [`runbooks/playable.md`](runbooks/playable.md) | Running the Java client against the engine |
| [`runbooks/client-ts.md`](runbooks/client-ts.md) | Building the pure browser client |
| [`runbooks/harness.md`](runbooks/harness.md) | Headed verification harness notes |

## Research hubs

- [`research/runescript/README.md`](research/runescript/README.md) — RuneScript language & runtime manual
- [`research/game-knowledge/README.md`](research/game-knowledge/README.md) — 377 combat floors & game knowledge
- [`research/corpus/README.md`](research/corpus/README.md) — corpus inventories & verification rubric
