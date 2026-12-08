# STEP 5 — REBUILD ANALYSIS (WO-4)

Filed 2026-12-06, Route A rebuild, PLAN-v12. Inputs: S1C harvest
`kaggle-pilot/execution/harvest/s1c/` (HARVEST-RECORD.md: rerun
COMPLETE Dec 5, 2026 20:36–21:22 CST; Step 3 passes; cache verify
delta 0.0 nats vs 2.336028; 8/8 cells scored). Engine
`kaggle-pilot/execution/analysis_v2.py` (sha256
924b8de95196d6ca8ca2cc168865cd652109fdffcc32272447f689d70ce3088f);
clean-room `kaggle-pilot/execution/recompute_v2.py` (sha256
cb332c7c88bed3e5b1855c1e4290f1f4d0e75966927684ff402cfe590abb2781).
Engine output `analysis-v2-output.json`; recompute output
`recompute-v2-output.json`. All 30,149 positions per cell, 59
sequences of 511. Bootstrap: seed 23, 1,000 resamples, joint
resampling over sequences, throughout.

## 0. Field coverage — the gap that killed the original BF-2

Per-position record v2 is real and complete in every harvested
file (8 files, 783,874 bytes = 30,149 × 26, layout
`<ffBBffif`):

- dNLL (field 2): finite at all 30,149 positions in all 8 cells;
  nonzero at 100.0% of positions in the six variants and both
  controls' scored positions (identity: 99.98% — the remaining
  positions are exact zeros from the fp16 cache-against-itself
  rounding, expected).
- KL, ref margin, var margin, sampled log-ratio: finite at all
  positions in all 8 cells. Sampled token ids range 0–128,001
  (vocabulary bounds). Classes 0–3 all present, counts identical
  across cells ([1567, 4181, 22025, 2376]).
- Per-sequence cross-check (harvest record): score-file
  per-sequence kl_sum / flips / dnll vs perpos per-sequence sums —
  max |kl_sum| difference 8.0e-05, max |dnll| 1.8e-04 (float32
  rounding), flips exact for all 8 cells; nll_r identical across
  all 8 cells for every sequence (same reference cache).

The registered BF-2 form is computable: per-sequence Δln PPL
(mean of field 2) exists for every sequence in every cell.

## 1. Per-cell measurements

| cell | KL [95% CI] | Δln PPL [95% CI] | flip rate [95% CI] | flips |
|---|---|---|---|---|
| ra-lower | 1.4698 [1.4181, 1.5206] | 1.4468 [1.3920, 1.5035] | 0.5301 [0.5179, 0.5425] | 15,981 |
| ra-upper | 1.8719 [1.8242, 1.9215] | 1.8506 [1.7991, 1.9054] | 0.5856 [0.5735, 0.5982] | 17,654 |
| rb-lower | 1.9866 [1.8590, 2.1335] | 1.9853 [1.8615, 2.1309] | 0.5640 [0.5518, 0.5769] | 17,003 |
| rb-upper | 2.9562 [2.8873, 3.0260] | 2.9416 [2.8752, 3.0101] | 0.6727 [0.6649, 0.6800] | 20,282 |
| ra-lower-d2 | 1.4685 [1.4177, 1.5156] | 1.4441 [1.3910, 1.4983] | 0.5294 [0.5175, 0.5418] | 15,961 |
| rb-lower-d2 | 1.9866 [1.8590, 2.1335] | 1.9853 [1.8615, 2.1309] | 0.5640 [0.5518, 0.5769] | 17,003 |
| identity | 0.00000034 | −0.00000056 | 0.0000 (0 flips) | 0 |
| noise | 0.0284 [0.0269, 0.0300] | 0.0254 [0.0219, 0.0289] | 0.0793 [0.0756, 0.0830] | 2,390 |

Full precision is in `analysis-v2-output.json`. S1B vs S1C:
all six variants' KL, Δln PPL and flip rate are EXACTLY equal
(max difference 0.0), as are all six CIs — the scoring is
bit-reproducible across the two runs on this stack.

## 2. BF-2 IN REGISTERED FORM — computable, does not fire

Per-resample ratios from per-sequence KL sums and per-sequence
Δln PPL, max/min re-selected within each resample, seed 23,
1,000 resamples (PLAN-v12 section D). All four cells estimable
(Δln PPL ≥ 0.05 in every cell).

