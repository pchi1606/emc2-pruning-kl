# Second environment check: WO-6 reproduction package

Run 2026-12-06, after the run in place passed.

## What the second environment was

- A fresh copy of the whole `reproduction/` directory (without its
  `outputs/`, so everything regenerated) placed in a clean directory:
  `/tmp/repro-second-env/reproduction`.
- A fresh virtual environment, `/tmp/repro-second-env/venv`, created
  with `python3 -m venv`, no site packages inherited. The only
  package installed into it was `numpy`, via `pip install numpy`.
- The run used the venv's Python on PATH: `PATH=/tmp/repro-second-env/venv/bin:$PATH ./reproduce.sh`.

Exact versions in the second environment: Python 3.12.3, numpy
2.5.5. The run in place used the system Python 3.12.3 with numpy
1.26.4, so the second environment differs in the numpy major
version, which is a stronger test than a rerun at the same version.

## Outcome

Exit code 0. `ALL CHECKS PASS`:

- Stage 1: 729 JSON leaves compared against the filed WO-4 analysis,
  0 failures.
- Stage 2: clean room recomputation `pass: true`, `fails: []`,
  109/109 comparisons ok.
- Stage 3: 141 printed number checks, census clean (em-dash 0,
  section sign 0, 119 hyphenated tokens in the rendered PDF).

The fresh values are identical bit for bit with the filed ones (e.g. ra-lower
KL 1.4697985285737085 and the BF-2 spread 1.0152392473135614 match
to every printed digit), and the fresh recomputation file is
identical byte for byte with the filed `recompute-v2-output.json`.

Note: the adjudication's work order names the author's MacBook as
the second environment for WO-6. The parent task for this package
directed the second environment check to run on this VM instead, in
a fresh venv in a clean directory; that is what was done and is
recorded here. A MacBook run remains available as a further check
at the author's launch and is not claimed here.

## Re-run (fix loop 11, 2026-12-06): re-vendored build, engine + recompute changes

Same method: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-11/reproduction`), a fresh venv (`/tmp/repro-second-env-11/venv`, only `numpy` installed), the venv's Python on PATH. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the WO-6 run: the vendored manuscript is now the fix-loop-11 build (PDF `6f23e85d…`, tex `5bc25bae…`); the vendored engine pools over the five distinct variants (analysis JSON carries the 5-variant pooled values); the vendored clean-room recomputation carries the new `diagnostics` section; the pooled script's cross-check and `verify_numbers.py` stage 2b compare the 6-variant values against the preserved fix-loop-7 record.

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 731 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 144 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only: max relative difference 1.3e-16 on the analysis JSON; one recompute entry (`identity.kl`) differs by 1 ULP between the fresh and filed runs (rel_diff 0.0 vs 3.1e-16, both ok); the diagnostics sections are identical. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 12, 2026-12-06): re-vendored build, verify_numbers stage-3 checks added

Same method: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-12/reproduction`), a fresh venv (`/tmp/repro-second-env-12/venv`, only `numpy` installed), the venv's Python on PATH. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-11 run: the vendored manuscript is now the fix-loop-12 build (PDF `1fdf5c1c…`, tex `3949a43c…`, refs.bib `0197b8ed…`); `verify_numbers.py` stage 3 gains 19 checks for the loop-12 printed numbers (control intervals and Monte Carlo KL values, Table 6 ninth-decile and Max KL rows, rho to three decimals, the small-damage sentence, the decile definition, the Dutta Figure 3 pointer, the Men nine-author and Wang ACL 2026 References entries, the draft-history clause gone, the arXiv-preprint redundancy gone).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 731 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 162 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only: max relative difference 1.3e-16 on the analysis JSON; one recompute entry (`identity.kl`) differs by 1 ULP between the fresh and filed runs (rel_diff 0.0 vs 3.1e-16, both ok); the diagnostics sections are identical. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 13, 2026-12-06): re-vendored build, BF-1 intervals filed in max/min orientation

