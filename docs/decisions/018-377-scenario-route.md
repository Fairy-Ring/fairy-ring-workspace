Status: Accepted
Date: 2026-11-03

# Decision 018 — First 377 scenario test on Route A; full 377 Quester Paths support in 274bot is the goal

The operator decided on 2026-11-03:

1. **First Rust-driven 377 content test: Route A.** Bespoke `Scenario` cells on a `local-377` profile, with no Quester Paths and no nav. Besides the client's `*_377.rs` modules, this needs two changes in 274bot, sent to 274bot's Main as requests: R1, a `local-377` profile in `host-play`; R2, a 377 arm in `api`'s `for_revision` with 377 game data.
2. **Goal: Route B.** Fairy Ring works toward full revision-377 support in 274bot: Quester Paths, nav (a 377 nav pack baked from 377 maps), scenario and script. Many Quester Paths are unproven, and most quests are the same across 274, 289 and 377, so proving them on 377 benefits both projects.

The seam map that defines R1–R8 and the 289 couplings is the archived evidence report (`INV-1103/SeamMap/report.md`). 274bot ADR 0018 governs how and when the requests are made: changes to `host`, `scenario`, `api` and `nav` are requests to 274bot's Main until 274bot's 0.2.9 cut. The TypeScript harness's existing nav pack is a reference input for the 377 nav bake, not a substitute for it.
