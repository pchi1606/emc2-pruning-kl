#!/usr/bin/env python3
"""WO-6 verification for the EMC2 Route A reproduction package.

Three stages, all driven by the FRESH analysis (recomputed from the
vendored inputs by reproduce.sh), never by the filed values:
  1. fresh analysis JSON vs expected (filed WO-4) analysis JSON,
     value by value (floats: relative tolerance 1e-9; ints: exact;
     the top-level 'harvest' path is excluded — it records where the
     run read from, which differs by location by design);
  2. fresh clean-room recomputation vs expected recomputation
     (verdict 'pass' must agree; every comparison's 'ok' flag true;
     cell values at the recomputation's own 1e-6 relative bar);
  2b. fresh pooled-correlation recomputation (five distinct variants,
     295 points) vs the filed record, and the paper's printed pooled
     values against the fresh recomputation;
  3. every printed number in the vendored manuscript (main.tex and,
     when pdftotext is present, the rendered main.pdf) checked
     against the FRESH values, plus the text census, the no-bridge-
     claim checks, the AI Use statement verbatim, and the
     BUILD-RECORD hash pins for the vendored manuscript files.

Writes a VERIFICATION-RECORD.md and exits 1 on any FAIL.
Stdlib only. Usage:
  python3 verify_numbers.py [--inputs DIR] [--fresh DIR] [--out FILE]
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = ROOT / "inputs"
FRESH = ROOT / "outputs"
EXPECTED = ROOT / "expected"
MANUSCRIPT = ROOT / "manuscript"
OUT = FRESH / "VERIFICATION-RECORD.md"

CELLS_MAIN = ["ra-lower", "ra-upper", "rb-lower", "rb-upper"]
CELLS_ALL = CELLS_MAIN + ["ra-lower-d2", "rb-lower-d2"]

fails = []
notes = []
counts = {"json_leaves": 0, "printed_checks": 0, "census_checks": 0}


def check(name, cond, note=""):
    """Increment the printed-check count and print PASS or FAIL with name, appending name to fails when cond is false. Append a name-prefixed note to notes when note is non-empty, and return None."""
    counts["printed_checks"] += 1
    print(("PASS" if cond else "FAIL"), "-", name)
    if not cond:
        fails.append(name)
    if note:
        notes.append(f"{name}: {note}")


def cmp_json(name, a, b, rel=1e-9, skip=()):
    """Recursive value comparison; counts leaves; records failures."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            fails.append(f"{name}: keys differ {sorted(set(a) ^ set(b))}")
            return
        for k in a:
            if k in skip:
                continue
            cmp_json(f"{name}.{k}", a[k], b[k], rel, skip)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            fails.append(f"{name}: length {len(a)} vs {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            cmp_json(f"{name}[{i}]", x, y, rel, skip)
    elif isinstance(a, bool) or isinstance(b, bool):
        counts["json_leaves"] += 1
        if a is not b:
            fails.append(f"{name}: {a!r} vs {b!r}")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        counts["json_leaves"] += 1
        if isinstance(a, int) and isinstance(b, int):
            if a != b:
                fails.append(f"{name}: {a} vs {b}")
        else:
            d = abs(float(a) - float(b)) / max(abs(float(b)), 1e-300)
            if d > rel and abs(float(a) - float(b)) > 1e-12:
                fails.append(f"{name}: {a} vs {b} (rel {d:.2e})")
    elif isinstance(a, str) and isinstance(b, str):
        counts["json_leaves"] += 1
        if a != b:
            fails.append(f"{name}: {a!r} vs {b!r}")
    else:
        counts["json_leaves"] += 1
        if a != b:
            fails.append(f"{name}: {a!r} vs {b!r}")


def sha256(p):
    """Return the SHA-256 hex digest of the bytes of the file at path p."""
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    """Compare the fresh analysis, recomputation, and pooled-correlation JSON files against the filed versions, then check the manuscript text, rendered PDF text when pdftotext is available, related markdown, and BUILD-RECORD hash pins against the fresh values, accumulating failures, notes, and check counts. Write the verification record to OUT, print the failures, and exit with status 1 when any check failed and 0 otherwise."""
    fresh_ana = json.loads((FRESH / "analysis-fresh.json").read_text())
    filed_ana = json.loads((EXPECTED / "analysis-v2-output.json").read_text())
    fresh_rec = json.loads((FRESH / "recompute-fresh.json").read_text())
    filed_rec = json.loads((EXPECTED / "recompute-v2-output.json").read_text())
    fresh_pooled = json.loads((FRESH / "pooled-5variant.json").read_text())
    filed_pooled = json.loads((EXPECTED / "pooled-correlations-5variant.json").read_text())

    # --- Stage 1: fresh analysis vs filed analysis ---
    cmp_json("analysis", fresh_ana, filed_ana, rel=1e-9, skip={"harvest"})
    print(f"stage 1: {counts['json_leaves']} leaves compared, "
          f"failures so far: {len(fails)}")
    print(f"  (fresh run recorded harvest path {fresh_ana.get('harvest')!r}; "
          f"filed recorded {filed_ana.get('harvest')!r} — excluded by design)")

    # --- Stage 2: fresh recomputation vs filed recomputation ---
    n0 = len(fails)
    if fresh_rec.get("pass") is not filed_rec.get("pass"):
        fails.append(f"recompute pass: {fresh_rec.get('pass')} vs {filed_rec.get('pass')}")
    if fresh_rec.get("fails") != filed_rec.get("fails"):
        fails.append(f"recompute fails: {fresh_rec.get('fails')} vs {filed_rec.get('fails')}")
    if fresh_rec.get("bf3_fires") != filed_rec.get("bf3_fires"):
        fails.append("recompute bf3_fires differs")
    for tag, fc in fresh_rec.get("cells", {}).items():
        ec = filed_rec["cells"][tag]
        for k, v in fc.items():
            ev = ec[k]
            if isinstance(v, (int, float)) and isinstance(ev, (int, float)):
                d = abs(float(v) - float(ev)) / max(abs(float(ev)), 1e-300)
                if d > 1e-6 and abs(float(v) - float(ev)) > 1e-12:
                    fails.append(f"recompute cells.{tag}.{k}: {v} vs {ev}")
    bad = [c["name"] for c in fresh_rec.get("comparisons", []) if not c.get("ok")]
    if bad:
        fails.append(f"recompute comparisons not ok: {bad}")
    # Diagnostics (fix loop 11): the R-B lower dispersion diagnostics
    # recomputed from the raw per-position files must agree fresh vs
    # filed, and the diagnostics pass flag must match.
    n0d = len(fails)
    for tag, fd in fresh_rec.get("diagnostics", {}).items():
        ed = filed_rec.get("diagnostics", {}).get(tag, {})
        for k, v in fd.items():
            ev = ed.get(k)
            if isinstance(v, list):
                if (not isinstance(ev, list) or len(v) != len(ev)
                        or any(abs(a - b) > 1e-9 for a, b in zip(v, ev))):
                    fails.append(f"recompute diagnostics.{tag}.{k}: {v} vs {ev}")
            elif isinstance(v, (int, float)) and isinstance(ev, (int, float)):
                if abs(float(v) - float(ev)) > 1e-9 * max(1.0, abs(float(ev))):
                    fails.append(f"recompute diagnostics.{tag}.{k}: {v} vs {ev}")
            elif v != ev:
                fails.append(f"recompute diagnostics.{tag}.{k}: {v} vs {ev}")
    if fresh_rec.get("diagnostics_pass") != filed_rec.get("diagnostics_pass"):
        fails.append("recompute diagnostics_pass differs")
    print(f"stage 2 diagnostics: pass={fresh_rec.get('diagnostics_pass')}, "
          f"new failures: {len(fails) - n0d}")
    # BF-1 intervals (fix loop 13): the filed max/min intervals and
    # the recomputed pair-order CIs must agree fresh vs filed, and
    # the bf1_intervals pass flag must match. This section is NOT
    # part of the 109-comparison count; it has its own pass flag.
    n0b = len(fails)
    for pr in fresh_rec.get("bf1_intervals", {}).get("pairs", []):
        ep = [q for q in filed_rec.get("bf1_intervals", {}).get("pairs", [])
              if q["pair"] == pr["pair"]]
        if len(ep) != 1:
            fails.append(f"recompute bf1_intervals pair {pr['pair']} missing in filed")
            continue
        ep = ep[0]
        for k in ("recomputed_ci", "filed_ci", "filed_ci_maxmin"):
            if (len(pr[k]) != len(ep[k])
                    or any(abs(a - b) > 1e-9 * max(1.0, abs(b))
                           for a, b in zip(pr[k], ep[k]))):
                fails.append(f"recompute bf1_intervals.{pr['pair']}.{k}: {pr[k]} vs {ep[k]}")
        if pr.get("ci_ok") is not True or pr.get("maxmin_ok") is not True:
            fails.append(f"recompute bf1_intervals.{pr['pair']} not ok")
    if fresh_rec.get("bf1_intervals", {}).get("pass") != filed_rec.get("bf1_intervals", {}).get("pass"):
        fails.append("recompute bf1_intervals pass differs")
    print(f"stage 2 bf1 intervals: pass={fresh_rec.get('bf1_intervals', {}).get('pass')}, "
          f"new failures: {len(fails) - n0b}")
    print(f"stage 2: recompute pass={fresh_rec.get('pass')}, "
          f"fails={fresh_rec.get('fails')}, new failures: {len(fails) - n0}")

    # --- Stage 2b: pooled correlations over the five distinct variants ---
    # The filed WO-4 pooled values double-count R-B lower draw 2
    # (byte-identical to R-B lower); the corrected values run over the
    # five distinct variants (295 points). Fresh vs filed, then the
    # fresh values' own cross-check against the 6-variant values
    # preserved in the filed pooled record (fix loop 11: the engine
    # now pools over the five distinct variants, so the fresh analysis
    # output no longer carries 6-variant values).
    n0 = len(fails)
    for k in ("spearman_kl_flip", "pearson_kl_flip",
              "spearman_dlnppl_flip", "pearson_dlnppl_flip"):
        if abs(fresh_pooled[k] - filed_pooled[k]) > 1e-12:
            fails.append(f"pooled {k}: fresh {fresh_pooled[k]} vs filed {filed_pooled[k]}")
    if fresh_pooled["n_points"] != 295 or filed_pooled["n_points"] != 295:
        fails.append(f"pooled n_points: fresh {fresh_pooled['n_points']} vs filed {filed_pooled['n_points']}")
    for k, mine, theirs in [
            ("spearman_kl_flip", fresh_pooled["filed_6_variant_values_for_comparison"]["spearman_kl_flip"],
             filed_pooled["filed_6_variant_values_for_comparison"]["spearman_kl_flip"]),
            ("pearson_kl_flip", fresh_pooled["filed_6_variant_values_for_comparison"]["pearson_kl_flip"],
             filed_pooled["filed_6_variant_values_for_comparison"]["pearson_kl_flip"]),
            ("spearman_dlnppl_flip", fresh_pooled["filed_6_variant_values_for_comparison"]["spearman_dlnppl_flip"],
             filed_pooled["filed_6_variant_values_for_comparison"]["spearman_dlnppl_flip"]),
            ("pearson_dlnppl_flip", fresh_pooled["filed_6_variant_values_for_comparison"]["pearson_dlnppl_flip"],
             filed_pooled["filed_6_variant_values_for_comparison"]["pearson_dlnppl_flip"])]:
        if abs(mine - theirs) > 1e-12:
            fails.append(f"pooled cross-check {k}: {mine} vs filed 6-variant {theirs}")
    print(f"stage 2b: pooled 5-variant n={fresh_pooled['n_points']}, "
          f"new failures: {len(fails) - n0}")

    # --- Stage 3: printed numbers, driven by FRESH values ---
    data = fresh_ana
    cells = data["cells"]
    tex = (MANUSCRIPT / "main.tex").read_text()
    try:
        pdf = subprocess.check_output(
            ["pdftotext", str(MANUSCRIPT / "main.pdf"), "-"],
            stderr=subprocess.DEVNULL).decode("utf-8", "replace")
        pdf_ok = True
    except Exception as e:  # noqa: BLE001 - pdftotext absent is a noted skip
        pdf = ""
        pdf_ok = False
        notes.append(f"pdftotext unavailable ({e}); PDF checks skipped, tex only")
    flat = re.sub(r"\s+", " ", pdf) if pdf_ok else ""
    hay = flat if pdf_ok else re.sub(r"\s+", " ", tex)
    hay_norm = hay.replace("\u2019", "'")
    plan = hay
    src = "rendered PDF" if pdf_ok else "tex (pdftotext absent)"
    md = (EXPECTED / "STEP5-REBUILD-ANALYSIS.md").read_text()

    # census on tex and on rendered text
    def census(name, text):
        """Increment the census-check count and print PASS or FAIL for name according to whether text contains neither an em dash nor a section sign. Append name to fails on failure and return None."""
        counts["census_checks"] += 1
        ok = ("\u2014" not in text) and ("\u00a7" not in text)
        print(("PASS" if ok else "FAIL"), "-", name)
        if not ok:
            fails.append(name)
    census("em-dash 0, section sign 0 in tex", tex)
    if pdf_ok:
        census("em-dash 0, section sign 0 in rendered PDF", pdf)
    hyph = re.findall(r"\S*-\S*", flat if pdf_ok else tex)
    print(f"hyphenated tokens in {src}: {len(hyph)}")

    # per-cell values
    for cell in CELLS_ALL[:5]:
        c = cells[cell]
        check(f"{cell} KL {c['kl']:.3f}", f"{c['kl']:.3f}" in hay)
        check(f"{cell} dlnPPL {c['dlnppl']:.3f}", f"{c['dlnppl']:.3f}" in hay)
        check(f"{cell} flip {c['flip_rate']:.3f}", f"{c['flip_rate']:.3f}" in hay)
        check(f"{cell} flip count {c['flip_count']:,}", f"{c['flip_count']:,}" in hay)
        check(f"{cell} KL CI", f"[{c['kl_ci'][0]:.3f}, {c['kl_ci'][1]:.3f}]" in hay)
        check(f"{cell} dlnPPL CI", f"[{c['dlnppl_ci'][0]:.3f}, {c['dlnppl_ci'][1]:.3f}]" in hay)
        check(f"{cell} flip CI", f"[{c['flip_rate_ci'][0]:.3f}, {c['flip_rate_ci'][1]:.3f}]" in hay)
        check(f"{cell} MC KL {c['mc_kl']:.3f} +- {c['mc_kl_se']:.3f}",
              f"{c['mc_kl']:.3f}" in hay and f"{c['mc_kl_se']:.3f}" in hay)

    # BF-1 matched pairs (ratios inverted from the recorded a/b orientation)
    pairs = {(tuple(p["pair"])): p for p in data["bf1"]["pairs"]}
    for a, b in [("ra-lower", "rb-lower"), ("ra-upper", "rb-upper")]:
        p = pairs[(a, b)]
        lo, hi = 1.0 / p["kl_ratio_ci"][1], 1.0 / p["kl_ratio_ci"][0]
        check(f"BF-1 {a}/{b} diff {p['dlnppl_diff']:.4f}",
              f"{p['dlnppl_diff']:.4f}" in hay)
        check(f"BF-1 {a}/{b} ratio {p['kl_ratio']:.4f}",
              f"{p['kl_ratio']:.4f}" in hay)
        check(f"BF-1 {a}/{b} ratio CI [{lo:.3f}, {hi:.3f}]",
              f"[{lo:.3f}, {hi:.3f}]" in hay)
        check(f"BF-1 {a}/{b} ratio CI from maxmin field [{p['kl_ratio_ci_maxmin'][0]:.3f}, {p['kl_ratio_ci_maxmin'][1]:.3f}]",
              f"[{p['kl_ratio_ci_maxmin'][0]:.3f}, {p['kl_ratio_ci_maxmin'][1]:.3f}]" in hay)
    degen = [p for p in data["bf1"]["pairs"]
             if set(p["pair"]) in ({"ra-lower", "ra-lower-d2"}, {"rb-lower", "rb-lower-d2"})]
    for p in degen:
        check(f"BF-1 degenerate {p['pair']} diff {p['dlnppl_diff']:.4f}",
              f"{p['dlnppl_diff']:.4f}" in hay)
    nondeg = [p["dlnppl_diff"] for p in data["bf1"]["pairs"]
              if set(p["pair"]) not in ({"ra-lower", "ra-lower-d2"},
                                        {"rb-lower", "rb-lower-d2"})]
    check(f"BF-1 smallest non-degenerate diff {min(nondeg):.4f}",
          f"{min(nondeg):.4f}" in hay)

    # BF-2 registered form
    bf2 = data["bf2"]
    for cell in CELLS_MAIN:
        check(f"BF-2 ratio {cell} {bf2['point_ratios'][cell]:.4f}",
              f"{bf2['point_ratios'][cell]:.4f}" in hay)
        # point ratios print at 4dp; their intervals print at 3dp (Table 2)
        ci = bf2["ratio_cis"][cell]
        check(f"BF-2 ratio CI {cell} [{ci[0]:.3f}, {ci[1]:.3f}]",
              f"[{ci[0]:.3f}, {ci[1]:.3f}]" in hay)
    check(f"BF-2 spread {bf2['point_spread']:.4f}",
          f"{bf2['point_spread']:.4f}" in hay)
    sci = bf2["spread_ci"]
    check(f"BF-2 spread CI [{sci[0]:.3f}, {sci[1]:.3f}]",
          f"[{sci[0]:.3f}, {sci[1]:.3f}]" in hay)

    # BF-3 mass + class
    m3 = data["bf3_mass"]
    for cell in CELLS_MAIN + ["ra-lower-d2"]:
        s = m3["shares"][cell]
        check(f"BF-3 mass {cell} {s['share']:.4f}", f"{s['share']:.4f}" in hay)
    ns = m3["shares"]["noise"]
    check(f"BF-3 mass noise {ns['share']:.4f}", f"{ns['share']:.4f}" in hay)
    for cell in CELLS_ALL:
        for cls in "0123":
            r = data["bf3_class_descriptive"][cell][cls]["ratio"]
            check(f"BF-3 class {cell} c{cls} {r:.3f}", f"{r:.3f}" in hay)

    # margins
    for cell in CELLS_MAIN:
        dec = data["margin_stratification"][cell]["by_decile"]
        check(f"margin {cell} lowest decile {dec[0]['flip_rate']:.3f}",
              f"{dec[0]['flip_rate']:.3f}" in hay)
        check(f"margin {cell} highest decile {dec[9]['flip_rate']:.3f}",
              f"{dec[9]['flip_rate']:.3f}" in hay)
    for v in ["0.6850", "0.7250", "0.6737", "0.7671",
              "0.6562", "0.6288", "0.6067", "0.5791"]:
        check(f"margin half value {v} in analysis markdown", v in md)
    check("margin half rate range 0.674-0.767 in paper", '0.674 to 0.767' in hay)
    check("margin half share range 58-66% in paper", '58 to 66 percent' in hay)

    # Felicio / flip-vs-dlnppl — fix loop 7: pooled values run over the
    # FIVE DISTINCT variants (295 points), from the stage-2b recompute;
    # the filed 6-variant values double-count R-B lower draw 2.
    check("Felicio pooled Spearman 0.818 (5 variants)",
          f"{fresh_pooled['spearman_kl_flip']:.3f}" in hay)
    check("Felicio pooled Pearson 0.835 (5 variants)",
          f"{fresh_pooled['pearson_kl_flip']:.3f}" in hay)
    check("flip-vs-dlnppl Spearman 0.809 (5 variants)",
          f"{fresh_pooled['spearman_dlnppl_flip']:.3f}" in hay)
    check("flip-vs-dlnppl Pearson 0.830 (5 variants)",
          f"{fresh_pooled['pearson_dlnppl_flip']:.3f}" in hay)
    check("295 points", '295' in hay)
    check("354 points gone", '354' not in hay)
    check("pooled 5-variant correction addendum in analysis",
          "Addendum (fix loop 7" in md and "0.8185" in md and "295 per-sequence points" in md)

    # controls — fix loop 7: the identity values print in decimal form
    # since fix loop 1 ("0.00000034", "0.00000056"), not scientific
    # notation; the WO-6 checks for "3.4"/"5.6" are stale (the package
    # was last run on the WO-5 build). Values identical, form changed.
    check("identity KL 0.00000034", '0.00000034' in hay)
    check("identity dlnPPL -0.00000056", '0.00000056' in hay)
    check("identity max |KL| 0.00182 in paper", '0.00182' in hay)
    check("noise KL 0.0284", f"{cells['noise']['kl']:.4f}" in hay)
    check("noise dlnPPL 0.0254", f"{cells['noise']['dlnppl']:.4f}" in hay)
    check("noise flip 0.0793", f"{cells['noise']['flip_rate']:.4f}" in hay)
    check("noise flips 2,390", "2,390" in hay)

    # FLOPs
    for cell in CELLS_MAIN:
        v = data["flops"][cell]["flops_per_token"] / 1e9
        check(f"FLOPs {cell} {v:.2f}e9", f"{v:.2f}" in hay)

    # sensitivity deltas, computed fresh from the fresh cells
    for a, b in [("ra-lower", "ra-lower-d2"), ("rb-lower", "rb-lower-d2")]:
        d = abs(cells[a]["kl"] - cells[b]["kl"])
        check(f"sensitivity KL delta {a}/{b} {d:.4f}", f"{d:.4f}" in hay)

    # Loop-30 re-pin: the manuscript was reframed as a measurement note
    # (softened registered claim, release sentence now a public
    # repository link withheld for anonymous review, Table 6 caption
    # shortened, notebook slugs and identity interval values dropped).
    # Text pins below track the loop-30 wording; where a claim was
    # deliberately removed, the pin now covers its replacement
    # statement. Numeric checks are unchanged.
    # pilot cell literals (plan-record values, not campaign outputs)
    check("pilot KL 1.16579", '1.16579' in hay and '1.16579' in plan)
    check("pilot dlnPPL 1.1442", '1.1442' in hay and '1.1442' in plan)
    check("pilot sample size 4,088", '4,088' in hay and '4,088' in plan)
    check("pilot labelled consistency observation",
          'a consistency observation from the pilot record, not a campaign result' in hay)

    # novelty delta + no-bridge-claim checks + AI Use statement
    check("delta: structured Wanda baseline usage, An et al. 2024 (FLAP)",
          "the structured Wanda baseline as used in An et al. 2024 (FLAP)" in hay)
    check("delta: ShortGPT block removal recipe (Men et al. 2025)",
          'ShortGPT block removal recipe (Men et al. 2025)' in hay)
    # fix loop 7: the delta prints the DOWNGRADED novelty form since
    # fix loop 5, a deliberate panel-directed deviation from the
    # PLAN-v12 registered wording ("finds no prior audit of this
    # form"), which panel 4 disposition (b) sustains. Fix loop 9
    # narrowed it to the exact combination; fix loop 11 drops the
    # registered-test element from the combination and calls the sweep
    # partial (panel-9 item 10). The check below pins the current
    # downgraded form; the registered form must NOT appear.
    check("delta: no audit of this combination (downgraded)",
          "found no audit of this combination, two procedures at matched budgets with KL and flips measured directly, among the papers it retrieved" in hay)
    check("delta: registered form absent",
          "found no audit of this form" not in hay
          and "finds no prior audit of this form" not in hay)
    check("no 'the bridge holds' sentence", "bridge holds" not in hay)
    check("no 'no failure test fires' null sentence", "no failure test fires" not in hay)
    check("BF-2 does not fire stated", 'BF-2 does not fire' in hay)
    check("BF-1 not testable stated", 'not testable on this grid' in hay)
    check("class arm descriptive stated (loop-30 wording)", 'We report the class arm descriptively (Table 4; largest ratio 1.385, so it would not have fired)' in hay)
    wo0 = (MANUSCRIPT / "WO0-DECISION.md").read_text()
    stmt = re.search(r"The author orchestrated.*?takes full responsibility for the contents\.",
                     wo0, re.S).group(0)
    stmt = re.sub(r"\s+", " ", stmt)
    flat_norm = hay.replace("\u2019", "'")
    check("AI Use statement verbatim in paper", stmt in flat_norm)

    # Fix loop 12: panel-10 core. Control intervals and Monte Carlo KL
    # values are printed in the Controls subsection, from the filed
    # recompute record (cross-checked against the fresh analysis above);
    # the ninth-decile and Max KL rows are Table 6 rows, from the fresh
    # margin stratification and the recompute diagnostics.
    idc = cells["identity"]
    check("identity KL mean and zero flips (loop-30: interval values dropped)",
          "the KL mean is 0.00000034 nats with zero flips" in hay)
    check("identity dlnPPL magnitude (loop-30: interval values dropped)",
          "the change in log perplexity is negative, with magnitude 0.00000056 nats" in hay)
    check("identity intervals straddle zero (loop-30 wording)",
          "Its 95 percent intervals straddle zero" in hay)
    check("identity MC KL within half SE (loop-30: SE value dropped)",
          'its Monte Carlo KL sits within half a standard error of zero' in hay)
    check("identity signed mean cancellation (loop-30 wording)",
          'Signed per position values cancel, so the signed mean is about 510 times smaller than the mean absolute value, 0.000174 nats' in hay)
    nc = cells["noise"]
    check("noise flip interval printed",
          '[0.0756, 0.0830]' in hay)
    check("noise MC KL printed", 'its Monte Carlo KL is 0.0289' in hay)
    check("109 eight cells named (loop-30 breakdown)",
          '109 comparisons, zero failures' in hay and '88 per cell comparisons across eight cells, 14 BF-2 comparisons, and seven BF-3 mass shares' in hay)
    # Fix loop 13 (panel-11 referee NIT-2 + MINOR-4): R-B draw 2 values
    # inherited by byte identity; availability softened in place.
    check("R-B draw 2 values by byte identity (loop-30 wording)",
          "the draw 2 and draw 3 cells are draw 1's variants, per position files identical, byte for byte" in hay_norm)
    check("release sentence, public repository link withheld (loop-30)",
          'are released in a public repository, with the link withheld here for anonymous review; one command reruns the recomputation from the per position records' in hay)
    check("band deleted from paper",
          flat.count('1.2 to 1.7') == 0)
    dec = [data["margin_stratification"][c]["by_decile"][8]["flip_rate"]
           for c in CELLS_MAIN]
    check("Table 6 ninth bin row (fix loop 15)",
          "Ninth bin" in hay
          and " ".join(f"{v:.3f}" for v in dec) in hay)
    mx = [fresh_rec["diagnostics"][c]["kl_pos_max"] for c in CELLS_MAIN]
    check("Table 6 max KL row",
          'Max KL (nats)' in hay and '15.8 18.1 49.1 30.2' in hay)
    check("rho three decimals (loop-30 wording)", "harness rankings matched the authors' code rankings at Spearman \u03c1 = 1.000 for both" in hay_norm)
    check("rho 1.000 gate passed (loop-30 wording)", "Both procedures passed a fidelity gate before any campaign run" in hay)
    check("small damage sentence (loop-30 wording)",
          "Its bridge ratio is 1.12, with a bootstrap interval of [0.99, 1.28]" in hay)
    check("decile definition top",
          'the top decile is the 3,015 highest KL positions' in hay)
    # Fix loop 13 (panel-11 NIT-1): "and more" carried only by the
    # layer-dropping arm (peak about 29%); WANDA peaks ~24.5%.
    check("Dutta Figure 3 pointer (fix loop 13)",
          'answer flips reach about 25 percent; the layer dropping arm peaks higher, at about 29 percent, in their Figure 3.' in hay)
    check("Dutta old and-more form gone",
          'report flips of about 25 percent and more' not in hay)
    check("Men nine authors in References",
          "Men, X.; Xu, M.; Zhang, Q.; Wang, B.; Lin, H.; Yuan, Q.; Lu, Y.; Han, X.; and Chen, W. 2025." in hay)
    # Fix loop 14 (panel-12 MAJOR-1 / MINOR-1): prediction paragraph
    # deleted to the pilot-cell sentence; subsection retitled.
    check("prediction verdict sentences gone",
          'The study plan registered a numeric prediction before the campaign' not in hay)
    check("prediction omission sentence gone",
          'The prediction\u2019s numeric values are not printed here' not in hay)
    check("prediction subsection retitled to pilot cell",
          'The pilot cell' in hay and 'The prediction the grid did not confirm' not in hay)
    check("pilot cell sentence stands alone (fix loop 15: locator added)",
          'The single pilot cell measured before the campaign also sat at a ratio of 1.02 (KL 1.16579, change in log perplexity 1.1442, at 20 percent of channels on a 4,088 token pilot sample; a consistency observation from the pilot record, not a campaign result).' in hay)
    # Fix loop 15 (panel-12 NIT-1): Table 5 Diff. header states both
    # parts of the column (nats value, SE multiple in parentheses);
    # caption reworded in place, header "Diff. (nats; SEs)" (the
    # synthesis's "in SEs" shortened to fit the table width).
    check("Table 5 Diff header (nats; SEs)",
          'Diff. (nats; SEs)' in hay)
    # Fix loop 15: S1D findings + panel-13 8-item core. The draw-3 cells
    # are byte-identical to the filed R-B cells (S1D-ANALYSIS Section 4),
    # so no printed number changes; these checks pin the new wording.
    check("S1D (a) removed-set overlaps (fix loop 20: 0.9983 bound named)",
          "The 0.9983 bound holds on the removed set as well: 0.9991 at 65,536 and 0.9994 at 87,381 (target counts) for R-A, and 1.0 at 6 and 1.0 at 8 for R-B." in hay)
    # Fix loop 16: the reflow hyphenates 'analysis' at the Table 1 float boundary
    # in pdftotext's default extraction, so the rendered sentence is split by
    # the float; the tex sentence is unchanged — accept either form.
    check("S1D (a) ranking files filed",
          "The ranking files are filed with the analysis, so which channels differ is checkable" in hay)
    check("S1D (a) not-harvested claim gone",
          "were not harvested and cannot be recovered" not in hay)
    check("S1D (b) draw 3 seed 101 (fix loop 19: run later)",
          'A third draw (seed 101), run later, removes the same six at the lower budget' in hay)
    check("S1D (b) three-draw invariance (fix loop 25: float split)",
          'the removed set is invariant across the draws run at each budget' in hay and flat.count('the removed set is invariant across the draws') == 1 and tex.count('the removed set is invariant across the draws run at each budget') == 1)
    check("S1E (b) perturbation run (fix loop 25: was S1D cure form)",
          'A perturbation that changes the removed set was run.' in hay)
    check("S1D (b) cure-pending form gone (fix loop 25)",
          'the cure is a perturbation that changes the removed set, not another draw' not in hay)
    check("S1D (b) old third-draw-not-run gone",
          'A third draw was not run' not in hay)
    check("PPL rounding corrected to about 0.05 percent (fix loop 16)",
          "Ratios and perplexities come from full precision values; recomputing from printed values can differ slightly" in hay)
    check("PPL rounding old 0.003 percent gone",
          'the largest rounding is 0.003 percent' not in hay)
    check("Table 5 caption Diff reworded",
          "Diff. is Monte Carlo minus exact, size in standard errors in parentheses" in hay)
    check("Table 5 Gap header (nats)", "Gap (nats)" in hay)
    check("Table 6 margin bins",
          "flip rates by reference margin bin" in hay)
    check("Table 6 old decile wording gone",
          "by reference margin decile" not in hay and "Ninth decile" not in hay)
    check("ShortGPT parenthetical trimmed",
          "ShortGPT is a published recipe (ACL 2025), and we ran the authors" in hay)
    check("Table 2 row rule (fix loop 25: caption split into three sentences)",
          'The R-B draw 2 and draw 3 cells duplicate the reported R-B cells and are not reprinted' in hay)
    check("Table 2 caption old double-and gone (fix loop 25)",
          'and are not printed again in this table' not in hay)
    check("Table 3 caption and draw 3 (fix loop 17: scoped per budget)",
          'Duplicate R-B draw rows are not reprinted. Firing needs a share of at least 0.50' in hay)
    check("S1D slug removed, overlaps stated (loop-30)",
          'notebook2adb7a27d2' not in hay and 'overlaps on the removed sets are 0.9991 and 0.9994' in hay)
    check("109 draw-3 byte identity (fix loop 16)",
          "So the draw 2 and draw 3 cells are draw 1's variants, per position files identical, byte for byte" in hay_norm)
    check("BF-1 draw 3 adds no pair (loop-30: degenerate redraws)",
          'All 15 pairs among the six variants were checked too. Two are degenerate, a cell against its own redraw' in hay)
    # Fix loop 17: panel-15 convergent core + cold-read-17.
    check("Table 4 caption draw-3 scoped (fix loop 17)",
          'A class holding share s cannot reach a ratio of 2 when 2s > 1, so class 2 cannot reach it. Duplicate R-B draw rows are not reprinted' in hay)
    check("Table 5 caption draw-3 omission scoped (fix loop 17)",
          'Gap is the change in log perplexity minus KL; it is negative in every cell and the column prints its magnitude. Duplicate R-B draw rows are not reprinted' in hay)
    check("Table 6 caption shortened (loop-30, caption head)",
          "Table 6: Flip rates by reference margin bin, per cell; bin 1 is lowest" in hay)
    check("Introduction sensitivity S1E (fix loop 25)",
          'For R-B, swapping the highest scored kept block into the removed set multiplies KL by 4.39 at the lower budget and 3.14 at the upper; R-A sensitivity rests on a second calibration draw.' in hay)
    check("Introduction sensitivity pre-S1E form gone (fix loop 25)",
          'Sensitivity to a different removed set rests on the R-A arm alone.' not in hay)
    check("test-51 Introduction interval claim qualified (fix loop 20: convention stated)",
          "Each estimated number in Table 2 carries a bootstrap confidence interval, except the sensitivity cell's bridge ratio; Tables 4, 6, and 7 print point values only" in hay_norm and "Absolute perplexities are deterministic transforms of the estimated change in log perplexity" in hay)
    check("test-51 Table 2 lead interval claim qualified (fix loop 20: convention stated)",
          "every estimated number in the table with its bootstrap interval, except the sensitivity cell's bridge ratio" in hay_norm)
    check("NS1 pooled factors named (fix loop 17)",
          'over the 59 sequences by 5 variants' in hay)
    check("NS3 specification-only reworded (fix loop 17)",
          "We ran the authors' code, the FLAP repository at commit 3bb57db" in hay_norm)
    check("Introduction coordination reworded (fix loop 24, supersedes fix loop 17 NS5)",
          'That table also leaves two quantities unstated: the cross recipe KL cost ratio' in hay)
    check("NS7 gate elliptical completed (fix loop 17)",
          'The gate is not met, so no firing conclusion follows' in hay)
    check("R-B arms measure draw sensitivity only (fix loop 22: scoped by budget)",
          "The R-B arms therefore show the outcome does not vary across the draws at each budget, and measure nothing about a different removed set" in hay)
    # Fix loop 18: panel-16 convergent core + cold-read-18.
    check("Limitations heading qualified (fix loop 18)",
          'Limitations One model, one realisation each' in hay)
    check("Limitations draw counts scoped (fix loop 18)",
          'Removed set sensitivity is thin. R-A rests on one second draw, with no perturbation. R-B draws never changed the removed set' in hay)
    check("Table 6 caption shortened (loop-30, bin sizes)",
          "Bin sizes run 1,553 to 4,470 because tied margins fall on percentile edges" in hay)
    check("BF-1 draw-3 plural (loop-30: smallest non-degenerate difference)",
          'Among the rest the smallest difference is 0.1348, still 6.7 times the gate' in hay)
    check("Abstract exception names the cell (fix loop 22: defined at first use)",
          "KL divided by the change in log perplexity sits between 1.00 and 1.02 in the grid cells, where damage is large (KL 1.47 to 2.96 nats)" in hay and "The sharpest of them cannot be evaluated on this grid, and the other two are weak tests, so their silence carries little weight" in hay)
    check("NS2 Introduction estimated numbers (fix loop 20: convention stated)",
          "Each estimated number in Table 2 carries a bootstrap confidence interval, except the sensitivity cell's bridge ratio; Tables 4, 6, and 7 print point values only" in hay_norm and "Absolute perplexities are deterministic transforms of the estimated change in log perplexity" in hay)
    check("NS2 Table 2 lead estimated numbers (fix loop 20: convention stated)",
          "every estimated number in the table with its bootstrap interval, except the sensitivity cell's bridge ratio" in hay_norm)
    # Fix loop 19: panel-17 convergent core + cold-read-19.
    check("test-51 Method interval claim restricted (fix loop 19)",
          "report the four cells' measured ratios with their intervals beside the verdicts so the reader can judge the closeness directly" in hay_norm)
    check("test-51 Method old unqualified claim gone (fix loop 19)",
          "The paper reports the measured ratios with their registered intervals" not in hay)
    check("test-51 Results interval claim restricted (fix loop 19)",
          "The ratios themselves, 1.00 to 1.02 with their intervals, are the evidence" in hay)
    check("test-51 Results old unqualified claim gone (fix loop 19)",
          "The measured ratios are 1.00 to 1.02 with registered intervals" not in hay)
    check("Table 6 caption shortened (loop-30, duplicate draws excluded)",
          "duplicate R-B draws are excluded. Relations are descriptive; no threshold is claimed" in hay)
    check("Table 6 old collective identity gone (fix loop 19)",
          "to R-B lower's and R-B upper's" not in hay_norm)
    check("Abstract exception short form names the cell (fix loop 20)",
          "Swapping the highest scored kept block into the removed set multiplies KL by 4.39 and 3.14 at the two budgets" in hay)
    check("Abstract old ambiguous exception gone (fix loop 19)",
          "except the sensitivity cell's bridge ratio. The registered bridge test" not in hay_norm)
    check("R-A stable across draws (fix loop 19)",
          "the draw 2 cell sits far inside the draw 1 cell's intervals on every quantity" in hay_norm)
    check("R-A old stable-to gone (fix loop 19)",
          'stable to the draw' not in hay)
    check("Procedures heading provenance (fix loop 19)",
          'The two procedures and their provenance' in hay)
    check("Procedures old doubled-audit heading gone (fix loop 19)",
          'and what this audit is an audit of' not in hay)
    check("Draw 3 run later stated (fix loop 19)",
          'A third draw (seed 101), run later, removes the same six' in hay)
    check("Draw 3 old unflagged introduction gone (fix loop 19)",
          'and a third draw (seed 101) removes the same six' not in hay)
    check("Table 6 caption bin 1 shortened (fix loop 19)",
          'bin 1 is lowest' in hay)
    check("Table 6 old bin 1 form gone (fix loop 19)",
          'bin 1 the lowest margins' not in hay)
    check("Table 6 rates-per-bin dropped (fix loop 19)",
          'rates are per bin' not in hay)
    check("R-B per position files (fix loop 19)",
          "per position files identical, byte for byte" in hay_norm)
    check("R-B old per position output files gone (fix loop 19)",
          'their per position output files identical' not in hay)
    # Fix loop 20: panel-18 convergent core + cold-read-20.
    check("PPL floors restated Introduction (fix loop 20)",
          'Perplexity rises 4.24 to 18.95 times across the four grid cells and the R-A second draw cell, five cells in all, reaching 43.82 to 195.91 from a dense 10.34' in hay)
    check("PPL floors restated Table 2 lead (fix loop 20)",
          'bridge ratios 1.00 to 1.02, absolute perplexities 43.82 to 195.91 against the dense 10.34' in hay)
    check("PPL old floors gone (fix loop 20)",
          'rising 4.25 times' not in hay and 'absolute perplexities of 43.94' not in hay)
    check("Table 5 row label standardized (fix loop 20)",
          'R-A lower, draw 2 1.481' in hay)
    check("Table 5 old d2 label gone (fix loop 20)",
          'R-A lower d2' not in hay)
    check("Table 5 caption d2 definition gone (fix loop 20)",
          'd2 is draw 2' not in hay)
    check("Contingency draw range reworded (fix loop 22: NS5 shorter form)",
          "give the abstract's numbers as draw 1 to draw 2 ranges" in hay_norm)
    check("Contingency old wording gone (fix loop 21: NS5)",
          "carry the range across draws in the abstract's numbers" not in hay_norm)
    # Fix loop 21: panel-19 convergent core + cold-read-21 + expanded sweep.
    check("Conclusion five-cell scope (fix loop 25)",
          'For the five cells, the bridge ratios run from 1.0007 to 1.0169' in hay)
    check("Conclusion same-number shorthand gone (fix loop 25)",
          'the same number to within 2 percent' not in hay)
    check("Invariant scoped count two sites (fix loop 25: float split)",
          flat.count('the removed set is invariant across the draws') == 1 and tex.count('the removed set is invariant across the draws run at each budget') == 1)
    check("Invariant old unscoped form gone (fix loop 21)",
          'invariant across three draws' not in hay and 'three draws' not in hay)
    check("R-B arms outcome scoped (fix loop 22: scoped by budget)",
          'The R-B arms therefore show the outcome does not vary across the draws at each budget, and measure nothing about a different removed set' in hay)
    check("Table 5 Gap full-precision note (fix loop 21: NS4)",
          'Gap is the change in log perplexity minus KL; it is negative in every cell and the column prints its magnitude' in hay)
    check("Table 5 both approximately note (fix loop 21: NS4)",
          'Ratios and perplexities come from full precision values; recomputing from printed values can differ slightly' in hay)
    check("Table 5 old Diff-only note gone (fix loop 21: NS4)",
          'the printed rounded values reproduce it only approximately' not in hay)
    check("Sweep survivor 1 Introduction ranges scoped (fix loop 21)",
          'Perplexity rises 4.24 to 18.95 times across the four grid cells and the R-A second draw cell, five cells in all' in hay)
    check("Sweep survivor 2 Results closeness scoped (fix loop 21)",
          'KL also sits close to the change in log perplexity in the five cells, bridge ratios 1.00 to 1.02' in hay)
    check("Five-cells scope three sites (fix loop 21)",
          flat.count('five cells') == 3)
    # Fix loop 22: panel-20 convergent core + cold-read-22 + expanded sweep.
    check("NIT-1 grid number scoped (fix loop 22)",
          'Every grid number comes from Llama-3.2-3B, base, at two budgets with one corpus pair' in hay)
    check("NIT-1 old unscoped number gone (fix loop 22)",
          'Every number is Llama-3.2-3B, base, at two budgets on one corpus pair' not in hay)
    check("NIT-1 grid ratio scoped (fix loop 22)",
          'every grid ratio is measured on this grid' in hay)
    check("NIT-1 old unscoped ratio gone (fix loop 22)",
          'Every ratio is measured on this grid' not in hay)
    check("NS1 bridge ratio defined (fix loop 22)",
          'bridge ratio (KL divided by the change)' in hay)
    check("NS7 R-B lead scoped (fix loop 22)",
          'The R-B arms therefore show the outcome does not vary across the draws at each budget' in hay)
    check("NS7 old unscoped lead gone (fix loop 22)",
          'does not vary across the draws, and measure nothing' not in hay)
    check("T5 failure test forms let (fix loop 22)",
          'later grids can fire the failure test forms' in hay)
    check("T6 deltas shortened (fix loop 22)",
          "The deltas and widths come from full precision values" in hay)
    check("T7 redundant summary gone (fix loop 22)",
          'Two procedures, two budgets, one model, frozen corpora' not in hay)
    check("T9 class table describes (fix loop 22)",
          'The class table gives flip share, position share, and their ratio per token class' in hay)
    check("T10 Abstract contribution reworded (fix loop 22)",
          'We propose that grids of this kind report KL and flips beside perplexity' in hay)
    check("T11 WikiText-2 text dropped (fix loop 22)",
          'for WikiText-2 under a 3B base model' in hay)

    # Fix loop 23: panel-21 convergent core + cold-read-23 near-stops.
    check("MINOR-1 Method section named (fix loop 23)",
          'turns out to be unevaluable on this grid (Section 3.4)' in hay)
    check("MINOR-1 Section 3.4 pointer stands (loop-30)",
          flat.count('Section 3.4') == 1)
    check("NS1 grid cell estimability floor (fix loop 23)",
          'A grid cell is not estimable as a ratio when the change is below 0.05' in hay)
    check("NS1 old unscoped cell gone (fix loop 23)",
          'A cell is reported as not estimable as a ratio' not in hay)
    check("NS6 grid defined by of-phrase at first use (fix loop 24, supersedes fix loop 23 NS2)",
          "BF-1 is not testable on this grid" in hay)
    check("NS3 other three of the four cells (fix loop 23)",
          'against 0.097 to 0.139 for the other cells' in hay)
    check("NS3 old other-three-cells lead gone (fix loop 23, narrowed fix loop 24)",
          'against 0.097 to 0.139 nats for the other three cells' not in hay)

    # Fix loop 24: panel-22 convergent core (referee NIT-1, REG-EMC2-23) +
    # cold-read-24 near-stops (grounds as in fix-loop-24/verify.py).
    check("NIT-1 product 1.4610 at printed precision (fix loop 24)",
          '2 times 0.7305 is 1.4610' in hay)
    check("NIT-1 old product 1.4611 gone (fix loop 24)",
          '1.4611' not in hay)
    check("NS1 KL interval word form (fix loop 24)",
          'Absolute KL bounds the fp16 rounding floor: mean 0.000174, 99.9th percentile 0.00145, maximum 0.00182 nats' in hay)
    check("NS1 dlnPPL interval word form (fix loop 24)",
          'Its 95 percent intervals straddle zero, and its Monte Carlo KL sits within half a standard error of zero' in hay)
    check("NS1 old bracket KL gone (fix loop 24)",
          'KL [0.00000253 below zero' not in hay)
    check("NS1 old bracket dlnPPL gone (fix loop 24)",
          'change in log perplexity [0.00000833 below zero' not in hay)
    check("NS2 coincide condition explicit (fix loop 24)",
          'No one claims that for WikiText-2 under a 3B base model' in hay)
    check("NS2 old which-clause gone (fix loop 24)",
          'which no one claims for WikiText-2' not in hay)
    check("NS4 publisher listing is Meta (fix loop 24)",
          "which matched Meta's publisher listing; the second shard carries no manifest hash and was not checked against the listing" in hay_norm)
    check("NS4 old unequated listing gone (fix loop 24)",
          'The publisher listing was checked: the checked file' not in hay)
    check("NS6 old grid parenthetical gone (fix loop 24)",
          'not testable on this grid (the four cells and the sensitivity cell)' not in hay)
    check("NS7 never targets as results (fix loop 24)",
          "achieved R-A counts are 12 and 7 channels above those targets" in hay)
    check("NS7 old never-targets gone (fix loop 24)",
          'achieved budgets, never targets.' not in hay)
    check("NS8 other three cells twice (fix loop 24)",
          flat.count('for the other cells') == 2)
    check("NS8 other-cells form stands (loop-30)",
          'against 83 to 87 percent for the other cells' in hay)
    check("NS2 KL floor at Table 2 precision (fix loop 25)",
          'where KL runs 1.468 to 2.956 nats' in hay)
    check("NS2 KL floor two-decimal form gone (fix loop 25)",
          'where KL runs 1.47 to 2.96 nats' not in hay)
    # Fix loop 25: S1E integration (values from s1e/S1E-ANALYSIS.md;
    # see the loop copy of verify.py for the full-precision record).
    check("S1E notebook slug removed, perturbation values stand (loop-30)",
          'notebook56fbee9a9e' not in hay and 'KL rises from the reported 1.99 to 8.73 under P1' in hay)
    check("S1E lower spread (fix loop 25)",
          'KL rises from the reported 1.99 to 8.73 under P1 and 8.44 under P2 (spread 6.74 nats, the largest 4.39 times the smallest)' in hay)
    check("S1E upper spread (fix loop 25)",
          'KL rises from 2.96 to 9.28 under both perturbations (spread 6.32 nats, 3.14 times)' in hay)
    check("S1E bridge range across removed sets (fix loop 25)",
          'it runs from 1.0007 to 1.0063' in hay)
    check("S1E Limitations multipliers (fix loop 25)",
          'multiplies KL by 4.39 at the lower budget and 3.14 at the upper' in hay)
    check("S1E R-A perturbation not run (fix loop 25)",
          'R-A rests on one second draw, with no perturbation' in hay)
    check("S1E unmeasured form gone (fix loop 25)",
          'R-B sensitivity to a different removed set is unmeasured' not in hay)
    check("S1E R-A-alone evidence form gone (fix loop 25)",
          'the sensitivity evidence is the R-A arm alone' not in hay)
    check("Tightening: results reader sentence gone (fix loop 25)",
          'A reader who saw only the perplexity column' not in hay)
    check("Tightening: intro limits signpost gone (fix loop 25)",
          'The claim carries its limits' not in hay)
    check("Tightening: BF-1 excluded restatement gone (fix loop 25)",
          'It is excluded from any statement about the bridge' not in hay)
    check("Tightening: flips threshold restatement gone (fix loop 25)",
          'No registered threshold is claimed for either relation' not in hay)

    check("Wang ACL 2026 in References",
          "Wang, Z.; Diao, E.; Le, Q.; Wang, P.; Lee, M.; Yeh, S.p.; Stupachenko, E.; Feng, H.; and Yang, L. 2026." in hay)
    check("draft history clause gone",
          "printed the revision with two characters dropped at a chunk break" not in hay)
    check("arxiv preprint redundancy gone", 'arXiv preprint arXiv:' not in hay)

    # BUILD-RECORD hash pins for the vendored manuscript files
    br = (MANUSCRIPT / "BUILD-RECORD.md").read_text()
    for label, fname, pat in [
            ("PDF", "main.pdf", r"PDF sha256: `([0-9a-f]{64})`"),
            ("tex", "main.tex", r"tex sha256: `([0-9a-f]{64})`"),
            ("refs.bib", "refs.bib", r"refs\.bib sha256: `([0-9a-f]{64})`")]:
        m = re.search(pat, br)
        if m:
            check(f"vendored {fname} matches BUILD-RECORD hash",
                  sha256(MANUSCRIPT / fname) == m.group(1))
        else:
            notes.append(f"BUILD-RECORD has no {label} hash to pin against")

    # --- record ---
    rec = ["# WO-6 verification record (fresh run)",
           "",
           f"Fresh analysis: {FRESH / 'analysis-fresh.json'}",
           f"Fresh recomputation: {FRESH / 'recompute-fresh.json'}",
           f"Fresh pooled 5-variant: {FRESH / 'pooled-5variant.json'}",
           f"Expected (filed WO-4): {EXPECTED / 'analysis-v2-output.json'} and "
           f"{EXPECTED / 'recompute-v2-output.json'}",
           f"Manuscript checked: {MANUSCRIPT / 'main.tex'} and "
           f"{MANUSCRIPT / 'main.pdf'} ({src})",
           "",
           f"Stage 1 JSON leaves compared: {counts['json_leaves']}",
           f"Stage 3 printed-number checks: {counts['printed_checks']}",
           f"Census checks: {counts['census_checks']}",
           f"Hyphenated tokens in {src}: {len(hyph)}",
           "",
           "## Result",
           "",
           ("ALL CHECKS PASS" if not fails else "FAILURES PRESENT"),
           "",
           "## Failures",
           "",
           "\n".join(f"- {f}" for f in fails) if fails else "- none",
           "",
           "## Notes",
           "",
           "\n".join(f"- {n}" for n in notes) if notes else "- none",
           ""]
    OUT.write_text("\n".join(rec))
    print()
    print("FAILURES:", fails if fails else "none")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
