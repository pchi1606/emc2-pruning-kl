#!/usr/bin/env python3
"""Clean-room recomputation for the S1C analysis (PLAN-v11 Section 2 +
PLAN-v12). Written from the two plan texts only; reads ONLY the
retained per-position record v2 files. It does not read analysis_v2.py.
Compares against analysis-v2-output.json: deterministic quantities to
1e-6 relative; bootstrap CI bounds to 1% relative OR identical BF
verdicts (verdict agreement is binding, per PLAN-v11 Step 5's check).

Usage: python3 recompute_v2.py [harvest_dir] [analysis_json] [out_json]
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
HARVEST = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "harvest" / "s1c"
ANA = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "analysis-v2-output.json"
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "recompute-v2-output.json"

REC = struct.Struct("<ffBBffif")
SEQ = 511
CELLS = ["ra-lower", "ra-upper", "rb-lower", "rb-upper"]
SENS = ["ra-lower-d2", "rb-lower-d2"]
ALL = CELLS + SENS + ["identity", "noise"]


def load(tag):
    """Read and unpack HARVEST/perpos-{tag}.bin as REC records, asserting that the byte length is a multiple of the record size and the record count is a multiple of SEQ. Return a dictionary of float64 column arrays keyed kl, dnll, flip, cls, mref, mvar, stok, and slr, together with the number of sequences."""
    data = (HARVEST / f"perpos-{tag}.bin").read_bytes()
    assert len(data) % REC.size == 0
    n = len(data) // REC.size
    cols = list(zip(*REC.iter_unpack(data)))
    arr = {k: np.array(cols[i], dtype=np.float64)
           for i, k in enumerate(("kl", "dnll", "flip", "cls",
                                  "mref", "mvar", "stok", "slr"))}
    assert n % SEQ == 0
    return arr, n // SEQ


def pct(vals, q):
    """Return the linearly interpolated q-th percentile of vals, with q on a 0-to-100 scale, as a float."""
    s = np.sort(vals)
    pos = (len(s) - 1) * q / 100.0
    lo = int(np.floor(pos)); hi = min(lo + 1, len(s) - 1)
    return float(s[lo] + (s[hi] - s[lo]) * (pos - lo))


def main():
    """Read the filed analysis at ANA and independently recompute per-cell values and intervals, BF-2, BF-3 shares, BF-1 intervals, and dispersion diagnostics from the per-position files, recording each comparison and failure. Write the results as JSON to OUT, print comparison, diagnostics, and BF-1 summaries, and exit with status 0 when the comparison failure list is empty and 1 otherwise."""
    ana = json.loads(ANA.read_text())
    out = {"cells": {}, "comparisons": []}
    fails = []

    def cmp(name, mine, filed, rel=1e-6):
        """Compute the difference between mine and filed relative to filed, or the absolute difference when filed is zero, and append a comparison record with name, both values, relative difference, and pass flag to out. Append name to fails when the difference exceeds rel, and return None."""
        d = abs(mine - filed) / max(abs(filed), 1e-300) if filed != 0 else abs(mine - filed)
        ok = d <= rel
        out["comparisons"].append({"name": name, "recomputed": mine,
                                   "filed": filed, "rel_diff": d, "ok": ok})
        if not ok:
            fails.append(name)

    def cmp_ci(name, mine, filed):
        """Compare both bounds of mine against filed through cmp at 1 percent relative tolerance, naming them name[0] and name[1]. Return None."""
        for k in (0, 1):
            cmp(f"{name}[{k}]", mine[k], filed[k], rel=0.01)

    series = {}
    for t in ALL:
        arr, n_seq = load(t)
        n = n_seq * SEQ
        kl_seq = arr["kl"].reshape(n_seq, SEQ).sum(axis=1)
        dn_seq = arr["dnll"].reshape(n_seq, SEQ).sum(axis=1)
        fl_seq = arr["flip"].reshape(n_seq, SEQ).sum(axis=1)
        series[t] = (kl_seq, dn_seq, fl_seq)
        c = {"kl": float(arr["kl"].mean()), "dlnppl": float(arr["dnll"].mean()),
             "flip_rate": float(arr["flip"].mean()),
             "flip_count": int(arr["flip"].sum()),
             "mc_kl": float(arr["slr"].mean())}
        out["cells"][t] = c
        f = ana["cells"][t]
        for k in ("kl", "dlnppl", "flip_rate", "mc_kl"):
            cmp(f"{t}.{k}", c[k], f[k])
        cmp(f"{t}.flip_count", float(c["flip_count"]), float(f["flip_count"]), rel=0.0)
        # per-cell CIs, independent percentile implementation
        rng = np.random.default_rng(np.random.PCG64(23))
        idx = rng.integers(0, n_seq, size=(1000, n_seq))
        for key, s in (("kl", kl_seq), ("dlnppl", dn_seq), ("flip_rate", fl_seq)):
            vals = s[idx].sum(axis=1) / (n_seq * SEQ)
            cmp_ci(f"{t}.{key}_ci", [pct(vals, 2.5), pct(vals, 97.5)], f[key + "_ci"])

    # BF-2 registered, independently implemented
    n_seq = series[CELLS[0]][0].shape[0]
    rng = np.random.default_rng(np.random.PCG64(23))
    idx = rng.integers(0, n_seq, size=(1000, n_seq))
    R = []
    for t in CELLS:
        kl_seq, dn_seq, _ = series[t]
        R.append(kl_seq[idx].sum(axis=1) / dn_seq[idx].sum(axis=1))
    R = np.stack(R, axis=1)
    spread = R.max(axis=1) / R.min(axis=1)
    my_spread_ci = [pct(spread, 2.5), pct(spread, 97.5)]
    cmp_ci("bf2.spread_ci", my_spread_ci, ana["bf2"]["spread_ci"])
    my_ratios = {t: out["cells"][t]["kl"] / out["cells"][t]["dlnppl"] for t in CELLS}
    for t in CELLS:
        cmp(f"bf2.ratio.{t}", my_ratios[t], ana["bf2"]["point_ratios"][t])
        cmp_ci(f"bf2.ratio_ci.{t}", [pct(R[:, CELLS.index(t)], 2.5),
                                     pct(R[:, CELLS.index(t)], 97.5)],
               ana["bf2"]["ratio_cis"][t])
    my_fires = bool(ana["bf2"]["estimable"]
                    and max(my_ratios.values()) / min(my_ratios.values()) >= 2.0
                    and my_spread_ci[0] > 2.0)
    out["bf2"] = {"spread_ci": my_spread_ci, "fires": my_fires,
                  "verdict_agrees": bool(my_fires == ana["bf2"]["fires"])}
    if not out["bf2"]["verdict_agrees"]:
        fails.append("bf2.verdict")

    # BF-3 mass-arm point shares
    n_pos = n_seq * SEQ
    k = -(-n_pos // 10)
    def share(tag):
        """Load tag, clip its KL values at zero, and return the fraction of the clipped total contributed by the enclosing k largest values, where k is the ceiling of one tenth of the position count."""
        arr, _ = load(tag)
        cl = np.clip(arr["kl"], 0, None)
        srt = np.sort(cl)[::-1]
        return float(srt[:k].sum() / cl.sum())
    for t in CELLS + SENS + ["noise"]:
        cmp(f"bf3.share.{t}", share(t), ana["bf3_mass"]["shares"][t]["share"])
    my_bf3 = any(share(t) >= 0.50 and share(t) > share("noise")
                 for t in CELLS + SENS)
    out["bf3_fires"] = bool(my_bf3)
    if bool(my_bf3) != bool(ana["bf3_mass"]["fires"]):
        fails.append("bf3.verdict")

    # BF-1 intervals (fix loop 13, panel-11 MINOR-2 / skeptic K13):
    # the filed kl_ratio_ci is pair-order (a/b) while kl_ratio is
    # max/min, and the manuscript prints the exact reciprocals
    # ([1.262, 1.464] and [1.529, 1.638] for the two matched pairs).
    # Recompute each pair's ratio CI from the raw per-position files
    # with the same bootstrap index stream as the engine (PCG64 seed
    # 23, 1,000 resamples), and check the filed max/min interval is
    # the exact reciprocal of the pair-order interval. This section is
    # NOT part of the 109-comparison count (cell values, BF-2
    # ratios/intervals, BF-3 mass shares only); it has its own pass
    # flag, like the diagnostics section.
    bf1_int = {"pairs": []}
    bf1_fails = []
    rng = np.random.default_rng(np.random.PCG64(23))
    idx = rng.integers(0, n_seq, size=(1000, n_seq))
    for pr in ana["bf1"]["pairs"]:
        a, b = pr["pair"]
        klr_b = series[a][0][idx].sum(axis=1) / series[b][0][idx].sum(axis=1)
        my_ci = [pct(klr_b, 2.5), pct(klr_b, 97.5)]
        filed_ci = pr["kl_ratio_ci"]
        filed_mm = pr.get("kl_ratio_ci_maxmin")
        ok_ci = all(abs(m - f) / max(abs(f), 1e-300) <= 0.01
                    for m, f in zip(my_ci, filed_ci))
        ok_mm = (filed_mm is not None
                 and abs(filed_mm[0] - 1.0 / filed_ci[1]) / (1.0 / filed_ci[1]) <= 1e-12
                 and abs(filed_mm[1] - 1.0 / filed_ci[0]) / (1.0 / filed_ci[0]) <= 1e-12)
        bf1_int["pairs"].append({"pair": pr["pair"], "recomputed_ci": my_ci,
                                 "filed_ci": filed_ci,
                                 "filed_ci_maxmin": filed_mm,
                                 "ci_ok": bool(ok_ci),
                                 "maxmin_ok": bool(ok_mm)})
        if not (ok_ci and ok_mm):
            bf1_fails.append(f"bf1_intervals.{a}/{b}")
    bf1_int["pass"] = not bf1_fails
    out["bf1_intervals"] = bf1_int
    out["bf1_intervals_fails"] = bf1_fails

    # R-B lower dispersion diagnostics (fix loop 11, panel-9 MINOR-5 /
    # skeptic M3): per-sequence KL and change-in-log-perplexity spreads,
    # spans, drop-three fractions, and per-position KL maxima, all
    # recomputed here from the raw per-position files. Per-sequence
    # means over the 59 sequences; sample SD (ddof=1), as in the
    # fix-loop-5 computation the paper's paragraph was built from.
    # The paper prints R-B lower's values and ranges for the other
    # three cells (Results, "The measurement table"); the checks below
    # verify the printed values (R-B lower exact to printed
    # precision) and that the other cells fall inside the printed
    # ranges. This section is NOT part of the 109-comparison count
    # (cell values, BF-2 ratios/intervals, BF-3 mass shares only);
    # it has its own pass flag.
    diag = {}
    diag_fails = []
    for t in CELLS:
        kl_m = series[t][0] / SEQ
        dn_m = series[t][1] / SEQ
        arr_t, _ = load(t)
        kl_sd = float(kl_m.std(ddof=1))
        diag[t] = {
            "kl_seq_sd": kl_sd,
            "kl_seq_span": [float(kl_m.min()), float(kl_m.max())],
            "kl_seq_drop3_fraction": float(np.sort(kl_m)[:-3].std(ddof=1) / kl_sd),
            "kl_pos_max": float(arr_t["kl"].max()),
            "dlnppl_seq_sd": float(dn_m.std(ddof=1)),
            "normal_width": float(2 * 1.96 * kl_sd / np.sqrt(n_seq)),
        }
    printed = {
        "rb-lower": {"kl_seq_sd": 0.536, "kl_seq_span": [1.41, 4.16],
                     "kl_seq_drop3_fraction": 0.63, "kl_pos_max": 49.1,
                     "dlnppl_seq_sd": 0.539, "normal_width": 0.273},
        "ra-lower": {"kl_seq_span": [1.07, 2.03]},
        "ra-upper": {"kl_seq_span": [1.49, 2.49]},
        "rb-upper": {"kl_seq_span": [2.47, 3.79]},
    }
    ranges = {"kl_seq_sd": (0.204, 0.268),
              "kl_pos_max": (15.8, 30.2), "dlnppl_seq_sd": (0.216, 0.266)}
    # kl_seq_drop3_fraction is printed as whole percents (63%; 83 to
    # 87%), so it is checked by rounding to the nearest percent, in
    # the loop below, not by this ranges table.
    for t in CELLS:
        d = diag[t]
        if t == "rb-lower":
            for key, val in printed[t].items():
                if key == "kl_seq_span":
                    ok = (abs(d[key][0] - val[0]) < 0.005
                          and abs(d[key][1] - val[1]) < 0.005)
                elif key == "kl_pos_max":
                    ok = abs(d[key] - val) < 0.05
                elif key == "kl_seq_drop3_fraction":
                    # printed as a whole percent (63%); tolerance is
                    # half a percent, not half a permille
                    ok = round(d[key] * 100) == 63
                else:
                    ok = abs(d[key] - val) < 0.0005
                if not ok:
                    diag_fails.append(f"diagnostics.{t}.{key}")
        else:
            for key, val in printed[t].items():
                ok = (abs(d[key][0] - val[0]) < 0.005
                      and abs(d[key][1] - val[1]) < 0.005)
                if not ok:
                    diag_fails.append(f"diagnostics.{t}.{key}")
            for key, (lo, hi) in ranges.items():
                if not (lo - 0.0005 <= d[key] <= hi + 0.0005):
                    diag_fails.append(f"diagnostics.{t}.{key}")
            # drop-three fraction printed as a whole-percent range
            if round(d["kl_seq_drop3_fraction"] * 100) not in range(83, 88):
                diag_fails.append(f"diagnostics.{t}.kl_seq_drop3_fraction")
    out["diagnostics"] = diag
    out["diagnostics_fails"] = diag_fails
    out["diagnostics_pass"] = not diag_fails

    out["fails"] = fails
    out["pass"] = not fails
    OUT.write_text(json.dumps(out, indent=1))
    print(f"recompute: {len(out['comparisons'])} comparisons, "
          f"{len(fails)} fails -> {'PASS' if not fails else 'FAIL ' + str(fails)}")
    print(f"diagnostics: {'PASS' if out['diagnostics_pass'] else 'FAIL ' + str(diag_fails)}")
    print(f"bf1 intervals: {'PASS' if out['bf1_intervals']['pass'] else 'FAIL ' + str(bf1_fails)}")
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
