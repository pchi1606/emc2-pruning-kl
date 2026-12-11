#!/usr/bin/env python3
"""WO-4 analysis v2 for EMC2 Candidate 2 (PLAN-v11 + PLAN-v12).

Computes, from the S1C harvest's retained per-position record v2
files ONLY (plus the filed manifests for achieved counts):
  - per-cell point estimates and bootstrap CIs (KL, flip rate,
    change in log perplexity) under the Section 2 protocol;
  - BF-2 IN REGISTERED FORM (PLAN-v12 section D): per-resample
    ratios from per-sequence KL and per-sequence change in log
    perplexity, max/min re-selected per resample, spread per
    resample, seed 23, 1,000 resamples; per-cell ratio intervals
    from the same joint resamples;
  - BF-1 as registered (reported; expected not testable);
  - BF-3 mass arm on the full-position noise control, decile shares
    with bootstrap intervals; BF-3 class arm as a descriptive table;
  - margin-stratified flip analysis (REF-M2);
  - the Felicio KL-to-flip relation on the 59 x 5 distinct-variant
    per-sequence points (REF-M2; R-B lower draw 2 excluded — its
    per-position file is byte-identical to R-B lower, so pooling over
    all six variants double-counts it; fix loop 11, panel-9 N1);
  - the SK-M5 decomposition and Monte Carlo null;
  - the descriptive per-sequence flip analysis (SK-M2);
  - analytic FLOPs per token per variant (PLAN-v12 section G).

Usage: python3 analysis_v2.py [harvest_dir] [out_json]
Defaults: harvest/s1c and analysis-v2-output.json beside this script.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HARVEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "harvest" / "s1c"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "analysis-v2-output.json"

DT = np.dtype([("kl", "<f4"), ("dnll", "<f4"), ("flip", "u1"),
               ("cls", "u1"), ("mref", "<f4"), ("mvar", "<f4"),
               ("stok", "<i4"), ("slr", "<f4")])
assert DT.itemsize == 26, DT.itemsize
SEQ = 511
CELLS = ["ra-lower", "ra-upper", "rb-lower", "rb-upper"]
SENS = ["ra-lower-d2", "rb-lower-d2"]
CONTROLS = ["identity", "noise"]
ALL = CELLS + SENS + CONTROLS
SEED, RES = 23, 1000


def load(tag):
    """Read HARVEST/perpos-{tag}.bin as a structured DT array, asserting that its byte length is a multiple of the record size and its record count is a multiple of SEQ. Return the records reshaped to one row of SEQ positions per sequence."""
    data = (HARVEST / f"perpos-{tag}.bin").read_bytes()
    assert len(data) % DT.itemsize == 0, (tag, len(data))
    arr = np.frombuffer(data, dtype=DT)
    n = len(arr)
    assert n % SEQ == 0, (tag, n)
    return arr.reshape(n // SEQ, SEQ)


def seq_sums(arr):
    """Return per-sequence float64 sums over axis 1 of the kl, dnll, flip, and slr fields of arr, keyed as kl, dnll, flips, and slr."""
    return {
        "kl": arr["kl"].astype(np.float64).sum(axis=1),
        "dnll": arr["dnll"].astype(np.float64).sum(axis=1),
        "flips": arr["flip"].astype(np.float64).sum(axis=1),
        "slr": arr["slr"].astype(np.float64).sum(axis=1),
    }


def boot_idx(n_seq):
    """Return a RES-by-n_seq array of bootstrap sequence indices drawn from 0 to n_seq - 1 using a PCG64 generator seeded with SEED."""
    rng = np.random.Generator(np.random.PCG64(SEED))
    return rng.integers(0, n_seq, size=(RES, n_seq))


def ci(vals):
    """Return the 2.5th and 97.5th percentiles of vals as a two-element list of floats."""
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return [float(lo), float(hi)]


def rankdata(a):
    """Return one-based ranks of a, assigning tied values the average of the ranks they span."""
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
    """Return the Spearman correlation of x and y as the Pearson correlation of their rankdata values, converted to float."""
    rx, ry = rankdata(x), rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def decile_share(kl_flat, k):
    """Clip kl_flat at zero and return the fraction of its total contributed by its k largest values, or 0.0 when the clipped total is not positive."""
    clipped = np.clip(kl_flat, 0.0, None)
    total = clipped.sum()
    if total <= 0:
        return 0.0
    srt = np.sort(clipped)[::-1]
    return float(srt[:k].sum() / total)


def main():
    """Load every cell, sensitivity variant, and control per-position file and the variant manifests, then compute per-cell estimates and bootstrap intervals, the BF-1, BF-2, and BF-3 results, margin and pooled-correlation analyses, analytic FLOPs, and the identity floor. Write the assembled results as JSON to OUT, print a summary, and return None."""
    out = {"harvest": str(HARVEST), "cells": {}}
    raw = {t: load(t) for t in ALL}
    ss = {t: seq_sums(raw[t]) for t in ALL}
    n_seq = raw[CELLS[0]].shape[0]
    n_pos = n_seq * SEQ
    idx = boot_idx(n_seq)
    ntok_b = np.full(RES, n_seq * SEQ, dtype=np.float64)

    # ---- per-cell estimates + CIs ------------------------------------
    for t in ALL:
        s = ss[t]
        kl_pt = float(s["kl"].sum() / n_pos)
        dn_pt = float(s["dnll"].sum() / n_pos)
        fl_pt = float(s["flips"].sum() / n_pos)
        rec = {"n_positions": int(n_pos), "n_seq": int(n_seq),
               "kl": kl_pt, "dlnppl": dn_pt, "flip_rate": fl_pt,
               "flip_count": int(s["flips"].sum())}
        for name, key in (("kl", "kl"), ("dlnppl", "dnll"), ("flip_rate", "flips")):
            vals = s[key][idx].sum(axis=1) / ntok_b
            rec[name + "_ci"] = ci(vals)
        # SK-M5: Monte Carlo KL from the sampled-token log-ratios
        slr = raw[t]["slr"].astype(np.float64)
        rec["mc_kl"] = float(slr.mean())
        rec["mc_kl_se"] = float(slr.std() / np.sqrt(slr.size))
        rec["decomposition_gap"] = dn_pt - kl_pt  # E_q[l] - E_pref[l]
        out["cells"][t] = rec

    # ---- BF-2 registered form ----------------------------------------
    kl_b = {t: ss[t]["kl"][idx].sum(axis=1) for t in CELLS}
    dn_b = {t: ss[t]["dnll"][idx].sum(axis=1) for t in CELLS}
    ratios_b = {t: kl_b[t] / dn_b[t] for t in CELLS}
    R = np.stack([ratios_b[t] for t in CELLS], axis=1)
    spread_b = R.max(axis=1) / R.min(axis=1)
    point_ratios = {t: out["cells"][t]["kl"] / out["cells"][t]["dlnppl"]
                    for t in CELLS}
    estimable = all(out["cells"][t]["dlnppl"] >= 0.05 for t in CELLS)
    spread_pt = max(point_ratios.values()) / min(point_ratios.values())
    spread_ci = ci(spread_b)
    out["bf2"] = {
        "form": "registered (PLAN-v12 section D)",
        "estimable": bool(estimable),
        "point_ratios": point_ratios,
        "ratio_cis": {t: ci(ratios_b[t]) for t in CELLS},
        "point_spread": float(spread_pt),
        "spread_ci": spread_ci,
        "fires": bool(estimable and spread_pt >= 2.0 and spread_ci[0] > 2.0),
    }

    # ---- BF-1 as registered ------------------------------------------
    mans = {t: json.loads((HARVEST / f"variant-{t}.json").read_text())
            for t in CELLS + SENS}
    pairs = []
    tags = CELLS + SENS
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            a, b = tags[i], tags[j]
            sa, sb = ss[a], ss[b]
            klr_b = (sa["kl"][idx].sum(axis=1) / sb["kl"][idx].sum(axis=1))
            # Fix loop 13 (panel-11 MINOR-2 / skeptic K13): file the BF-1
            # ratio interval in max/min orientation alongside the
            # pair-order interval. kl_ratio is max/min; kl_ratio_ci is
            # pair order (a/b), so the max/min interval is the exact
            # reciprocal [1/ci[1], 1/ci[0]]. The manuscript prints the
            # reciprocals [1.262, 1.464] and [1.529, 1.638]; the filed
            # pair-order intervals sit below 1.5 and trap a reader who
            # checks without inverting.
            klr_ci = ci(klr_b)
            klr_ci_maxmin = [1.0 / klr_ci[1], 1.0 / klr_ci[0]]
            sha = mans[a].get("achieved_share")
            shb = mans[b].get("achieved_share")
            if sha is None and "blocks_removed" in mans[a]:
                sha = len(mans[a]["blocks_removed"]) * 100663296 / 3212749824
            if shb is None and "blocks_removed" in mans[b]:
                shb = len(mans[b]["blocks_removed"]) * 100663296 / 3212749824
            pairs.append({
                "pair": [a, b],
                "cross_recipe": bool(a.split("-")[0] != b.split("-")[0]),
                "dlnppl_diff": abs(out["cells"][a]["dlnppl"] - out["cells"][b]["dlnppl"]),
                "kl_ratio": max(out["cells"][a]["kl"], out["cells"][b]["kl"])
                            / min(out["cells"][a]["kl"], out["cells"][b]["kl"]),
                "kl_ratio_ci": klr_ci,
                "kl_ratio_ci_maxmin": klr_ci_maxmin,
                "share_diff_pp": (abs(sha - shb) * 100.0
                                  if sha is not None and shb is not None else None),
                "both_estimable": bool(out["cells"][a]["dlnppl"] > 0.005
                                       and out["cells"][b]["dlnppl"] > 0.005),
            })
    def bf1_fires(p):
        """Return True exactly when p is both-estimable, dlnppl_diff is at most 0.02, kl_ratio is at least 1.5 with its interval lower bound above 1.5, and share_diff_pp is None or at most 0.5."""
        return bool(p["both_estimable"] and p["dlnppl_diff"] <= 0.02
                    and p["kl_ratio"] >= 1.5 and p["kl_ratio_ci"][0] > 1.5
                    and (p["share_diff_pp"] is None or p["share_diff_pp"] <= 0.5))
    matched = [p for p in pairs
               if p["cross_recipe"]
               and p["pair"][0].split("-")[1] == p["pair"][1].split("-")[1]
               and "d2" not in p["pair"][0] and "d2" not in p["pair"][1]]
    out["bf1"] = {"pairs": pairs,
                  "matched_pairs": matched,
                  "any_pair_fires": bool(any(
                      bf1_fires(p) for p in pairs if p["cross_recipe"])),
                  "testable_on_grid": bool(any(
                      p["dlnppl_diff"] <= 0.02 for p in pairs if p["cross_recipe"]))}

    # ---- BF-3 mass arm (full-position noise control) ------------------
    k_ceil = -(-n_pos // 10)
    mass = {}
    for t in CELLS + SENS + ["noise"]:
        kl_flat = raw[t]["kl"].astype(np.float64).ravel()
        pt = decile_share(kl_flat, k_ceil)
        kl_seq = np.clip(raw[t]["kl"].astype(np.float64), 0, None)
        shares_b = np.empty(RES)
        for r in range(RES):
            sample = kl_seq[idx[r]].ravel()
            shares_b[r] = decile_share(sample, k_ceil)
        mass[t] = {"share": pt, "share_ci": ci(shares_b)}
    noise_share = mass["noise"]["share"]
    out["bf3_mass"] = {
        "decile_count": int(k_ceil), "shares": mass,
        "noise_share": noise_share,
        "fires_by_cell": {t: bool(mass[t]["share"] >= 0.50
                                  and mass[t]["share"] > noise_share)
                          for t in CELLS + SENS},
    }
    out["bf3_mass"]["fires"] = bool(any(out["bf3_mass"]["fires_by_cell"].values()))

    # ---- BF-3 class arm, descriptive ----------------------------------
    classes = {}
    for t in ALL:
        cls = raw[t]["cls"].ravel()
        fl = raw[t]["flip"].ravel()
        tot_fl = int(fl.sum())
        rows = {}
        for c in range(4):
            m = cls == c
            rows[str(c)] = {
                "positions": int(m.sum()),
                "position_share": float(m.sum() / n_pos),
                "flips": int(fl[m].sum()),
                "flip_share": float(fl[m].sum() / tot_fl) if tot_fl else 0.0,
            }
            rows[str(c)]["ratio"] = (rows[str(c)]["flip_share"]
                                     / rows[str(c)]["position_share"]
                                     if rows[str(c)]["position_share"] else 0.0)
        classes[t] = rows
    out["bf3_class_descriptive"] = classes

    # ---- margin-stratified flips (descriptive) -------------------------
    margins = {}
    for t in CELLS + SENS:
        mr = raw[t]["mref"].astype(np.float64).ravel()
        fl = raw[t]["flip"].astype(np.float64).ravel()
        edges = np.percentile(mr, np.arange(10, 100, 10))
        bins = np.digitize(mr, edges)
        rows = []
        for b in range(10):
            m = bins == b
            rows.append({"decile": b + 1, "positions": int(m.sum()),
                         "flip_rate": float(fl[m].mean()) if m.sum() else None})
        low_half = mr <= np.median(mr)
        margins[t] = {"by_decile": rows,
                      "flip_rate_lowest_margin_half": float(fl[low_half].mean()),
                      "flip_share_lowest_margin_half":
                          float(fl[low_half].sum() / fl.sum()) if fl.sum() else 0.0}
    out["margin_stratification"] = margins

    # ---- Felicio relation + SK-M2 descriptive ---------------------------
    # Pooled over the FIVE DISTINCT variants only (fix loop 11,
    # panel-9 N1): R-B lower draw 2 is byte-identical to R-B lower,
    # so pooling over all six double-counts that variant. Per-cell
    # rows still cover all six scored variants (values unchanged).
    DISTINCT = CELLS + ["ra-lower-d2"]
    fk_x, fk_y, sk_x, sk_y = [], [], [], []
    per_seq_rows = []
    for t in CELLS + SENS:
        kl_seq_mean = ss[t]["kl"] / SEQ
        fl_seq = ss[t]["flips"] / SEQ
        dn_seq = ss[t]["dnll"] / SEQ
        if t in DISTINCT:
            fk_x.extend(kl_seq_mean.tolist()); fk_y.extend(fl_seq.tolist())
            sk_x.extend(dn_seq.tolist()); sk_y.extend(fl_seq.tolist())
        per_seq_rows.append({"cell": t,
                             "spearman_kl_flip": spearman(kl_seq_mean, fl_seq),
                             "spearman_dlnppl_flip": spearman(dn_seq, fl_seq)})
    out["felicio_kl_flip"] = {
        "n_points": len(fk_x),
        "spearman_pooled": spearman(np.array(fk_x), np.array(fk_y)),
        "pearson_pooled": float(np.corrcoef(fk_x, fk_y)[0, 1]),
        "per_cell": per_seq_rows,
        "note": "pooled over the five distinct variants; R-B lower draw 2 excluded (byte-identical to R-B lower)",
        "label": "descriptive; no registered threshold (REF-M2)"}
    out["flip_vs_dlnppl_descriptive"] = {
        "n_points": len(sk_x),
        "spearman_pooled": spearman(np.array(sk_x), np.array(sk_y)),
        "pearson_pooled": float(np.corrcoef(sk_x, sk_y)[0, 1]),
        "note": "pooled over the five distinct variants; R-B lower draw 2 excluded (byte-identical to R-B lower)",
        "label": "descriptive; no registered threshold (SK-M2)"}

    # ---- analytic FLOPs (PLAN-v12 section G) ----------------------------
    TOTAL, EMB = 3212749824, 128256 * 3072
    BLOCK_PARAMS, CHAN_PARAMS, D_MODEL, CBAR = 100663296, 9216, 3072, 256
    flops = {}
    for t in ALL:
        man = mans.get(t) or json.loads((HARVEST / f"variant-{t}.json").read_text())
        if t.startswith("ra"):
            removed = man["achieved_channels_removed"] * CHAN_PARAMS
            layers = 28
        elif t.startswith("rb"):
            removed = len(man["blocks_removed"]) * BLOCK_PARAMS
            layers = 28 - len(man["blocks_removed"])
        else:
            removed, layers = 0, 28
        P = TOTAL - EMB - removed
        flops[t] = {"nonembedding_params": int(P), "layers": layers,
                    "flops_per_token": float(2 * P + 4 * layers * D_MODEL * CBAR)}
    out["flops"] = flops

    # ---- identity floor --------------------------------------------------
    idkl = np.abs(raw["identity"]["kl"].astype(np.float64).ravel())
    out["identity_floor"] = {"mean_abs_kl": float(idkl.mean()),
                             "p999_abs_kl": float(np.percentile(idkl, 99.9)),
                             "max_abs_kl": float(idkl.max()),
                             "flips": int(raw["identity"]["flip"].sum())}

    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps({
        "bf2": out["bf2"],
        "bf1_testable": out["bf1"]["testable_on_grid"],
        "bf1_fires": out["bf1"]["any_pair_fires"],
        "bf3_mass_fires": out["bf3_mass"]["fires"],
        "cells": {t: {k: out["cells"][t][k] for k in ("kl", "dlnppl", "flip_rate")}
                  for t in ALL},
    }, indent=1))


if __name__ == "__main__":
    main()