| cell | bridge ratio KL/Δln PPL | 95% CI (joint resamples) |
|---|---|---|
| ra-lower | 1.0159 | [1.0061, 1.0253] |
| ra-upper | 1.0115 | [1.0035, 1.0196] |
| rb-lower | 1.0007 | [0.9925, 1.0092] |
| rb-upper | 1.0049 | [0.9985, 1.0119] |

- Point spread: **1.0152**. Registered 95% interval on the
  spread: **[1.0050, 1.0266]**.
- **FIRES: NO.** The fire rule needs the point spread ≥ 2 AND
  the interval's lower bound above 2. The interval's upper bound
  (1.0266) is far below 2. Against the adjudication's extreme
  bound (1.3137, the most extreme spread consistent with the
  filed per-cell CIs): the actual registered interval is far
  tighter — the registered form, now computed from the retained
  per-position data, puts the spread at 1.015 with a 95%
  interval entirely inside [1.005, 1.027].
- What it decides: the measured bridge ratios are 1.00–1.02 with
  registered intervals; no bridge claim is made (PLAN-v12
  section D: the bridge-holds inference is withdrawn). The
  verdict is "BF-2 does not fire, on the registered interval",
  and the interval is printed with it.

## 3. BF-1 — registered-but-untestable, excluded from null support

Matched cross-recipe pairs (same budget, draw 1):

| pair | Δln PPL difference | KL ratio | KL-ratio CI | share diff (pp) |
|---|---|---|---|---|
| ra-lower / rb-lower | 0.5385 | 1.3516 | [0.6830, 0.7924] * | 0.0034 |
| ra-upper / rb-upper | 1.0910 | 1.5793 | [0.6104, 0.6538] * | 0.0019 |

\* Engine note (presentation only, no verdict turns on it):
`kl_ratio_ci` is printed in a/b orientation (ra/rb, i.e. the
reciprocal of the printed max/min ratio), so the intervals read
as [1.262, 1.464] and [1.530, 1.639] in max/min orientation.
Either way no pair passes the Δln PPL gate (≤ 0.02 nats), so
BF-1 is not testable on this grid; the gate fails first, before
any ratio test. All 15 cross-recipe pairs were checked; the
smallest Δln PPL difference among them is 0.1348
(ra-upper / rb-lower), still 6.7× the gate. **FIRES: NO;
TESTABLE: NO.** BF-1 is excluded from every null-form support
sentence, per PLAN-v12.

## 4. BF-3

Mass arm (full-position noise control, decile = 3,015 positions):

| cell | top-decile share [95% CI] | fires |
|---|---|---|
| ra-lower | 0.3408 [0.3333, 0.3476] | No |
| ra-upper | 0.3227 [0.3159, 0.3285] | No |
| rb-lower | 0.4017 [0.3876, 0.4157] | No |
| rb-upper | 0.2526 [0.2477, 0.2568] | No |
| ra-lower-d2 | 0.3388 [0.3311, 0.3459] | No |
| rb-lower-d2 | 0.4017 [0.3876, 0.4157] | No |
| noise (control) | 0.5117 [0.4908, 0.5295] | — |

Fire needs share ≥ 0.50 AND above the noise share; no cell
reaches either condition. **FIRES: NO.** (The noise control's
own share sits at the 0.50 boundary with a CI straddling it;
that is the control's property, not a cell's.)

Class arm — descriptive table only (PLAN-v12: not a failure
test; the arithmetic cap is stated where the table prints: a
class holding share s of positions cannot reach a ratio of 2
when 2s > 1; class 2 holds 0.730538). Largest flip-share /
position-share ratio in any cell: 1.385 (class 3, rb-lower),
against the old 2× bar — unchanged from S1B. Full per-class
table (all 8 cells) is in `analysis-v2-output.json`
(`bf3_class_descriptive`).

## 5. Controls

- **identity** (full 30,149 positions): KL mean 3.4e-07, flip
  count 0, Δln PPL −5.6e-07. Per-position |KL|: mean 1.74e-04,
  p99.9 0.00145, max 0.00182 — the fp16 rounding floor at full
  size, both signs; the SK-m1 restated bound rests on it.
- **noise** (dose 0.01, seed 99, Step 2's construction
  replicated): KL 0.0284 [0.0269, 0.0300], Δln PPL 0.0254,
  flip rate 0.0793 (2,390 flips). Full-position, same base as
  the cells (30,149 vs 30,149).

