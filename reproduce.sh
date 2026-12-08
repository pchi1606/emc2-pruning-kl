#!/bin/bash
# WO-6 reproduction package — one command: ./reproduce.sh
# Reproduces every printed number of manuscript/rebuild/main.pdf from the
# vendored S1C per-position records, on CPU, in this directory.
#   1. analysis_v2.py  (WO-4 engine) on inputs/ -> outputs/analysis-fresh.json
#   2. recompute_v2.py (clean-room, plan-text only) on inputs/ + the fresh
#      analysis -> outputs/recompute-fresh.json
#   2b. recompute_pooled_5variant.py (fix loop 7) on inputs/ ->
#      outputs/pooled-5variant.json — pooled KL-to-flip correlations
#      over the five distinct variants (295 points); the WO-4 pooled
#      values double-count R-B lower draw 2 (byte-identical to R-B
#      lower), so the paper prints the corrected values.
#   3. verify_numbers.py compares fresh vs filed WO-4 outputs value by
#      value, and checks every printed number in the manuscript against
#      the FRESH values; writes outputs/VERIFICATION-RECORD.md
# Requirements: Python 3.10+ and numpy (pip install numpy). No GPU, no
# network, no Kaggle. Exit code 0 means every check passed.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p outputs

echo "== dependency check =="
python3 -c "import sys; assert sys.version_info >= (3, 10), sys.version" \
  || { echo "FAIL: Python 3.10+ required"; exit 2; }
python3 -c "import numpy; print('numpy', numpy.__version__)" \
  || { echo "FAIL: numpy is required (pip install numpy)"; exit 2; }

echo "== inputs integrity =="
( cd inputs && sha256sum -c SHA256SUMS )

echo "== stage 1: WO-4 analysis from the vendored per-position records =="
python3 src/analysis_v2.py inputs outputs/analysis-fresh.json

echo "== stage 2: clean-room recomputation against the fresh analysis =="
python3 src/recompute_v2.py inputs outputs/analysis-fresh.json outputs/recompute-fresh.json

echo "== stage 2b: pooled correlations over the five distinct variants =="
python3 src/recompute_pooled_5variant.py inputs outputs/pooled-5variant.json

echo "== stage 3: fresh-vs-filed comparison and printed-number check =="
python3 src/verify_numbers.py

echo
echo "REPRODUCTION COMPLETE — see outputs/VERIFICATION-RECORD.md"