Same method: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-13/reproduction`), a fresh venv (`/tmp/repro-second-env-13/venv`, only `numpy` installed), the venv's Python on PATH. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-12 run: the vendored manuscript is now the fix-loop-13 build (PDF `585c3eb8…`, tex `dc62e028…`, refs.bib `0197b8ed…` unchanged); the vendored engine emits `kl_ratio_ci_maxmin` on all 15 BF-1 pairs (analysis JSON gains 34 leaves: 15 pairs × 2 values plus the 2 matched-pair references × 2 values) and the vendored clean-room recomputation carries the new `bf1_intervals` section; `verify_numbers.py` stage 2 compares the `bf1_intervals` section fresh vs filed, stage 3 checks the printed BF-1 intervals against the filed `kl_ratio_ci_maxmin` field and carries the loop-13 text checks (Dutta rewording, R-B draw 2 by byte identity, availability softening, band deleted).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis (731 + 34 new max/min leaves), 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 168 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only: max relative difference 1.3e-16 on the analysis JSON; one recompute entry (`identity.kl`) differs by 1 ULP between the fresh and filed runs (rel_diff 0.0 vs 3.1e-16, both ok); the diagnostics sections are identical; the `bf1_intervals` sections are identical; the pooled values agree to last-digit serialization (pearson_kl_flip ...4801 vs ...480, pearson_dlnppl_flip ...1314 vs ...1315). The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 14, 2026-12-06): re-vendored build, prediction paragraph deleted, ShortGPT year corrected

Same method: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-14/reproduction`), a fresh venv (`/tmp/repro-second-env-14/venv`, only `numpy` installed), the venv's Python on PATH. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-13 run: the vendored manuscript is now the fix-loop-14 build (PDF `2e11b1e…`, tex `f6a213f3…`, refs.bib `5d86c998…`); `verify_numbers.py` stage 3 gains 5 loop-14 checks (prediction verdict/omission sentences gone, subsection retitled to pilot cell, pilot-cell sentence standalone, Table 5 Diff. header) and moves the Men delta and Men References checks to the 2025 venue year. No expected-record regeneration was needed (no JSON or analysis change in this loop).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 173 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only: max relative difference 1.3e-16 on the analysis JSON; one recompute entry (`identity.kl`) differs by 1 ULP between the fresh and filed runs (rel_diff 0.0 vs 3.1e-16, both ok); the diagnostics and `bf1_intervals` sections are identical; the pooled values agree to last-digit serialization. One fresh-only metadata leaf in the pooled JSON (`filed_6_variant_values_compared_against`, a label the script writes) is not a value disagreement. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 15, 2026-12-06): re-vendored build, S1D findings + panel-13 core

Same method: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-15/reproduction`), a fresh venv (`/tmp/repro-second-env-15/venv`, only `numpy` installed), the venv's Python on PATH. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-14 run: the vendored manuscript is now the fix-loop-15 build (PDF `34e4a4a7…`, tex `163086e5…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 16 loop-15 checks (S1D (a) removed-set overlaps and filed rankings, S1D (b) draw 3 / three-draw invariance / perturbation cure, PPL-rounding correction, Table 5 caption and header, Gap units, Table 6 margin bins, pilot locator, ShortGPT parenthetical, Table 2 draw-3 row rule) and moves the identity-interval, Table 6 ninth-row, pilot-sentence, and Diff.-header checks to their new forms. No expected-record regeneration was needed (no JSON or analysis change in this loop — the draw-3 cells are byte-identical to the filed R-B cells, so the filed WO-4 values stand).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 189 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only: max relative difference 1.3e-16 on the analysis JSON; one recompute entry (`identity.kl`) differs by 1 ULP between the fresh and filed runs (3.4153559500404255e-07 vs 3.4153559500404266e-07, both ok); the diagnostics and `bf1_intervals` sections are identical; the pooled values agree to last-digit serialization. One fresh-only metadata leaf in the pooled JSON (`filed_6_variant_values_compared_against`, a label the script writes) is not a value disagreement. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 16, 2026-12-06): re-vendored build, panel-14 convergent core

