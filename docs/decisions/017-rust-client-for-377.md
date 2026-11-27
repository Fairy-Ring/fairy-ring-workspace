Status: Accepted
Date: 2026-11-03
Supersedes: 002-prioritize-ts-client.md, 003-java-first-ts-port.md

# Decision 017 — The 377 client is the Rust client fork, not Client-TS

The operator decided on 2026-11-03 that Fairy Ring's revision-377 client is the Rust client in 274bot's client fork (`the 274bot client fork (`FR-client-bothost`)`), not the TypeScript port in `vendor/client-ts`.

- Revision-377 client code goes in new `*_377.rs` modules beside the `*_289.rs` modules, on `bh-r377-*` branches. 274bot ADR 0018 (`274bot` ADR 0018) owns the ownership, branch, pin and feedback rules for that work.
- Client-Java 377 (`vendor/client-java`) stays the behavioral oracle. A deviation from it is a conformance finding, as Decision 003 required of the TypeScript port.
- Content scripts will be tested through 274bot's host and scenario engine running the 377 client (Decision 018 names the route).
- **Interim live runner.** Until a Rust-driven 377 scenario can run a content check end to end, `vendor/client-ts` (`Fairy-Ring/FR-client-ts`) with the Playwright harness in `tools/harness/` stays the live runner for content acceptance. Until then, changes to Client-TS and the harness are limited to keeping that runner working. When the Rust route can run content checks, the orchestrator records the switch in `docs/STATE.md`.
- **Client-TS later track.** After the main revision-377 tracks are done, Fairy Ring revisits Client-TS as a maintained client, for example so rs2b0t and rs2b2t can use a 377 TypeScript client (operator, 2026-11-03). It is parked, not retired: it keeps Client-Java 377 as its oracle, and its feature and fidelity work waits for that track.

Why: 274bot's Rust client, host and scenario engine matured while Fairy Ring was paused, and they already carry the live-testing machinery that content scripts need. Keeping two 377 clients would split the conformance work. The interim runner exists because the Rust 377 client does not yet reach the game scene (its last native run failed on opcode 218, `docs/reports/2026-09-10-rust-reconciliation.md`), and every recorded 377 content proof so far used the TypeScript runner.
