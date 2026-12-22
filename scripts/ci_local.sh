#!/usr/bin/env bash
# Local mirror of .github/workflows/ci.yml, used while GitHub Actions is unavailable for the private repo.
# Runs on a clean worktree of HEAD (or the ref given), so uncommitted files and a live benchmark run don't affect it.
set -euo pipefail
REF=${1:-HEAD}
ROOT=$(git rev-parse --show-toplevel)
GATE=${EVAL_GATE_DIR:-$ROOT/../arabic-eval-gate}
TMP=$(mktemp -d)
trap 'git -C "$ROOT" worktree remove --force "$TMP" >/dev/null 2>&1 || true' EXIT
git -C "$ROOT" worktree add -q "$TMP" "$REF"
cd "$TMP"
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
echo "== tests + gold replay";        python -m pytest -q
echo "== results regenerate cleanly"
python scripts/make_results.py >/dev/null
python scripts/make_paper_assets.py >/dev/null
python scripts/drift_report.py >/dev/null
git diff --exit-code --stat eval/results.md eval/gate eval/drift.md paper/tables
echo "== eval gate (arabic-eval-gate)"
PYTHONPATH="$GATE" python -m evalgate.cli --predictions eval/gate/retail__openai_gpt-oss-20b.jsonl \
  --metrics exact --baseline eval/gate-baseline.json --tolerance 0.10 --slice-tolerance 0.20 \
  --min-slice-size 5 --comment false --out-dir .gate | tee .gate.log | grep -q "passed" || { cat .gate.log; exit 1; }
echo "== secrets"
if command -v gitleaks >/dev/null; then gitleaks detect --source . --log-opts="--all" --no-banner
else
  # fallback until gitleaks is installed: no key-like strings anywhere in history, and .env never committed
  ! git log --all -p | grep -E "gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}" >/dev/null
  ! git log --all --name-only --format= | grep -qx ".env"
  echo "gitleaks not installed: ran the fallback pattern scan only"
fi
echo "LOCAL CI PASSED ($(git rev-parse --short HEAD))"