Same method, with one substitution recorded honestly: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-16/reproduction`); the venv is the loop-15 venv (`/tmp/repro-second-env-15/venv`, only `numpy` installed), NOT a fresh one — /tmp is a 512M tmpfs at 85% full and a fresh `python3 -m venv` + pip install numpy failed with ENOSPC, so the loop-15 venv was reused (its Python and numpy were never modified by any run). The package copy itself is fresh. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-15 run: the vendored manuscript is now the fix-loop-16 build (PDF `fea696c5…`, tex `a73f14e9…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 5 loop-16 checks (Table 2 draw-3 scoping, Table 3 draw-3 caption, S1D slug, 109 draw-3 byte identity, BF-1 draw-3 pointer clause, R-B draw-sensitivity distinction) and moves the fidelity-overlaps, PPL-rounding, and Table 2 row-rule checks to their new forms; the "ranking files filed" check now accepts the unchanged tex form alongside the rendered form (the reflow hyphenates "analysis" at the Table 1 float boundary in pdftotext's default extraction — an extraction artifact, not a manuscript change). No expected-record regeneration was needed (no JSON or analysis change in this loop — the only printed-number change is the PPL-rounding bound, 0.04 to 0.05 percent).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 194 printed-number checks against the vendored manuscript, 0 failures.

The fresh values agree with the filed ones to last-digit float serialization only (the clean run's fresh analysis JSON is identical to the system run's fresh analysis JSON, compared directly). The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 17, 2026-12-07): re-vendored build, panel-15 convergent core

Same method, with one substitution recorded honestly: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-17/reproduction`); the venv is the loop-15 venv (`/tmp/repro-second-env-15/venv`, only `numpy` installed), NOT a fresh one — /tmp is a 512M tmpfs at 87% full and a fresh `python3 -m venv` + pip install numpy would fail with ENOSPC, as in loop 16; the package copy itself is fresh. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-16 run: the vendored manuscript is now the fix-loop-17 build (PDF `5d60d9ae…`, tex `522d693a…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 10 loop-17 checks (Tables 3/4/5/6 draw-3 scoping, Introduction sensitivity qualification, test-51 interval-claim qualifications at both sites, cold-read-17 near-stop cures) and moves the Table 3 caption check to its new scoped form. No expected-record regeneration was needed (no JSON or analysis change in this loop — no printed number changed).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 204 printed-number checks against the vendored manuscript, 0 failures.

The two fresh analysis JSONs (system run vs clean run) agree except two leaves differing by 1 ULP in last-digit serialization — `felicio_kl_flip/pearson_pooled` 0.83457203990548 vs 0.8345720399054801 and `flip_vs_dlnppl_descriptive/pearson_pooled` 0.8299564472541315 vs 0.8299564472541314 — a numpy-version float-formatting difference (1.26.4 vs 2.5.5), not a value disagreement: both round to the printed 0.835 and 0.830, and stage 1 passes with 0 failures against the filed values. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 18, 2026-12-07): re-vendored build, panel-16 convergent core

Same method, with NO substitution this time: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-18/reproduction`); the venv is FRESH (`/tmp/repro-second-env-18/venv`, only `numpy` installed) — /tmp was cleared since loops 16/17 (512M tmpfs at 1% full when the run started), so a fresh `python3 -m venv` + pip install numpy succeeded. The package copy itself is fresh. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-17 run: the vendored manuscript is now the fix-loop-18 build (PDF `1d2ac3f2…`, tex `82d24e17…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 7 loop-18 checks (Table 6 caption draw counts scoped, BF-1 draw-3 plural, Abstract sensitivity-ratio exception, NS2 estimated-numbers qualification at both sites, Limitations heading/draw-counts scoping) and moves the BF-1, Table 6, and test-51 checks to their new forms. No expected-record regeneration was needed (no JSON or analysis change in this loop — no printed number changed).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 211 printed-number checks against the vendored manuscript, 0 failures.

The two fresh analysis JSONs (system run vs clean run) agree except two leaves differing by 1 ULP in last-digit serialization — `felicio_kl_flip/pearson_pooled` 0.83457203990548 vs 0.8345720399054801 and `flip_vs_dlnppl_descriptive/pearson_pooled` 0.8299564472541315 vs 0.8299564472541314 — a numpy-version float-formatting difference (1.26.4 vs 2.5.5), not a value disagreement: both round to the printed 0.835 and 0.830, and stage 1 passes with 0 failures against the filed values. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 19, 2026-12-07): re-vendored build, panel-17 convergent core