## 6. Margin stratification and flip analysis

Flips concentrate at low reference margins, monotonically in
every cell (decile 1 = lowest reference margin):

| cell | flip rate, lowest-margin decile | highest-margin decile | lowest-margin half: rate / share of flips |
|---|---|---|---|
| ra-lower | 0.761 | 0.253 | 0.6850 / 0.6562 |
| ra-upper | 0.804 | 0.348 | 0.7250 / 0.6288 |
| rb-lower | 0.745 | 0.448 | 0.6737 / 0.6067 |
| rb-upper | 0.830 | 0.591 | 0.7671 / 0.5791 |

Felicio relation (59 × 6 per-sequence points, descriptive, no
registered threshold): pooled Spearman(KL, flip rate) 0.7783,
Pearson 0.8217; per-cell Spearman 0.44–0.63. Flip rate vs
Δln PPL: Spearman 0.7683, Pearson 0.8165.

## 7. SK-M5 decomposition (Monte Carlo null)

Per cell, mean of the sampled-token log-ratio (field 8) against
the exact KL (mean of field 1), with standard error:

| cell | MC KL ± SE | exact KL | difference (in SE) | Δln PPL − KL |
|---|---|---|---|---|
| ra-lower | 1.4809 ± 0.0119 | 1.4698 | +0.0111 (0.93) | −0.0230 |
| ra-upper | 1.8872 ± 0.0136 | 1.8719 | +0.0153 (1.12) | −0.0213 |
| rb-lower | 2.0073 ± 0.0182 | 1.9866 | +0.0207 (1.14) | −0.0013 |
| rb-upper | 2.9664 ± 0.0151 | 2.9562 | +0.0102 (0.67) | −0.0146 |
| ra-lower-d2 | 1.4812 ± 0.0119 | 1.4685 | +0.0128 (1.07) | −0.0244 |
| rb-lower-d2 | 2.0073 ± 0.0182 | 1.9866 | +0.0207 (1.14) | −0.0013 |

The sampling route's estimate agrees with the exact KL within
~1 SE in every cell: the Monte Carlo null validates. The
decomposition gap Δln PPL − KL is small and negative in every
cell (the data distribution's expected log-ratio sits slightly
below the reference expectation); it is near zero for R-B
(−0.0013) and −0.021 to −0.024 for R-A.

## 8. Analytic FLOPs (PLAN-v12 section G)

2 × P + 4 × L × d × c̄, P = variant non-embedding parameters,
L = surviving blocks, d = 3,072, c̄ = 256. Latency and memory
behaviour not measured.

| cell | non-embedding params | layers | FLOPs / token |
|---|---|---|---|
| ra-lower | 2,214,657,024 | 28 | 4,517,394,432 |
| ra-upper | 2,013,379,584 | 28 | 4,114,839,552 |
| rb-lower | 2,214,767,616 | 22 | 4,498,741,248 |
| rb-upper | 2,013,441,024 | 20 | 4,089,796,608 |
| ra-lower-d2 | 2,214,657,024 | 28 | 4,517,394,432 |
| rb-lower-d2 | 2,214,767,616 | 22 | 4,498,741,248 |
| identity | 2,818,747,392 | 28 | 5,725,575,168 |
| noise | 2,818,747,392 | 28 | 5,725,575,168 |

## 9. Clean-room recomputation — PASS

`recompute_v2.py`, written from PLAN-v11 Section 2 + PLAN-v12
only, reading only the retained per-position files:
**109 comparisons, 0 fails.** Every per-cell KL, Δln PPL,
flip rate, flip count and MC KL agrees to 1e-6 relative;
every bootstrap CI bound agrees to 1% relative (in fact to
~3e-08 absolute, float32 rounding); BF-2 spread CI and verdict
agree; BF-3 shares and verdict agree.

Cross-checks against the harvested manifests (results.json /
variant-*.json / step34-manifest.json): per-cell point
estimates agree with the engine to ≤ 1.5e-08 absolute;
bootstrap CI bounds agree to ≤ 2.9e-08 absolute; flip rates
exact. S1B vs S1C point values: exactly equal (0.0 difference)
for all six variants.

## 10. Verdicts (registered forms, PLAN-v12)

- **BF-1: NOT TESTABLE on the as-run grid; does not fire.**
  Excluded from null support.
