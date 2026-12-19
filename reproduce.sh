#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export RUN="${RUN:-scratch/reproduce}" PYTHONDONTWRITEBYTECODE=1
if [[ -z "${BBA:-}" ]]; then
  cargo build --offline --locked --release
  export BBA="${CARGO_TARGET_DIR:-target}/release/bba"
fi
python3 study/checks.py check
for phase in prior plan score; do
  python3 study/run.py dev "$phase"
done
python3 study/run.py fit
for phase in prior plan score; do
  python3 study/run.py transfer "$phase"
  if [[ -n "${DATA:-}" ]]; then python3 study/run.py history "$phase"; fi
  python3 study/seal.py "$phase"
done
python3 study/report.py
python3 study/checks.py extra
for item in checks.json transfer.json verdicts.csv; do cmp "evidence/$item" "$RUN/$item"; done
if [[ -n "${DATA:-}" ]]; then cmp evidence/history.json "$RUN/history.json"; fi
cmp paper/plot.tex "$RUN/plot.tex"
python3 study/trace.py transfer03 solo max learned
