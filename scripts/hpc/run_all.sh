#!/usr/bin/env bash
# Reruns every result of the paper, including TabPFN on the open checkpoint, in one go.
#
#   pip install -r requirements.txt tabpfn torch
#   export TABPFN_MODEL_PATH=/path/to/tabpfn-v2.5-classifier-v2.5_real.ckpt
#   bash scripts/hpc/run_all.sh            # about 2-3 hours on one GPU
#
# Step 0 needs internet access to web.archive.org (archive counts of the honest-failure
# projects); skip it with SKIP_ARCHIVE=1 if data/honest_failures.csv already has them.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD/scripts/hpc:${PYTHONPATH:-}"   # local tabpfn_client stand-in
export TABPFN_TOKEN=local                              # the scripts only check that it is set
D=data/TM-RugPull_v2.xlsx

if [ "${SKIP_ARCHIVE:-0}" != "1" ]; then
  echo "== 0. Internet Archive counts for the honest-failure projects"
  python scripts/hpc/collect_honest_failure_archive.py
fi
echo "== 1. Main pipeline (hold-out, time-consistent training, rolling origin)"
python scripts/run_with_tabpfn.py "$D" results
echo "== 2. Leakage audit";            python scripts/leakage_audit.py "$D" results
echo "== 3. Sensitivity analyses";     python scripts/sensitivity_flagged.py "$D" results
echo "== 4. Reproducible feature sets, rolling origin and honest failures"
python scripts/eval_variants.py "$D" results/onchain_source.csv results data/honest_failures.csv
echo "== 5. Tables, figures and numbers of the paper"
python scripts/make_paper_assets.py "$D" results paper
python scripts/make_audit_assets.py "$D" results paper
echo "done: results/ and paper/generated/ are updated"