- **BF-2: does NOT fire, in registered form.** Spread 1.0152,
  95% interval [1.0050, 1.0266] — computed from the retained
  per-position Δln PPL, closing REG-EMC2-11.
- **BF-3 mass arm: does NOT fire.** Class arm: descriptive
  only.
- **No bridge claim is made.** The paper reports the measured
  bridge ratios with their registered intervals and the BF
  verdicts as registered.
- The null form of PLAN-v11 does not apply as a support
  sentence: BF-1 is untestable and BF-3's class arm is
  descriptive, so no "no failure test fires" sentence may
  carry a bridge conclusion. What stands is the direct
  measurement table (Section 1): at matched removal, block
  removal costs 1.35× (lower) to 1.58× (upper) the KL of
  channel pruning, with top-1 flips of 53–67%; perplexity
  changes track KL at ratios 1.00–1.02 with registered
  intervals; the 1.2–1.7 prediction band is not confirmed on
  this grid.

## Trace table

Every number in this file traces to `analysis-v2-output.json`
(engine) or the harvest files it cites; the recompute output
`recompute-v2-output.json` confirms each. Sources:

- Per-cell KL / Δln PPL / flip rate / CIs: perpos-<cell>.bin
  via analysis_v2.py; filed in results.json variants.<cell>
  (.score and .ci); recomputed by recompute_v2.py.
- BF-2 ratios, spread, spread CI: per-sequence KL and Δln PPL
  sums from perpos-<cell>.bin (fields 1–2), joint bootstrap
  seed 23 / 1,000 resamples; recomputed independently.
- BF-1 pairs: per-sequence sums as above + variant-<cell>.json
  achieved_share / blocks_removed.
- BF-3 mass shares: clipped per-position KL from
  perpos-<cell>.bin, decile 3,015 positions; noise control
  from perpos-noise.bin.
- BF-3 class table: fields 3–4 (flip, class) of
  perpos-<cell>.bin.
- Margins: fields 5–6 (mref, mvar) of perpos-<cell>.bin.
- SK-M5: field 8 (slr) mean ± SE vs field 1 (kl) mean, from
  perpos-<cell>.bin.
- FLOPs: variant-<cell>.json achieved_channels_removed /
  blocks_removed + PLAN-v12 section G formula.
- Identity floor: perpos-identity.bin fields 1 and 3.
- S1B comparison: harvest/s1b-v2/results.json.
- Calibration / cache: harvest/s1c/step3-manifest.json,
  step34-manifest.json, results.json (cache_verify,
  refcache_s1c), state.jsonl.

End of STEP5-REBUILD-ANALYSIS.md.

## Addendum (fix loop 7, 2026-12-06): pooled correlations corrected to five distinct variants

The Felicio relation in section 6 pools over 59 x 6 = 354 per-sequence points, but R-B lower draw 2 is byte-identical to R-B lower, so the pooled values double-count that variant. Recomputed over the five distinct variants (295 per-sequence points) from the same per-position record v2 files, with the same aggregation and Spearman definition (recompute_pooled_5variant.py; cross-checked: the 6-variant recomputation reproduces the filed values exactly, all four within 1e-12): pooled Spearman(KL, flip rate) 0.8185, Pearson 0.8346; flip rate vs change in log perplexity: Spearman 0.8095, Pearson 0.8300. Per-cell Spearman values are unchanged. The paper prints the corrected values (0.818, 0.835, 0.809, 0.830 over 295 points). Record: manuscript/rebuild/fix-loop-7/pooled-correlations-5variant.json.

## Addendum (fix loop 11, 2026-12-06): pooled values moved into the engine; R-B lower diagnostics added to the recomputation