Same method, with NO substitution this time: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-19/reproduction`); the venv is FRESH (`/tmp/repro-second-env-19/venv`, only `numpy` installed) — /tmp had 425M free when the run started, so a fresh `python3 -m venv` + pip install numpy succeeded. The package copy itself is fresh. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-18 run: the vendored manuscript is now the fix-loop-19 build (PDF `a177dab2…`, tex `e167d81c…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 19 loop-19 checks (test-51 interval-claim restrictions at both sites, Table 6 caption cell mapping, Abstract exception about the interval, R-A stable-across-draws wording, procedures heading, draw-3 run-later flag, old-wording-gone and tightening checks) and moves the S1D draw-3, Table 6, and Abstract checks to their new forms. No expected-record regeneration was needed (no JSON or analysis change in this loop — no printed number changed as a value; the numeric-token diff shows one added digit token, "3", the Table 6 caption's new "(draw 3 upper cell)" parenthetical, a label, not a measured value).

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 230 printed-number checks against the vendored manuscript, 0 failures.

The two fresh analysis JSONs (system run vs clean run) agree except two leaves differing by 1 ULP in last-digit serialization — `felicio_kl_flip/pearson_pooled` 0.83457203990548 vs 0.8345720399054801 and `flip_vs_dlnppl_descriptive/pearson_pooled` 0.8299564472541315 vs 0.8299564472541314 — a numpy-version float-formatting difference (1.26.4 vs 2.5.5), not a value disagreement: both round to the printed 0.835 and 0.830, and stage 1 passes with 0 failures against the filed values. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.

## Re-run (fix loop 20, 2026-12-07): re-vendored build, panel-18 convergent core

Same method, with NO substitution this time: a fresh copy of the whole `reproduction/` directory (without its `outputs/`) in a clean directory (`/tmp/repro-second-env-20/reproduction`); the venv is FRESH (`/tmp/repro-second-env-20/venv`, only `numpy` installed) — /tmp had 337M free when the run started, so a fresh `python3 -m venv` + pip install numpy succeeded. The package copy itself is fresh. Exact versions: Python 3.12.3, numpy 2.5.5 (system run: numpy 1.26.4 — the numpy-major difference stands).

What changed since the fix-loop-19 run: the vendored manuscript is now the fix-loop-20 build (PDF `e7523a65…`, tex `ff7cee55…`, refs.bib `5d86c998…` unchanged); `verify_numbers.py` stage 3 gains 7 loop-20 checks (the PPL floor restatements at both sites, the Table 5 row-label standardization, the Table 5 caption d2 definition removal, the contingency draw-range wording, and the old-floor-gone checks) and moves the fidelity, test-51, NS2, and Abstract-exception checks to their new forms. No expected-record regeneration was needed (no JSON or analysis change in this loop — no printed number changed as a value; the numeric-token diff shows 860 → 859 digit tokens, all accounted for: the PPL floor restatement 4.25→4.24 and 43.94→43.82 at two sites, the Limitations bound now named 0.9983, the tightening "on one 3B model" → "on one model", and the dropped caption definition "d2 is draw 2.").

Outcome: exit code 0. `ALL CHECKS PASS`:

- Stage 1: 765 JSON leaves compared against the filed analysis, 0 failures.
- Stage 2: clean-room recomputation `pass: true`, `fails: []`, 109/109 comparisons ok; diagnostics `pass: true`; bf1 intervals `pass: true`, 15/15 pairs.
- Stage 2b: pooled 5-variant n=295, 0 failures.
- Stage 3: 237 printed-number checks against the vendored manuscript, 0 failures.

The two fresh analysis JSONs (system run vs clean run) agree except two leaves differing by 1 ULP in last-digit serialization — `felicio_kl_flip/pearson_pooled` 0.83457203990548 vs 0.8345720399054801 and `flip_vs_dlnppl_descriptive/pearson_pooled` 0.8299564472541315 vs 0.8299564472541314 — a numpy-version float-formatting difference (1.26.4 vs 2.5.5), not a value disagreement: both round to the printed 0.835 and 0.830, and stage 1 passes with 0 failures against the filed values. The MacBook note above still stands: a MacBook run remains available as a further check and is not claimed here.
