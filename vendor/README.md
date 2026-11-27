# Vendor trees (Fairy Ring)

Local checkouts of the product repositories (plus optional upstream read-only reference clones).
The **workspace** repository tracks public docs, decisions, progress, and helper scripts — full content, engine, and client git histories live in their own repositories.

## Product repositories

| Local path | Repo | Branch | Role |
|---|---|---|---|
| `vendor/content/` | [Fairy-Ring/FR-content](https://github.com/Fairy-Ring/FR-content) | `rs2-r377` | Revision-377 RuneScript, configs, maps, and compiled tests |
| `vendor/engine/` | [Fairy-Ring/FR-engine](https://github.com/Fairy-Ring/FR-engine) | `rs2-r377` | Server runtime, pack/unpack tools, `rs2check` |
| `vendor/client-ts/` | [Fairy-Ring/FR-client-ts](https://github.com/Fairy-Ring/FR-client-ts) | `rs2-r377` | TypeScript browser client (oracle: Client-Java 377; see Decision 017) |
| *(workspace root)* | [Fairy-Ring/fairy-ring-workspace](https://github.com/Fairy-Ring/fairy-ring-workspace) | `rs2-r377` | Public docs, research rules, progress board, and scripts |

**Not** official LostCityRS. Brand: **Fairy Ring** ([`NOTICE.md`](../NOTICE.md), Decision 009).

### Upstream lineage (fork base pins)

| Tree | Upstream base |
|---|---|
| content | `LostCityRS/Content@7d7719693100cc45ff187c12139e5b63b3ab21df` (`377-wip`) |
| engine | `LostCityRS/Engine-TS@94fcfa2d2c2fc5812e6d448a5e4a04fd73879fd3` (`377-wip`) |
| client-ts | `LostCityRS/Client-TS@bc4751da0748704307eef9e186015b08834fccf7` (`289`) |

Details: [`docs/research/PROVENANCE-UPSTREAM-PINS.md`](../docs/research/PROVENANCE-UPSTREAM-PINS.md).

## Clone

```bash
export RS2_R377_ROOT=/path/to/fairy-ring-workspace
mkdir -p "$RS2_R377_ROOT/vendor"
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-content.git "$RS2_R377_ROOT/vendor/content"
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-engine.git "$RS2_R377_ROOT/vendor/engine"
git clone -b rs2-r377 https://github.com/Fairy-Ring/FR-client-ts.git "$RS2_R377_ROOT/vendor/client-ts"
```

Optional read-only upstream reference clones (for comparing Java 377 client behavior or Lost City's Server shell):

```bash
git clone -b 377 https://github.com/LostCityRS/Client-Java.git "$RS2_R377_ROOT/vendor/client-java"
git clone https://github.com/LostCityRS/Server.git "$RS2_R377_ROOT/vendor/Server"
```

Never push Fairy Ring or AI-assisted work to `LostCityRS/*`.