- Pooled correlations (panel-9 item 12): analysis_v2.py now pools over the five distinct variants (295 points) by construction; the pooled blocks in analysis-v2-output.json carry the corrected values (Spearman 0.8185, Pearson 0.8346; flip rate vs change in log perplexity Spearman 0.8095, Pearson 0.8300), which agree with the fix-loop-7 recomputation to <1e-12 on all four values. The superseded 6-variant values (0.7783, 0.8217, 0.7683, 0.8165; 354 points) are preserved only in fix-loop-7/pooled-correlations-5variant.json (filed_6_variant_values_for_comparison) and in the reproduction package's expected/pooled-correlations-5variant.json; recompute_pooled_5variant.py's cross-check and verify_numbers.py stage 2b now compare against those preserved values. Regeneration diff: only the two pooled blocks changed (n_points 354 -> 295, the four pooled values, plus a note key); every other JSON leaf is identical. (The fix-loop-7 addendum above says the 6-variant recomputation reproduces "the filed values exactly"; as of this loop the filed values are the 5-variant ones, and the cross-check target is the preserved 6-variant record named here.)
- R-B lower dispersion diagnostics (panel-9 item 6): recompute_v2.py now carries a diagnostics section, recomputed from the raw per-position files (per-sequence means over the 59 sequences, sample SD ddof=1; drop-three fraction = SD of the 56 lowest per-sequence KL means / full SD; normal width = 2 x 1.96 x SD / sqrt(59)). The paper's printed values are verified: R-B lower per-sequence KL SD 0.5359 (printed 0.536), span 1.41 to 4.16, drop-three fraction 0.6275 (printed 63%), per-position KL max 49.1, per-sequence change-in-log-perplexity SD 0.5386 (printed 0.539), implied normal width 0.2735 (printed 0.273). The other cells fall inside the printed ranges (SD 0.204 to 0.268; spans 1.07 to 2.03, 1.49 to 2.49, 2.47 to 3.79; drop-three 83 to 87%; per-position maxima 15.8 to 30.2; change-in-log-perplexity SD 0.216 to 0.266). Diagnostics PASS; the 109-comparison count is unchanged (diagnostics are a separate section, not folded into the 109).
- Prediction band (panel-9 item 5): the 1.2 to 1.7 band is the study plan's pre-registered prediction (PLAN-v3 states the bridge ratio band 1.2 to 1.7; section 10 of this analysis calls it the prediction band). The literature review that supplied its inputs is no longer in the filed record, so the band is stated in the paper as the plan's prediction, not as a claim about the published literature. The pilot cell numbers (KL 1.16579, change in log perplexity 1.1442, 4,088 tokens) trace to the filed Kaggle pilot harvest record (kaggle-pilot/HARVEST-RECORD.md line 27: wanda20_scoring).

## Addendum (fix loop 13, 2026-12-06): BF-1 intervals filed in max/min orientation; prediction band deleted from the paper

- BF-1 intervals (panel-11 MINOR-2): analysis_v2.py now emits `kl_ratio_ci_maxmin` for every BF-1 pair — the exact reciprocal [1/ci[1], 1/ci[0]] of the filed pair-order interval — alongside the existing `kl_ratio_ci`. Regeneration diff: only the new field on the 15 pairs (plus the 2 matched-pair references to the same dicts); every other JSON leaf is identical. recompute_v2.py now carries a `bf1_intervals` section that recomputes each pair's ratio CI from the raw per-position files with the same bootstrap index stream as the engine (PCG64 seed 23) and checks each filed max/min interval is the exact reciprocal of the filed pair-order interval; all 15 pairs pass (worst recomputed-vs-filed CI relative difference 0.0). The section has its own pass flag and is NOT part of the 109-comparison count. The manuscript's printed intervals ([1.262, 1.464] and [1.529, 1.638] for the two matched pairs) are unchanged and are now checked against the filed `kl_ratio_ci_maxmin` field by the reproduction package's stage-3 verifier.
- Prediction band (panel-11 MINOR-3): the 1.2 to 1.7 band is DELETED from the paper in fix loop 13 (the alternative the panel named — filing the lost review — is impossible: the review report was permanently deleted on the author's order 2026-11-30). The prediction subsection now states the study plan registered a numeric prediction before the campaign without printing its values, and states why they are not printed (the literature review that supplied them is no longer in the filed record). The fix-loop-11 addendum above, which says "the band is stated in the paper as the plan's prediction", is superseded by this deletion; the band's values remain in this analysis record (section 10, the prediction band) and in PLAN-v3 as the plan's prediction. The pilot cell numbers are unchanged and still trace to the filed Kaggle pilot harvest record.
- Diagnostics coverage (panel-11 MINOR-1): see `kaggle-pilot/execution/DIAGNOSTICS-COVERAGE-NOTE.md`, filed in this loop, which states exactly where each Table 6 value and each R-B lower per-sequence statistic is covered and what is not among the 109 comparisons. No values were moved into the analysis record by this note; the maxima and per-sequence statistics remain covered by the recomputation's diagnostics section only.
