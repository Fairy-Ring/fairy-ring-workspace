# Pack, reload, prove, trust

> **RuneScript manual** (Fairy Ring / rev 377) · [Index](README.md) · [Living notes](living-notes.md)

## 9. Pack, reload, prove

```bash
export RS2_R377_ROOT=$RS2_R377_ROOT
cd "$RS2_R377_ROOT/vendor/engine"
BUILD_VERIFY=false npm run build
# then either restart engine, or in-game ::reload / ::rebuild (staff)
# ALWAYS after pack that rewrites client cache:
curl -s http://127.0.0.1:81/versionlist | wc -c
wc -c data/pack/client/versionlist   # must match (often 81054)
```

**Dev thread (hot reload).** Unless `NODE_PRODUCTION`, the engine's `DevThread.ts` `fs.watch`es `BUILD_SRC_DIR/{maps,songs,jingles,binary,fonts,title,scripts,sprites,models,textures,synth,wordenc}`. One second after the last change it runs a full `packAll`, then `World.reload()`; a failed pack broadcasts the error and does not reload. Any file change triggers it — editing, `git checkout`, merge, branch switch; a bare `git commit` rewrites no worktree file. A live check that spans a content change can straddle a reload, so record the `script.dat` hash and the engine-log rows `Packing changes` / `Reloading with changes` before and after (`DevThread.ts:12-78,114-125`, `World.ts:321-322,1782-1820`).

**Pack pipeline facts.** A new config that adds categories no longer overflows the category buffer, and the newest-source timestamp scan no longer loses a race (`CategoryConfig.ts`, `SourceSnapshot.ts:52-55`, engine `e81a7b0f`). Removing or renaming a script command changes opcode numbers in `script.dat`; run `npm run clean` once on a worktree with old pack output.

| Claim | Proof |
|-------|--------|
| “Talk works” | Real Talk-to → dialog / stage change |
| “Hold greegree works” | Real held op → worn |
| “Smelt works” | Real use-on furnace → product + XP path |

**Cheats** (`give`, `tele`, `setvar`) seed tests; they do **not** prove the trigger path (Decision 004).

---

## 10. Trust model (content sources)

| Tree | Trust |
|------|--------|
| `vendor/content` on `rs2-r377` | Starting pack — **verify** |
| 274 Live Server content | Read-only reference; often more complete for pre-2006 |
| 289 LC origin | Later content; era-check before port |
| Invented handlers | **Forbidden** without research ladder |

Ladder: authenticity doc → pack audit → port → pack → real-action smoke → deviations.md if non-authentic.

---
