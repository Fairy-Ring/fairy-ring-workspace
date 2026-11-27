# Paths and how to extend

> **RuneScript manual** (Fairy Ring / rev 377) · [Index](README.md) · [Living notes](living-notes.md)

## 13. Key paths (bookmark)

| What | Path |
|------|------|
| Opcode catalog | `vendor/content/scripts/engine.rs2` |
| Core constants | `vendor/content/scripts/engine.constant` |
| Trigger enum | `vendor/engine/src/engine/script/ServerTriggerType.ts` |
| Trigger lookup | `vendor/engine/src/engine/script/ScriptProvider.ts` |
| Player protect / timers | `vendor/engine/src/engine/entity/Player.ts` |
| Compiler package | `@lostcityrs/runescript` **0.9.7** (packer — not the VS Code extension) |
| Non-writing check | `npx tsx tools/rs2check.ts --content ../content` (from `vendor/engine`) |
| Pack / reload | §9 (`pack-and-prove.md`) · `docs/runbooks/smoke-start.md` |

---

## 14. How to extend this manual

1. **New opcode behaviour** → short subsection + row in §12.  
2. **New footgun from a port** → §12 row first; promote to §4–8 if recurrent.  
3. **Do not** duplicate full opcode lists — point at `engine.rs2`.  
4. Keep examples **copy-pasteable** from this tree’s content.

*This is the manual. When it is wrong, fix the manual in the same turn as the content.*
