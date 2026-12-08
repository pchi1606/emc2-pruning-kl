#!/usr/bin/env python3
"""Pooled KL-to-flip correlations over the FIVE DISTINCT variants
(295 per-sequence points) — fix loop 7 cure for panel 5 item 1.

The WO-4 engine (analysis_v2.py) pooled over CELLS + SENS = 6 variants
(59 x 6 = 354 points) until fix loop 11, but R-B lower draw 2 is
byte-identical to R-B lower, so the pooled values double-count that
variant. This script recomputes the pooled Spearman/Pearson values
over the five distinct variants (ra-lower, ra-upper, rb-lower,
rb-upper, ra-lower-d2) from the same filed per-position record v2
files, using the same per-sequence aggregation and the same Spearman
definition as analysis_v2.py, and cross-checks the 6-variant pooled
values against the 6-variant values preserved in the filed pooled
record (fix loop 11: the engine now pools over the five distinct
variants, so the analysis output no longer carries 6-variant values)
before reporting the corrected 5-variant values.

Usage:
  python3 recompute_pooled_5variant.py HARVEST_DIR OUT_JSON
      [--sums SHA256SUMS] [--filed ANALYSIS_JSON]
HARVEST_DIR holds perpos-<tag>.bin for the six scored variants.
Defaults: --sums is HARVEST_DIR/SHA256SUMS when present, else the
reproduction package's inputs/SHA256SUMS under the track; --filed is
the package's expected/analysis-v2-output.json when the harvest is
the package inputs directory, else the filed WO-4 analysis output
under kaggle-pilot/execution.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

# Same record layout and sequence length as analysis_v2.py.
DT = np.dtype([("kl", "<f4"), ("dnll", "<f4"), ("flip", "u1"),
               ("cls", "u1"), ("mref", "<f4"), ("mvar", "<f4"),
               ("stok", "<i4"), ("slr", "<f4")])
assert DT.itemsize == 26, DT.itemsize
SEQ = 511
DISTINCT = ["ra-lower", "ra-upper", "rb-lower", "rb-upper", "ra-lower-d2"]
ALL6 = DISTINCT + ["rb-lower-d2"]


def rankdata(a):
    """Average ranks for ties; same definition as analysis_v2.py."""
    order = np.argsort(a)
    ranks = np.empty(len(a), dtype=np.float64)
    i = 0
    sa = np.asarray(a)[order]
    while i < len(a):
        j = i
        while j + 1 < len(a) and sa[j + 1] == sa[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(x, y):
    """Spearman rank correlation; same definition as analysis_v2.py."""
    rx, ry = rankdata(x), rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def load(harvest, tag):
    """Load one per-position record v2 file as (n_seq, 511) rows."""
    data = (harvest / f"perpos-{tag}.bin").read_bytes()
    assert len(data) % DT.itemsize == 0, (tag, len(data))
    arr = np.frombuffer(data, dtype=DT)
    n = len(arr)
    assert n % SEQ == 0, (tag, n)
    return arr.reshape(n // SEQ, SEQ)


def seq_series(arr):
    """Per-sequence means; same aggregation as analysis_v2.py seq_sums."""
    return {
        "kl": arr["kl"].astype(np.float64).sum(axis=1) / SEQ,
        "flips": arr["flip"].astype(np.float64).sum(axis=1) / SEQ,
        "dnll": arr["dnll"].astype(np.float64).sum(axis=1) / SEQ,
    }


def pooled(cells, series):
    """Pooled Spearman/Pearson over the given cells' per-sequence points."""
    fk_x, fk_y, sk_x, sk_y = [], [], [], []
    for t in cells:
        s = series[t]
        fk_x.extend(s["kl"].tolist())
        fk_y.extend(s["flips"].tolist())
        sk_x.extend(s["dnll"].tolist())
        sk_y.extend(s["flips"].tolist())
    return {
        "n_points": len(fk_x),
        "spearman_kl_flip": spearman(np.array(fk_x), np.array(fk_y)),
        "pearson_kl_flip": float(np.corrcoef(fk_x, fk_y)[0, 1]),
        "spearman_dlnppl_flip": spearman(np.array(sk_x), np.array(sk_y)),
        "pearson_dlnppl_flip": float(np.corrcoef(sk_x, sk_y)[0, 1]),
    }


