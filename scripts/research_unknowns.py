#!/usr/bin/env python3
"""List every UNKNOWN (or open UNKNOWN/CANDIDATE) fact and dialogue record, grouped by subject.

    python3 scripts/research_unknowns.py                      # Markdown (UNKNOWN only)
    python3 scripts/research_unknowns.py --format tsv         # subject, fact_id, claim, searched, sources
    python3 scripts/research_unknowns.py --format json        # Scrubbed public JSON catalog
    python3 scripts/research_unknowns.py --format html        # Standalone filterable public HTML page
    python3 scripts/research_unknowns.py --labels open        # Include both UNKNOWN and CANDIDATE
    python3 scripts/research_unknowns.py --subject haunted-mine

Reads the facts files and the dialogue records only. Run research_lint.py for validation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
sys.path.insert(0, str(Path(__file__).resolve().parent))
import research_common as rc  # noqa: E402


def searched_lines(fact: dict[str, Any]) -> list[str]:
    lines = []
    for entry in fact.get("searched", []) or []:
        text = f"{rc.as_text(entry.get('date', '?'))}: {entry.get('checked', '').strip()}"
        if entry.get("result"):
            text += f" -> {entry['result'].strip()}"
        lines.append(text)
    return lines


LOCAL_PATH_RE = re.compile(r"(/(?:Users|Volumes)/|[A-Za-z]:\\)[^\s\"',;)\]]+")


def scrub_public_text(text: str) -> str:
    return LOCAL_PATH_RE.sub("<local-artifact>", text)


def public_implemented(items: Any) -> list[str]:
    out: list[str] = []
    for raw in items or []:
        s = str(raw).strip()
        if not s or LOCAL_PATH_RE.search(s):
            continue
        out.append(s)
    return out


def allowed_labels(mode: str) -> set[str]:
    if mode == "open":
        return {"UNKNOWN", "CANDIDATE"}
    return {mode}


def collect(
    root: Path,
    subject_filter: str | None,
    labels: set[str] | None = None,
) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    wanted = labels or {"UNKNOWN"}
    reg = rc.Registry(root).load()
    titles = {s.get("id"): s for s in reg.subjects}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for rel, fact in reg.facts:
        if fact.get("label") not in wanted:
            continue
        subject = Path(rel).stem
        if subject_filter and subject != subject_filter:
            continue
        item = dict(fact)
        item.setdefault("_kind", "fact")
        grouped.setdefault(subject, []).append(item)
    for record in reg.dialogue:
        front = record.front or {}
        subject = record.subject_dir
        if front.get("label") not in wanted or (subject_filter and subject != subject_filter):
            continue
        claim = front.get("notes") or f"The wording of this conversation is not known (speakers: {', '.join(front.get('speakers', []))})."
        grouped.setdefault(subject, []).append({
            "id": front.get("id", record.rel),
            "label": front.get("label"),
            "_kind": "dialogue",
            "claim": claim,
            "notes": front.get("notes", ""),
            "implemented": front.get("implemented", []),
            "searched": front.get("searched", []),
            "sources": front.get("sources", []),
            "conflicts": front.get("conflicts", []),
        })
    return [(titles.get(sid, {"id": sid, "title": sid}), facts) for sid, facts in sorted(grouped.items())]


def render_markdown(groups: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> str:
    total = sum(len(f) for _, f in groups)
    out = [f"# UNKNOWN facts and dialogue records ({total})", ""]
    for subject, facts in groups:
        out.append(f"## {subject.get('title', subject['id'])} (`{subject['id']}`, {len(facts)})")
        out.append("")
        for fact in facts:
            out.append(f"- `{fact['id']}`: {fact.get('claim', '').strip()}")
            for line in searched_lines(fact):
                out.append(f"  - searched {line}")
            if fact.get("sources"):
                out.append(f"  - sources: {', '.join(fact['sources'])}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_tsv(groups: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> str:
    def cell(text: str) -> str:
        return " ".join(text.replace("\t", " ").split())

    rows = ["subject\tfact_id\tclaim\tsearched\tsources"]
    for subject, facts in groups:
        for fact in facts:
            rows.append("\t".join([subject["id"], fact["id"], cell(fact.get("claim", "")), cell(" | ".join(searched_lines(fact))), cell(", ".join(fact.get("sources", [])))]))
    return "\n".join(rows) + "\n"

def render_json(groups: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> str:
    subjects_out: list[dict[str, Any]] = []
    total = 0
    by_label: dict[str, int] = {}
    for subject, facts in groups:
        entries: list[dict[str, Any]] = []
        for fact in facts:
            lbl = str(fact.get("label") or "UNKNOWN")
            by_label[lbl] = by_label.get(lbl, 0) + 1
            total += 1
            entries.append({
                "id": fact["id"],
                "label": lbl,
                "kind": fact.get("_kind", "fact"),
                "claim": scrub_public_text(str(fact.get("claim", "")).strip()),
                "notes": scrub_public_text(str(fact.get("notes", "")).strip()),
                "implemented": public_implemented(fact.get("implemented")),
                "searched": [scrub_public_text(line) for line in searched_lines(fact)],
                "sources": [str(s) for s in (fact.get("sources") or [])],
                "conflicts": [scrub_public_text(str(c)) for c in (fact.get("conflicts") or [])],
            })
        subjects_out.append({
            "id": subject["id"],
            "title": subject.get("title", subject["id"]),
            "count": len(entries),
            "items": entries,
        })
    payload = {
        "schema": "fairy-ring.accuracy-gaps.v1",
        "revision": 377,
        "target_date": "2006-05-02",
        "total": total,
        "by_label": by_label,
        "subjects": subjects_out,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_html(groups: list[tuple[dict[str, Any], list[dict[str, Any]]]]) -> str:
    payload_json = render_json(groups).replace("</", "<\\/")
    total = sum(len(f) for _, f in groups)
    subj_count = len(groups)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fairy Ring — open accuracy gaps (rev 377)</title>
  <meta name="description" content="Machine- and human-readable index of open UNKNOWN and CANDIDATE accuracy gaps for Fairy Ring revision 377.">
  <style>
    :root {{ color-scheme:dark; --bg:#111310; --paper:#171a15; --ink:#e5decb; --muted:#989380; --rule:#2d3228; --rule-strong:#464d3e; --q-done:#5cd65c; --q-wip:#ecd052; --q-todo:#de6b56; --link:#c9d9b4; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--ink); font:16px/1.55 Georgia,"Iowan Old Style","Palatino Linotype",Palatino,serif; }}
    .sheet {{ max-width:58rem; margin:1.5rem auto 3rem; padding:1.75rem 2rem 2.25rem; background:var(--paper); border:1px solid var(--rule-strong); outline:1px solid var(--rule); outline-offset:-6px; }}
    .dial, nav, .controls, .meta, .tag, .btn, .count, summary, .gap-id, code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace; }}
    .dial {{ display:flex; flex-wrap:wrap; justify-content:space-between; gap:0.5rem; font-size:0.78rem; color:var(--muted); }}
    .dial-code {{ color:var(--q-wip); font-weight:600; }}
    h1 {{ font-size:clamp(1.9rem,4vw,2.6rem); margin:0.45rem 0 0.25rem; letter-spacing:-0.015em; }}
    .sub {{ color:var(--muted); margin:0 0 0.9rem; font-style:italic; }}
    nav {{ display:flex; flex-wrap:wrap; gap:0.4rem 1.1rem; font-size:0.84rem; padding:0.65rem 0; border-top:2px solid var(--rule-strong); border-bottom:1px solid var(--rule); margin-bottom:1.25rem; }}
    a {{ color:var(--link); text-decoration:none; border-bottom:1px dotted var(--rule-strong); }}
    a:hover {{ color:var(--ink); border-bottom-color:var(--q-wip); }}
    .controls {{ display:flex; flex-wrap:wrap; gap:0.55rem; margin:1rem 0 1.2rem; background:#121510; border:1px solid var(--rule); padding:0.75rem; }}
    .controls input, .controls select {{ background:#0e100d; color:var(--ink); border:1px solid var(--rule-strong); padding:0.4rem 0.6rem; font-size:0.84rem; font-family:inherit; border-radius:0; }}
    .controls select {{ -webkit-appearance:none; appearance:none; padding-right:1.6rem; background-image:linear-gradient(45deg,transparent 50%,var(--muted) 50%),linear-gradient(135deg,var(--muted) 50%,transparent 50%); background-position:calc(100% - 0.85rem) 50%,calc(100% - 0.55rem) 50%; background-size:5px 5px,5px 5px; background-repeat:no-repeat; }}
    .controls select option {{ background:#111310; color:var(--ink); }}
    .controls input {{ flex:1 1 16rem; }}
    .count {{ color:var(--muted); font-size:0.8rem; align-self:center; margin-left:auto; }}
    details {{ border:1px solid var(--rule); margin:0.65rem 0; background:#121510; }}
    summary {{ padding:0.65rem 0.9rem; cursor:pointer; font-size:0.86rem; user-select:none; }}
    summary:hover {{ color:var(--q-wip); }}
    .gap {{ border-top:1px solid var(--rule); padding:0.75rem 0.95rem; }}
    .gap-head {{ display:flex; flex-wrap:wrap; gap:0.5rem; align-items:baseline; margin-bottom:0.2rem; }}
    .gap-id {{ font-size:0.82rem; color:var(--ink); }}
    .tag {{ font-size:0.76rem; font-weight:600; }}
    .tag.UNKNOWN {{ color:var(--q-todo); }}
    .tag.CANDIDATE {{ color:var(--q-wip); }}
    .meta {{ color:var(--muted); font-size:0.8rem; margin:0.25rem 0; line-height:1.5; }}
    code {{ font-size:0.84em; color:#d6dfc8; background:#0e100d; padding:0.05rem 0.25rem; border:1px solid var(--rule); }}
    .actions {{ margin-top:0.45rem; display:flex; flex-wrap:wrap; gap:0.9rem; }}
    .btn {{ font-size:0.78rem; }}
    footer {{ color:var(--muted); font-size:0.83rem; border-top:1px solid var(--rule-strong); margin-top:2rem; padding-top:1rem; }}
    @media (max-width:640px) {{ .sheet {{ margin:0; border-left:0; border-right:0; outline:0; padding:1.2rem 1rem; }} }}
  </style>
</head>
<body>
  <div class="sheet">
    <header>
      <div class="dial">
        <span><span class="dial-code">[ D · K · R ]</span> · revision 377 · open accuracy gaps</span>
        <span>{total} entries · {subj_count} subjects</span>
      </div>
      <h1>Open Accuracy Gaps</h1>
      <p class="sub">Every remaining UNKNOWN engineering default and CANDIDATE inference from Fairy Ring’s research registry — with what was already searched.</p>
      <nav aria-label="Primary">
        <a href="index.html">&lt;- chronicle</a>
        <a href="gaps.json">gaps.json</a>
        <a href="https://github.com/Fairy-Ring/FR-content/issues/new?template=accuracy-evidence.yml">file 2006 evidence</a>
        <a href="https://github.com/Fairy-Ring/FR-content/issues/new?template=cache-polish.yml">file cache polish</a>
      </nav>
    </header>
    <main>
      <div class="controls">
        <input id="q" type="search" placeholder="filter by quest, npc, fact id, script, or keyword…">
        <select id="lbl"><option value="ALL">all open labels</option><option value="UNKNOWN">[UNKNOWN] only</option><option value="CANDIDATE">[CANDIDATE] only</option></select>
        <select id="subj"><option value="ALL">all subjects ({subj_count})</option></select>
        <span class="count" id="shown"></span>
      </div>
      <div id="list"></div>
    </main>
    <footer>
      <p>Derived from Lost City / LostCityRS open work. Not an official Lost City or Jagex product.</p>
    </footer>
  </div>
  <script id="gaps-data" type="application/json">{payload_json}</script>
  <script>
    const DATA = JSON.parse(document.getElementById('gaps-data').textContent);
    const qEl = document.getElementById('q'), lblEl = document.getElementById('lbl'), subjEl = document.getElementById('subj'), listEl = document.getElementById('list'), shownEl = document.getElementById('shown');
    for (const s of DATA.subjects) {{
      const opt = document.createElement('option');
      opt.value = s.id; opt.textContent = `${{s.title}} (${{s.count}})`;
      subjEl.appendChild(opt);
    }}
    function esc(s) {{ return String(s).replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c])); }}
    function issueUrl(tpl, item) {{
      const p = new URLSearchParams({{ template: tpl, title: (tpl === 'cache-polish.yml' ? 'polish: ' : 'accuracy: ') + item.id, subject: item.id, target: item.id }});
      if (item.implemented && item.implemented.length) p.set(tpl === 'cache-polish.yml' ? 'scripts' : 'script_hint', item.implemented.join(', '));
      return 'https://github.com/Fairy-Ring/FR-content/issues/new?' + p.toString();
    }}
    function render() {{
      const q = qEl.value.trim().toLowerCase(), lbl = lblEl.value, subj = subjEl.value;
      let htmlOut = '', shown = 0, matchedSubjects = 0;
      for (const s of DATA.subjects) {{
        if (subj !== 'ALL' && s.id !== subj) continue;
        const hits = s.items.filter(it => {{
          if (lbl !== 'ALL' && it.label !== lbl) return false;
          if (!q) return true;
          const hay = (s.id + ' ' + s.title + ' ' + it.id + ' ' + it.claim + ' ' + it.notes + ' ' + it.implemented.join(' ') + ' ' + it.searched.join(' ')).toLowerCase();
          return hay.includes(q);
        }});
        if (!hits.length) continue;
        matchedSubjects++; shown += hits.length;
        const openAttr = (q || subj !== 'ALL') ? ' open' : '';
        htmlOut += `<details${{openAttr}}><summary>&gt; <strong>${{esc(s.title)}}</strong> <span class="meta">(${{esc(s.id)}} · ${{hits.length}})</span></summary>`;
        for (const it of hits) {{
          htmlOut += `<div class="gap"><div class="gap-head"><span class="tag ${{esc(it.label)}}">[${{esc(it.label)}}]</span><span class="gap-id">${{esc(it.id)}}</span></div>`;
          htmlOut += `<div>${{esc(it.claim)}}</div>`;
          if (it.notes) htmlOut += `<div class="meta">notes: ${{esc(it.notes)}}</div>`;
          if (it.implemented.length) htmlOut += `<div class="meta">files: <code>${{esc(it.implemented.join(', '))}}</code></div>`;
          if (it.searched.length) htmlOut += `<div class="meta">searched: ${{esc(it.searched.join(' | '))}}</div>`;
          htmlOut += `<div class="actions"><a class="btn" target="_blank" rel="noopener" href="${{esc(issueUrl('accuracy-evidence.yml', it))}}">&gt; submit 2006 evidence</a><a class="btn" target="_blank" rel="noopener" href="${{esc(issueUrl('cache-polish.yml', it))}}">&gt; propose cache polish</a></div></div>`;
        }}
        htmlOut += '</details>';
      }}
      listEl.innerHTML = htmlOut || '<p class="meta">No matching gaps.</p>';
      shownEl.textContent = `${{shown}} / ${{DATA.total}} gaps (${{matchedSubjects}} subjects)`;
    }}
    qEl.addEventListener('input', render); lblEl.addEventListener('change', render); subjEl.addEventListener('change', render);
    render();
  </script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=rc.default_root())
    parser.add_argument("--format", choices=("md", "tsv", "json", "html"), default="md")
    parser.add_argument("--labels", choices=("UNKNOWN", "CANDIDATE", "open"), default="UNKNOWN", help="which labels to include")
    parser.add_argument("--subject", default=None, help="only this subject id")
    args = parser.parse_args(argv)
    groups = collect(args.root.resolve(), args.subject, allowed_labels(args.labels))
    if args.format == "tsv":
        sys.stdout.write(render_tsv(groups))
    elif args.format == "json":
        sys.stdout.write(render_json(groups))
    elif args.format == "html":
        sys.stdout.write(render_html(groups))
    else:
        sys.stdout.write(render_markdown(groups))
    return 0


if __name__ == "__main__":
    sys.exit(main())
