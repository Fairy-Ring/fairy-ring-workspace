# Cache (local only — not in git)

**Never commit cache blobs to this repository.**  
`.gitignore` excludes `cache/**` except this README (and optional `.gitkeep`).

Game data for **RuneScape revision 377** (~2 May 2006) and the **next-target 410** dump (~26 May 2006) is available on the open internet via **OpenRS2**. You download it yourself into this folder (or another path your pack/engine docs use). **Product pack is still 377.**

## OpenRS2 — use cache id **657**, not path “377”

| Field | Value |
|-------|--------|
| **RS build / revision** | **377** (~2006-05-02) |
| **OpenRS2 cache ID** | **`657`** |
| Detail page | https://archive.openrs2.org/caches/runescape/657 |
| Disk zip (classic `.dat` / `.idx`) | https://archive.openrs2.org/caches/runescape/657/disk.zip |
| Flat tar | https://archive.openrs2.org/caches/runescape/657/flat-file.tar.gz |
| Keys JSON | https://archive.openrs2.org/caches/runescape/657/keys.json |

### Critical pitfall

**Do not** use OpenRS2 path `/caches/runescape/377/` — that id is **OSRS build 44 (2014)**, not mainline RS2 rev 377.  
Always select by **build number 377** → OpenRS2 id **657**.

### Suggested local layout

```text
cache/openrs2-377/
  disk.zip              # from OpenRS2 657
  disk/cache/…          # optional extract of disk.zip
  flat-file.tar.gz      # optional
  keys.json             # optional
  SHA256SUMS.txt        # optional
```

Helper (workspace root):

```bash
bash scripts/fetch-openrs2-cache.sh          # 377 / OpenRS2 657 → cache/openrs2-377/
bash scripts/fetch-openrs2-cache.sh 410      # 410 / OpenRS2 1254 → cache/openrs2-410/
```

### Next target — OpenRS2 id **1254** (build **410**)

| Field | Value |
|-------|--------|
| **RS build** | **410** (~2006-05-26) |
| **OpenRS2 cache ID** | **`1254`** |
| Detail page | https://archive.openrs2.org/caches/runescape/1254 |
| Local | `cache/openrs2-410/` (JS5 `.dat2` + `idx0`–`idx11` + `idx255`) |
| Research | [`docs/research/cache-410.md`](../docs/research/cache-410.md) |

**Do not** point the 377 engine pack at this dump.

### Research-only later dumps (not product, not the 410 target)

| Build | OpenRS2 id | Timestamp | Local | Research |
|------:|-----------:|-----------|-------|----------|
| **412** | **1221** | 2006-05-31 | `cache/openrs2-412/` | [`docs/research/cache-412.md`](../docs/research/cache-412.md) |
| **413** | **1386** | 2006-06-06 | `cache/openrs2-413/` | [`docs/research/cache-413.md`](../docs/research/cache-413.md) |
| **414** | **231** | 2006-06-13 | `cache/openrs2-414/` | [`docs/research/cache-414.md`](../docs/research/cache-414.md) |
| **418** | **1658** | 2006-07-04 | `cache/openrs2-418/` | [`docs/research/cache-418.md`](../docs/research/cache-418.md) |
| **419** | **1656** | 2006-07-09 | `cache/openrs2-419/` | [`docs/research/cache-419.md`](../docs/research/cache-419.md) |
| **422** | **1193** | 2006-08-05 | `cache/openrs2-422/` | [`docs/research/cache-422.md`](../docs/research/cache-422.md) |

```bash
bash scripts/fetch-openrs2-cache.sh 418
bash scripts/fetch-openrs2-cache.sh 419
bash scripts/fetch-openrs2-cache.sh 422
```

All three are complete live-en **12/12**. Product stays **377**. Next *target* stays **410**.

### Early-OSRS base — OpenRS2 id **241** (OSRS build **1**)

| Field | Value |
|-------|--------|
| **Game / build** | Old School, build **1**, 2013-02-22 (launched from the 10 August 2007 backup) |
| **OpenRS2 cache ID** | **`241`** (16/16 archives, 781/781 XTEA keys) |
| Local | `cache/openrs2-osrs1/` (`disk/cache/` extracted) |
| Fetch | `bash scripts/fetch-openrs2-cache.sh osrs1` |

Use it for the early-2007 rung: 2007-base configs, models and maps when 377 evidence is silent. Pair it with the local OSRS wiki dump (`.wiki/`, `scripts/wiki-dump-extract.py`), reading the latest page and subtracting its Changes rows after 10 August 2007. Never pack it into the 377 engine.

### Checksums (OpenRS2 **657** / product **377** only)

```
5467efe75598a77f6f8d1960178cc21ad32c17613143f8aeabfcdfd23a172ed4  disk.zip
bbd89e5e4bb81a15f35525ce7da25e2e855578602b2d298f7d2885a46b0f96c1  flat-file.tar.gz
5984eac0c5c6d947241e29dd5671b81a1546cedf77e08d38438ac47029969afa  keys.json
```

Re-check on the OpenRS2 page if downloads change.

## How this relates to a running world

| Piece | Role |
|-------|------|
| **`vendor/content`** | Editable period scripts/configs (separate git) — primary for engine pack |
| **OpenRS2 657** | Authority reference for assets / missing groups; classic client-style store |
| **This workspace git** | **No** blobs — only this guide |

Lost City–style stacks pack from **content** (+ engine tools). The OpenRS2 dump is for archaeology, parity, and recovery — not something we redistribute from this repo.

## Attribution

- **OpenRS2** — cache archive hosting  
- **Jagex** — period game assets remain Jagex IP; presence on OpenRS2 does not change that  
- See root [NOTICE.md](../NOTICE.md)

## Deeper research

Longer cache/parity notes may live in the broader research tree when present.  
This README is the **contributor-facing** guide for downloading OpenRS2 **657** yourself.
