# Failure diagnosis

> **RuneScript manual** (Fairy Ring / rev 377) · [Index](README.md) · [Living notes](living-notes.md)

## 11. Failure table (quick diagnosis)

| Symptom | Likely cause |
|---------|----------------|
| `No trigger for [opnpc1,…]` | Missing script or not reloaded |
| `No trigger for [opnpc1,*_multinpc_*]` | Multi not resolved; engine used map base type |
| Chat title `null` | `npc_name` on multi base |
| Pack `Type mismatch` | Wrong arg types/counts (obj vs namedobj, queue arity) |
| Pack `already defined` | Duplicate trigger or config debugname |
| Script stack + `oc_category` | Null obj into category/name opcode |
| Timer never fires | Never `settimer`; or NORMAL timer while always busy |
| Worn item stuck | Timer never armed; or force-unequip aborted |
| Scene stuck `sceneState=1` | versionlist HTTP ≠ flat after pack |
| Items deleted, reward never appears | New OP mid-`p_delay` replaced `activeScript` (OPNPCU hand-in thrash) |
| Chapter IF wrong / silent | Opened 289 `inter_199` on 377 — use **`scroll`** |
| `[opnpc1,mm_foo]` no trigger | Map spawn is `mm_foo_aa` (pack type); bind that name |
| `script error: … requires protected access: <inv>` | `inv` config lacks `protect=no`, and the script runs in `[if_close]` / on a `.finduid` player ([runtime.md](runtime.md) §7.2) |
| `Attempt to access uninitialized pointer [ '.active_npc' ]` (compile) | Shared proc needs the secondary NPC: `.npc_finduid(npc_uid)` before `~npc_death` |
| Second player can hit / earn XP on an owned NPC | Missing `%npc_attacking_uid ! uid` guard in `npc_is_attackable` **and** `_opt`, before `npc_hasop(2)` ([patterns.md](patterns.md) §8.7) |
| No refusal message on an NPC click | Engine dropped it first: NPC `delayed` (Attack and spell clicks), or a null/`hidden` op on that form (op clicks only, not spells) ([runtime.md](runtime.md) §7.6) |
| Mapped NPC never reacts to a zone handler | Search box misses its `.jm2` spawn tile ([patterns.md](patterns.md) §8.8) |
| Queue fires one tick later than its delay | Armed after the queue step of the tick: runs at arming tick + delay + 1 ([runtime.md](runtime.md) §7.5) |
| Script ends early after `@label` … `return` | `return` in a jumped-to label finishes the whole script ([syntax.md](syntax.md) §4.4) |
| Item appears on the floor instead of a refusal | `inv_add` overflow drops under the player; test `inv_freespace` first |
| Yes/No options never appear for a harness | `~mesbox` page before `p_choice2` still open — continue it first |
| Stage advances when leaving a door without the key | Stage writer not guarded by `$entering` |
| Duel winner stuck at `duelstatus` 8 after the loser dies | Death script aborted inside `player_death_duel` (`both_moveinv` protect error) before `duel_finish` was queued |
| Content unexpectedly reloads mid live run | Engine dev thread saw a file change under the content tree ([pack-and-prove.md](pack-and-prove.md) §9) |

---
