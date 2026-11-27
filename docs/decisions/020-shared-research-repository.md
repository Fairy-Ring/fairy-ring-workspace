Status: Accepted
Date: 2026-11-13
Amends: 011-public-docs-surface-and-agent-brief.md

# Decision 020 — The research registry gets its own repository, shared with contributors

The operator decided on 2026-11-13:

- The machine-readable research registry (subjects, facts, sources, dialogue records, as `docs/research/METHOD.md` defines them) moves to its own repository. That repository is the single source of truth for research; the vault consumes it. It is not an export copy of the vault. Decision 011's rule "the export is a copy" stays in force for the rest of the public workspace.
- The reason: the research was not published before because it was thousands of Markdown notes that other people's agents would trip over. The condensed registry is small enough to publish, and contributors will find things that one operator with agents does not.
- The legacy Markdown notes are not published. They stay in the vault and shrink as METHOD's allowlist shrinks.
- Archived copies of third-party pages are not republished. The registry gives the archive URL, the capture time and the SHA-256 of each retained source, so that anyone can fetch and verify it.
- Dialogue records: the operator leans towards publishing them and has not decided. They stay out of the public form until he does.
- Sources of the rung `operator` (nine today): before publication, replace each with evidence from another rung where a bounded search finds it; what a search does not replace is reported to the operator.
- The repository stays private until the operator reopens the public surface. Its creation on GitHub, its name and each publication need the operator's approval, as for the other publication surfaces.

Consequences: a design is needed for the repository's layout, the scrub gate (no host path, account name or key; no page copies), the generated list of UNKNOWN facts, the generated machine-readable release file with its schema, the contribution rules and checks, and the way the vault and the research worktrees of content units consume the repository (request `U-RESEARCHREPO-1113`). Until that design is accepted and carried out, research is recorded in the vault as METHOD says.
