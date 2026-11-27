# Runtime

> **RuneScript manual** (Fairy Ring / rev 377) · [Index](README.md) · [Living notes](living-notes.md)

## 7. Runtime: delay, protect, active pointers

### 7.1 Player delay

```text
p_delay(3);        // suspend this script 3 ticks; player delayed
p_arrivedelay();   // wait until finished walking to target
```

While delayed, many NORMAL timers and queues wait. Softtimers may still run.

**Do not start a new protected op mid-delay.** Engine keeps one `Player.activeScript`. A second OPNPC / OPNPCU / talk while `p_delay` is open **drops** the suspended script (no resume). Classic symptom: `inv_del` ran, `inv_add` after `p_delay` never runs (MM Zooknock hand-in 2026-08-10). See [living-notes.md](living-notes.md) §12.2.

### 7.2 Claiming protect

```text
if (p_finduid(uid) = true) {
    // protected block — p_* commands OK
    ~unequip(last_slot);
}
```

Opheld/opnpc scripts usually already run protected. **Nested** calls that lose protect are a common abort source.

**Who has protect (2026-11 audit of `Player.ts`):**

| Script entry | Protected? |
|--------------|------------|
| Op trigger from a player interaction, `[queue]` / `[weakqueue]` / `[longqueue]` body, NORMAL `[timer]` | yes |
| `[softtimer]` body | **no** (`executeScript(script, timer.type === NORMAL)`) |
| `[if_close]` (run by `closeModal`) | **no** (`executeScript(…, false)`) |
| The `.`-pointer player after `.finduid(…)` | **no** — pointer only |
| After `p_finduid(uid) = true` / `.p_finduid(uid) = true` | yes |

In the cited engine (`PlayerOps.ts:86-99`), `p_finduid` succeeds as a no-op when that pointer already has protected access to the same player. For a different target it returns **false** if the player is absent or inaccessible (already protected, delayed, or with a modal open). To claim another player: `.if_close;` first, then `if (.p_finduid(.uid) = false) { …give up… }` — no retry loop (upstream idiom: `castlewars_takefrom.rs2:15-19`, `pvp_combat.rs2:168-171`).

An `inv` config without `protect=no` (and not `scope=shared`) demands protected access for every write command and for both operands of `both_moveinv`, so a loose `[if_close]` or `.finduid` write throws `… requires protected access: <inv>`. Fix the **config** (`protect=no`, as `tradeoffer` and the duel invs) before adding protect workarounds. See [living-notes.md](living-notes.md) 2026-11-04 rows.

### 7.3 Active NPC / secondary (`.`) commands

Scripts that talk to NPCs assume an **active NPC** pointer (set by the op).  
Commands with a **`.` prefix** (`.chatnpc`, `.npc_add`, `.huntnext`) use the **secondary** pointer — dual-NPC scenes (Idris ambush, etc.).

A shared proc that reads `.active_npc` (Slayer's `npc_death` via `slayer_task.rs2:120`) needs the caller to bind it first: `.npc_finduid(npc_uid)`. Missing bind is a **compile** error: `Attempt to access uninitialized pointer [ '.active_npc' ]` (`hauntedmine_boss_ghost.rs2:250-253`).

### 7.4 Null is real

`inv_getobj(worn, slot)` returns **null** when empty.  
**Never** pass null into `oc_category`, `oc_name`, etc. without a guard:

```text
if ($obj ! null & oc_category($obj) = mm_greegree) {
    ...
}
```

### 7.5 Queue, timer and interaction order

Per player per tick (`World.ts:688-714`): resume suspended script → primary queue → weak queue → NORMAL timers → SOFT timers → engine queue → interactions. A queue runs when its delay **before** the decrement is ≤ 0 (`Player.ts:946-947`), so a queue armed after the queue step in tick N (from a timer, soft timer or op) first runs at **N + delay + 1**. `longqueue(x, 25, 0, ^accelerate)` armed from a soft timer ran at +26 in four of four live samples. `^accelerate` (0) also makes the queue run at once on logout. A busy or delayed player defers any queue or NORMAL timer (`canAccess()`); soft timers still fire.

### 7.6 What the engine drops before a script runs

- `OpNpc` ignores a click on an NPC that is `delayed` (after `npc_delay`) **or** whose config op is null/`hidden` (`OpNpcHandler.ts:27,54`). `OpNpcT` (spell on NPC) ignores only `delayed` NPCs (`OpNpcTHandler.ts:38`). Content refusals never see those clicks.
- `inv_add` never fails on a full inventory: overflow is dropped under the player (`InvOps.ts:73-85`). Check `inv_freespace(inv)` first when the script must refuse.
- `return` inside a `[label]` reached by `@` ends the whole script (see [syntax.md](syntax.md) §4.4).

---
