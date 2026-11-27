# Content patterns

> **RuneScript manual** (Fairy Ring / rev 377) · [Index](README.md) · [Living notes](living-notes.md)

## 8. Content patterns you will write constantly

### 8.1 Minimal Talk script

```text
[opnpc1,some_npc]
~chatplayer("<p,neutral>Hello.");
~chatnpc("<p,happy>Hello, traveller.");
if (%some_quest = 0) {
    %some_quest = 1;
    ~send_quest_progress(questlist:some, %some_quest, ^some_complete);
}
```

### 8.2 Multi-choice (labels)

Content uses `@multi` / option labels (see shared chat procs). Harness must pick options in **content order**, not “last option wins.”

A `~mesbox(…)` that precedes `~p_choice2(…)` (or any `p_choice`) is a separate page: the options do not exist until the player clicks **Click here to continue**. Harness code must continue the mesbox first (`hauntedmine_chisel_crate.rs2:9-10`).

### 8.3 Inventories

```text
inv_total(inv, bronze_bar)      // count in backpack
inv_add(inv, bronze_bar, 1);
inv_del(inv, bronze_bar, 1);
inv_getobj(worn, ^wearpos_rhand);
inv_moveitem(worn, inv, $obj, $count);
inv_freespace(inv)
```

Display **name** can collide (two “Monkey greegree”, two “Karambwan vessel”). Scripts and harness must prefer **debugname / pack id**.

`inv_add` into a full inventory **does not fail**: the overflow is dropped on the floor under the player (`InvOps.ts:73-85`). If the script must refuse, test `inv_freespace(inv)` before granting (the Haunted Mine chisel crate lacks this and drops a chisel at the player's feet).

An `inv` without `protect=no` needs protected access for every write (also inside `[if_close]`, which is unprotected). Config fix first; see [runtime.md](runtime.md) §7.2.

### 8.4 Quest stages

```text
// .constant
^regicide_spoken_lathas = 2
^regicide_spoken_iorwerth = 4

// .rs2
%regicide_quest = ^regicide_spoken_lathas;
~send_quest_progress(questlist:regicide, %regicide_quest, ^regicide_complete);
```

Gate harness on **server** var when `transmit=no` (`getServerVarQuiet`), not client-only varp.

### 8.5 Use-with

```text
[opheldu,item_a]
// or type-specific
[oplocu,furnace]
if (last_useitem = bronze_bar) {
    ...
}
```

### 8.6 Multi-npc / multi-loc (contract)

Map may spawn a **multi base** type; scripts bind the **concrete** type. Engine must multi-resolve before trigger lookup and `npc_name`. If chat title is the string `null`, fix engine multi — do not invent titles in content. Full table: historical § multi-npc notes in living appendix / TBWT plans.

### 8.7 Owner-bound NPC (personal boss or encounter)

```text
// encounter start: remember the owner
%npc_attacking_uid = uid;

// npc_combat.rs2, in BOTH npc_is_attackable and npc_is_attackable_opt,
// BEFORE the npc_hasop(2) = true early return:
if ((npc_type = hauntedmine_boss_ghost | npc_type = hauntedmine_boss_ghost_faded) & %npc_attacking_uid ! uid) {
    mes("Someone else is fighting that.");
    return(false);
}
```

Melee, ranged, special, cannon and spell paths all call those two procs, so the guard covers them. Without it a second account damages the NPC and earns XP. The engine drops clicks on `delayed` NPCs (Attack and spell) and op clicks on forms with a null/`hidden` op **before** this guard (`OpNpcHandler.ts:27,54`, `OpNpcTHandler.ts:38`), so no message appears for those clicks — an oracle must not require one. Evidence: `npc_combat.rs2:203-206,291-294`, `hauntedmine_boss_ghost.rs2:94`.

### 8.8 Zone searches and map placement

`npc_findall` / `npc_findnext` plus an `inzone` filter only find NPCs standing inside the box you give them, and an idle NPC stands on its map spawn tile. Before choosing a box, read the NPC section of the `.jm2` (`maps/m43_69.jm2:7691`: the west boss cart spawns at `33_40`, the lane is `30_40..32_40`). Keep the **player trigger lane** and **NPC destinations** unchanged and widen only the **search** endpoint (`hauntedmine_boss_ghost.rs2:139,160-163`).

### 8.9 Shared hooks, early returns and direction

- **Death hook order** (`death.rs2:17-41`): Castle Wars and duel branches return first; item-mutating hooks (fungus conversion) come after the duel `return` and before both keep/drop calls. A source contract `duel return < hook < keep/drop` catches reorderings.
- **Two-direction doors**: a stage write in a zone both sides of a door use must test `$entering` (after key authorisation), or exiting advances the quest (`hm_reward_door.rs2:25-38`).
- **Stage comparisons**: `%var > ^stage` excludes `^stage` itself; "at or past" is `>=` (`curator.rs2:44`).

---
