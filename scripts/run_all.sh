#!/usr/bin/env bash
# Resumable full run: rerun the same command after a quota stop; finished task x trial rows are skipped.
set -u
MODEL=${1:-openai/gpt-oss-20b}; TRIALS=${2:-4}
export PYTHONIOENCODING=utf-8
for d in retail clinic telecom; do
  python -m khidma.run --domain "$d" --model "$MODEL" --trials "$TRIALS" | cut -c1-160 || exit $?
done