def main():
    """Recompute the pooled correlations and write the JSON record."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("harvest", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--sums", type=Path, default=None)
    ap.add_argument("--filed", type=Path, default=None)
    args = ap.parse_args()
    harvest, out = args.harvest, args.out

    if args.sums is not None:
        sums_path = args.sums
    elif (harvest / "SHA256SUMS").exists():
        sums_path = harvest / "SHA256SUMS"
    else:
        # Track layout: harvest is TRACK/kaggle-pilot/execution/harvest/s1c.
        sums_path = (harvest.parents[3] / "manuscript" / "rebuild"
                     / "reproduction" / "inputs" / "SHA256SUMS")
    if args.filed is not None:
        filed_path = args.filed
    elif (harvest.parent / "expected" / "analysis-v2-output.json").exists():
        filed_path = harvest.parent / "expected" / "analysis-v2-output.json"
    else:
        filed_path = (harvest.parents[3] / "kaggle-pilot" / "execution"
                      / "analysis-v2-output.json")

    # 1. Verify the input bytes are the filed harvest (same files the
    # reproduction package vendors, per its inputs/SHA256SUMS).
    sums = {}
    for line in sums_path.read_text().splitlines():
        h, name = line.split()
        sums[name] = h
    for tag in ALL6:
        p = harvest / f"perpos-{tag}.bin"
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert sums[f"perpos-{tag}.bin"] == h, f"hash mismatch {tag}"

    filed = json.loads(filed_path.read_text())
    series = {t: seq_series(load(harvest, t)) for t in ALL6}

    # 2. Cross-check: recomputing over all 6 variants must reproduce
    # the 6-variant pooled values preserved in the filed pooled
    # record (fix loop 11: the WO-4 engine now pools over the five
    # distinct variants, so the analysis JSON no longer carries the
    # 6-variant values; the fix-loop-7 pooled record's
    # filed_6_variant_values_for_comparison preserves them).
    if (harvest.parent / "expected" / "pooled-correlations-5variant.json").exists():
        pooled_path = harvest.parent / "expected" / "pooled-correlations-5variant.json"
    else:
        pooled_path = (harvest.parents[3] / "manuscript" / "rebuild"
                       / "fix-loop-7" / "pooled-correlations-5variant.json")
    filed_pooled = json.loads(pooled_path.read_text())
    six = pooled(ALL6, series)
    f6 = filed_pooled["filed_6_variant_values_for_comparison"]
    for key, mine, theirs in [
            ("spearman_kl_flip", six["spearman_kl_flip"], f6["spearman_kl_flip"]),
            ("pearson_kl_flip", six["pearson_kl_flip"], f6["pearson_kl_flip"]),
            ("spearman_dlnppl_flip", six["spearman_dlnppl_flip"], f6["spearman_dlnppl_flip"]),
            ("pearson_dlnppl_flip", six["pearson_dlnppl_flip"], f6["pearson_dlnppl_flip"])]:
        assert abs(mine - theirs) < 1e-12, (key, mine, theirs)
    assert six["n_points"] == 354 == f6["n_points"]

    # 3. Per-cell Spearman values for the five distinct variants must
    # match the filed per-cell values (they are unaffected by the fix;
    # the per-cell rows still live in the analysis output).
    per_cell = {}
    for t in DISTINCT:
        s = series[t]
        per_cell[t] = {
            "spearman_kl_flip": spearman(s["kl"], s["flips"]),
            "spearman_dlnppl_flip": spearman(s["dnll"], s["flips"]),
        }
    filed_pc = {p["cell"]: p for p in filed["felicio_kl_flip"]["per_cell"]}
    for t in DISTINCT:
        assert abs(per_cell[t]["spearman_kl_flip"]
                   - filed_pc[t]["spearman_kl_flip"]) < 1e-12, t
        assert abs(per_cell[t]["spearman_dlnppl_flip"]
                   - filed_pc[t]["spearman_dlnppl_flip"]) < 1e-12, t

    # 4. The corrected values: pooled over the five distinct variants.
    five = pooled(DISTINCT, series)
    assert five["n_points"] == 295

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "method": ("Pooled Spearman/Pearson over per-sequence means "
                   "(59 sequences per variant), same aggregation and "
                   "Spearman definition as analysis_v2.py; the R-B lower "
                   "draw 2 cell is excluded because its per-position file "
                   "is byte-identical to R-B lower, so including it "
                   "double-counts that variant."),
        "cells_included": DISTINCT,
        "cells_excluded": ["rb-lower-d2 (byte-identical to rb-lower)"],
        "n_points": five["n_points"],
        "spearman_kl_flip": five["spearman_kl_flip"],
        "pearson_kl_flip": five["pearson_kl_flip"],
        "spearman_dlnppl_flip": five["spearman_dlnppl_flip"],
        "pearson_dlnppl_flip": five["pearson_dlnppl_flip"],
        "per_cell": per_cell,
        "filed_6_variant_values_for_comparison": {
            "n_points": six["n_points"],
            "spearman_kl_flip": six["spearman_kl_flip"],
            "pearson_kl_flip": six["pearson_kl_flip"],
            "spearman_dlnppl_flip": six["spearman_dlnppl_flip"],
            "pearson_dlnppl_flip": six["pearson_dlnppl_flip"],
        },
        "inputs_verified_against": str(sums_path),
        "filed_values_compared_against": str(filed_path),
        "filed_6_variant_values_compared_against": str(pooled_path),
    }, indent=1))
    print(json.dumps({k: five[k] for k in (
        "n_points", "spearman_kl_flip", "pearson_kl_flip",
        "spearman_dlnppl_flip", "pearson_dlnppl_flip")}, indent=1))
    print("cross-check vs filed 6-variant values: exact (all four < 1e-12)")


if __name__ == "__main__":
    main()
