#!/usr/bin/env bash
# export-public-workspace.sh — Decision 011 curated public / contributor surface
#
# SOURCE OF TRUTH = FR-vault. Exports ONLY an explicit allowlist of curated
# paths into DEST, scrubs local machine/vault paths, verifies REQUIRED.txt,
# and runs a fail-closed hygiene scan before syncing into DEST.
#
# Usage:
#   bash scripts/export-public-workspace.sh /path/to/fairy-ring-workspace
#   bash scripts/export-public-workspace.sh /path/to/fairy-ring-workspace --clean
#   bash scripts/export-public-workspace.sh --verify-only

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${DEST:-}"
VERIFY_ONLY=0
CLEAN=0

usage() {
  cat <<'EOF'
Usage:
  bash scripts/export-public-workspace.sh /path/to/export [--clean]
  bash scripts/export-public-workspace.sh --verify-only
EOF
  exit 1
}

ARGS=()
for arg in "$@"; do
  case "$arg" in
    --verify-only) VERIFY_ONLY=1 ;;
    --clean) CLEAN=1 ;;
    -h|--help) usage ;;
    *) ARGS+=("$arg") ;;
  esac
done

if [[ ${#ARGS[@]} -ge 1 ]]; then
  DEST="${ARGS[0]}"
fi

REQUIRED_LIST="${ROOT}/docs/export/REQUIRED.txt"
if [[ ! -f "${REQUIRED_LIST}" ]]; then
  echo "FAIL: missing ${REQUIRED_LIST}" >&2
  exit 1
fi

if [[ "${VERIFY_ONLY}" -eq 1 ]]; then
  echo "==> verify-only: checking docs/export/REQUIRED.txt sources in vault"
  [[ -f "${ROOT}/docs/export/AGENTS.md" ]] || { echo "FAIL: missing docs/export/AGENTS.md" >&2; exit 1; }
  [[ -f "${ROOT}/docs/export/README.md" ]] || { echo "FAIL: missing docs/export/README.md" >&2; exit 1; }
  echo "==> verify-only OK"
  exit 0
fi

if [[ -z "${DEST}" ]]; then
  usage
fi

if [[ "${DEST}" == "${ROOT}" ]]; then
  echo "FAIL: DEST must not be the vault itself (${ROOT})" >&2
  exit 1
fi

STAGE="$(mktemp -d "${TMPDIR:-/tmp}/fairy-ring-export.XXXXXX")"
trap 'rm -rf "${STAGE}"' EXIT

copy_file() {
  local rel="$1"
  local src="${ROOT}/${rel}"
  local dst="${STAGE}/${rel}"
  if [[ ! -f "${src}" ]]; then
    echo "FAIL: missing allowlisted file ${rel}" >&2
    exit 1
  fi
  mkdir -p "$(dirname "${dst}")"
  cp -a "${src}" "${dst}"
}

echo "==> export from vault: ${ROOT}"
echo "    staging -> ${STAGE}"
echo "    dest    -> ${DEST} (clean=${CLEAN})"

# 1. Root docs
for f in README.md NOTICE.md LICENSE CONTRIBUTING.md; do
  copy_file "${f}"
done

# Public thin AGENTS.md and docs/README.md come from docs/export/
cp -a "${ROOT}/docs/export/AGENTS.md" "${STAGE}/AGENTS.md"
mkdir -p "${STAGE}/docs"
cp -a "${ROOT}/docs/export/README.md" "${STAGE}/docs/README.md"

# Public thin .gitignore
cat > "${STAGE}/.gitignore" <<'EOF'
# Dependencies & build output
node_modules/
.env
*.log
.DS_Store

# Cloned product repos (live in their own Fairy-Ring/FR-* repos)
vendor/*
!vendor/README.md

# Downloaded period caches & client archives (never commit Jagex assets)
cache/*
!cache/README.md

# Python bytecode
__pycache__/
*.pyc
EOF

# 2. GitHub issue templates (modern YAML forms)
for f in \
  .github/ISSUE_TEMPLATE/config.yml \
  .github/ISSUE_TEMPLATE/context-request.yml \
  .github/ISSUE_TEMPLATE/docs-issue.yml; do
  copy_file "${f}"
done

# 3. Architecture decisions
mkdir -p "${STAGE}/docs/decisions"
for f in "${ROOT}"/docs/decisions/*.md; do
  [[ -f "${f}" ]] || continue
  cp -a "${f}" "${STAGE}/docs/decisions/$(basename "${f}")"
done

# 4. Research policy, authenticity ledgers, and RuneScript manual (explicit allowlist)
for f in \
  docs/research/METHOD.md \
  docs/research/authenticity-stance.md \
  docs/research/deviations.md \
  docs/research/period-faults.md \
  docs/research/softpass.md \
  docs/research/PROVENANCE-UPSTREAM-PINS.md \
  docs/research/runescript/README.md \
  docs/research/runescript/overview.md \
  docs/research/runescript/layout.md \
  docs/research/runescript/syntax.md \
  docs/research/runescript/types.md \
  docs/research/runescript/triggers.md \
  docs/research/runescript/runtime.md \
  docs/research/runescript/patterns.md \
  docs/research/runescript/pack-and-prove.md \
  docs/research/runescript/failures.md \
  docs/research/runescript/living-notes.md \
  docs/research/runescript/paths.md; do
  copy_file "${f}"
done

# 5. Public progress board & Open Accuracy Gaps export
mkdir -p "${STAGE}/docs/progress"
for f in index.html README.md gaps.html gaps.json; do
  cp -a "${ROOT}/docs/export/progress/${f}" "${STAGE}/docs/progress/${f}"
done

# 6. Contributor runbooks (explicit allowlist — internal lab/harness runbooks stay in vault)
for f in \
  docs/runbooks/isolation.md \
  docs/runbooks/smoke-start.md \
  docs/runbooks/vendor-layout.md \
  docs/runbooks/playable.md \
  docs/runbooks/client-ts.md; do
  copy_file "${f}"
done

# 7. Vendor & cache indexes
copy_file "vendor/README.md"
copy_file "cache/README.md"

# 8. Curated public helper & research-lint scripts (explicit allowlist — never wildcard!)
for f in \
  scripts/apply-isolation-config.sh \
  scripts/cleanup-test-accounts.sh \
  scripts/deploy-client-ts.sh \
  scripts/export-public-workspace.sh \
  scripts/fetch-openrs2-cache.sh \
  scripts/fetch-openrs2-client.sh \
  scripts/publish-public-board.sh \
  scripts/research_common.py \
  scripts/research_dialogue_check.py \
  scripts/research_lint.py \
  scripts/research_toml_merge.py \
  scripts/research_unknowns.py \
  scripts/snapshot-status.sh \
  scripts/test_research_tools.py \
  scripts/unpack-openrs2-pack200.py \
  scripts/verify-client-cache-parity.mjs \
  scripts/wiki-dump-extract.py; do
  copy_file "${f}"
done

# 9. Scrub local workstation / evidence paths in exported markdown docs
PYTHONDONTWRITEBYTECODE=1 python3 - "${STAGE}" <<'PY'
import os, re, sys

stage = sys.argv[1]
replacements = [
    (re.compile(r"`/Users/[^`/\s]+/experiments/274bot/docs/superpowers/adr/0018-fairy-ring-is-a-downstream-consumer\.md`"), "`274bot` ADR 0018"),
    (re.compile(r"/Users/[^/\s)]+/experiments/274bot/docs/superpowers/adr/0018-fairy-ring-is-a-downstream-consumer\.md"), "274bot ADR 0018"),
    (re.compile(r"`/Volumes/[^`/\s]+/fairy-ring-evidence/([^`]+)`"), r"the archived evidence report (`\1`)"),
    (re.compile(r"/Volumes/[^/\s]+/fairy-ring-evidence/([^\s)]+)"), r"archived evidence (`\1`)"),
    (re.compile(r"[^\s`/]+/FR-client-bothost"), "the 274bot client fork (`FR-client-bothost`)"),
]

for root, _, files in os.walk(stage):
    for fn in files:
        if not fn.endswith(".md"):
            continue
        fp = os.path.join(root, fn)
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
        new_txt = txt
        for pat, rep in replacements:
            new_txt = pat.sub(rep, new_txt)
        if new_txt != txt:
            with open(fp, "w", encoding="utf-8") as f:
                f.write(new_txt)
PY

# 10. Generate PUBLIC_EXPORT.md manifest
{
  echo "# Public export manifest"
  echo
  echo "Source of truth: FR-vault (export is a curated copy, not a parallel product)."
  echo "Policy: Decision 011 — explicit allowlist enforced against \`docs/export/REQUIRED.txt\`."
  echo
  echo '```'
  (cd "${STAGE}" && find . -type f ! -name PUBLIC_EXPORT.md | LC_ALL=C sort)
  echo '```'
} > "${STAGE}/PUBLIC_EXPORT.md"

# 11. Verify REQUIRED.txt and fail-closed hygiene gate on staged output
verify_tree() {
  local dir="$1"
  local missing=0
  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line%%#*}"
    line="$(echo "${line}" | xargs)"
    [[ -z "${line}" ]] && continue
    if [[ ! -f "${dir}/${line}" ]]; then
      echo "FAIL: missing required public path: ${line}" >&2
      missing=1
    fi
  done < "${REQUIRED_LIST}"
  [[ "${missing}" -eq 0 ]] || exit 1

  # Fail-closed hygiene check (skip export-public-workspace.sh itself, which contains the scrub regexes)
  local hits
  hits="$(PYTHONDONTWRITEBYTECODE=1 python3 - "${dir}" <<'PY'
import os, re, sys
root = sys.argv[1]
extra = os.environ.get("EXPORT_HYGIENE_EXTRA_REGEX", "").strip()
pat = re.compile(r"(/Users/|/Volumes/|/home/)" + (f"|({extra})" if extra else ""))
found = []
for r, ds, fs in os.walk(root):
    if ".git" in ds:
        ds.remove(".git")
    for fn in sorted(fs):
        rel = os.path.relpath(os.path.join(r, fn), root)
        if rel == "scripts/export-public-workspace.sh":
            continue
        fp = os.path.join(r, fn)
        try:
            with open(fp, "r", encoding="utf-8", errors="strict") as f:
                for i, line in enumerate(f, 1):
                    if pat.search(line):
                        found.append(f"{rel}:{i}: {line.strip()[:120]}")
        except UnicodeDecodeError:
            pass
if found:
    print("\n".join(found))
    sys.exit(1)
PY
  )" || {
    echo "FAIL: hygiene check found private paths/hostnames in export:" >&2
    echo "${hits}" >&2
    exit 1
  }
}

verify_tree "${STAGE}"

# 12. Sync into DEST
mkdir -p "${DEST}"
RSYNC_ARGS=(-a)
if [[ "${CLEAN}" -eq 1 ]]; then
  RSYNC_ARGS+=(--delete)
fi

rsync "${RSYNC_ARGS[@]}" \
  --exclude '.git/' \
  "${STAGE}/" "${DEST}/"

verify_tree "${DEST}"

echo "==> export OK: $(find "${DEST}" -path "${DEST}/.git" -prune -o -type f -print | wc -l | tr -d ' ') files, 0 hygiene hits"
