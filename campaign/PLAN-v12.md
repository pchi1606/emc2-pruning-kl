# PLAN-v12 — REBUILD ADDENDUM to PLAN-v11 (Route A)

Filed 2026-12-05, under the Step 7 adjudication
(manuscript/step7/ADJUDICATION-AND-OPTIONS.md), which is the directing
record for everything in this addendum. Author decision 2026-12-05
11:45 CST: ROUTE A — rebuild Candidate 2 as a measurement paper.
This addendum registers every change BEFORE the rerun it governs
(WO-1 of the adjudication's work order). PLAN-v11 stands except where
this addendum amends it; a conflict is resolved in this addendum's
favour for the rebuild only, and each conflict is named where it
occurs. Battery r8.74 / gate 1.6.25, unchanged.

## A. Per-position record v2 (amends PLAN-v11 Section 5, Step 2's
## record spec, for the rebuild campaign only)

Per scored position, one record of 26 bytes, little-endian, struct
format `<ffBBffif`, sequence-major in 511-position blocks, fsynced,
file named `perpos-<cell>.bin` per cell, record count = file bytes
÷ 26, asserted before the next variant begins:

| # | Field | Type | Definition |
|---|---|---|---|
| 1 | KL | float32 | per-position D_KL(p_ref ‖ p_variant), as in v1 |
| 2 | dNLL | float32 | per-position change in negative log likelihood: (−log p_variant(t)) − (−log p_ref(t)) at the scored corpus token t, i.e. pc[t] − pv[t] from the two log-prob vectors. NEW in v2 — this is the field whose absence made BF-2's registered form uncomputable (REG-EMC2-11) |
| 3 | flip | uint8 | 1 if argmax p_variant ≠ argmax p_ref, else 0, as in v1 |
| 4 | class | uint8 | token-class tag per PLAN-v11 Section 2's assignment table, as in v1 |
| 5 | ref margin | float32 | top-1 minus top-2 log-probability of the reference distribution at this position, computed from the fp16-cached reference log-probs floated to float32. NEW in v2 (REF-M2 / GEM-M1 cure) |
| 6 | var margin | float32 | top-1 minus top-2 log-probability of the variant distribution, from the float32 log-softmax. NEW in v2 |
| 7 | sampled token | int32 | one token drawn from the reference distribution at this position (see B). NEW in v2 (SK-M5 cure) |
| 8 | sampled log-ratio | float32 | pc[t_s] − pv[t_s] at the sampled token t_s. NEW in v2 |

Implementation note IN-11 (registered here, binding): field 8 is
retained alongside field 7 because the sampled token alone cannot be
re-scored at analysis time (neither distribution is retained); the
Monte Carlo estimate SK-M5 requires is the mean of field 8, and it is
uncomputable from field 7 alone. The adjudication's WO-1 names the
sampled token; this note registers the log-ratio as its inseparable
companion field, not as a scope addition.

Margins (fields 5–6) are log-probability margins. The margin analysis
(WO-4) stratifies flips by the reference margin (field 5), the margin
the reference itself carries into the position.

## B. The sampled reference token (SK-M5 null)

Per position, the sampled token is drawn by the Gumbel-max rule from
the cached reference log-probs: t_s = argmax(pc + g), where g is a
Gumbel(0,1) vector over the vocabulary drawn from a torch.Generator
on the scoring device seeded 777000 + (sequence index), advanced
chunk-sequentially in the harness's fixed 128-position chunks (the
chunk size is part of the harness's frozen form, so the draw is
exactly reproducible from the seed rule). No extra forward pass: the
draw uses the cache the scoring already loads. The Monte Carlo KL
estimate is mean(field 8) over scored positions; its standard error
is std(field 8)/sqrt(n) per cell, reported beside it.

Decomposition (registered form, WO-4): per cell,
Δln PPL − KL = E_q[ℓ] − E_{p_ref}[ℓ], where ℓ is the per-position
log-ratio function, E_q[ℓ] is the measured Δln PPL (mean of field 2),
E_{p_ref}[ℓ] is the exact KL (mean of field 1), and the sampling
route's estimate of E_{p_ref}[ℓ] is mean(field 8). WO-4 reports the
decomposition with the sampling route's agreement against the exact
KL (MC estimate, its standard error, and the exact value).

## C. Full-position controls (amends the campaign's cell list)

The rebuild campaign (session S1C) scores, in addition to the six
S1B variants under identical construction, two control cells on the
FULL scored corpus (59 sequences, 30,149 positions):

- **identity**: the dense reference scored against its own cache,
  tag `identity`. Its per-position KL is the fp16 rounding floor at
  full size (SK-m1's restated bound rests on it).
- **noise**: the Step 2 noise control's construction, replicated
  exactly from exec_steps0_2.py — a fresh dense copy; torch.Generator
  seeded 99; per layer, idx = randperm(8192)[:max(1, int(8192 ×
  0.01))] channels zeroed in gate_proj and up_proj rows and
  down_proj columns — at dose 0.01, the dose Step 2's escalation
  selected and passed (KL 0.02696 on 2,044 positions). Tag `noise`.

Both controls emit record v2 files, score files, and variant
manifests in the campaign's forms. Step 2's own 2,044-position
identity/noise checks stand as run; these are campaign cells, not a
Step 2 re-run. BF-3's mass arm is re-based on the full-position
noise control (REF-M5, SK-M3): decile shares are same-base
(30,149 vs 30,149) and carry bootstrap intervals (WO-4).

## D. Registered-form changes to the BF presentations

- **BF-1**: reported as registered-but-untestable on the as-run
  grid. It is excluded from any null-form support sentence, in the
  paper and in every record. The matched pairs' Δln PPL differences
  and KL ratios print as measurements. No testable-BF-1 limb is
  bought in this rebuild (adjudication REF-F2).
- **BF-2**: RECOMPUTED IN REGISTERED FORM (adjudication section 5,
  binding). Per-resample ratios from per-sequence KL sums and
  per-sequence Δln PPL (per-sequence Δln PPL = mean of field 2 over
  the sequence's positions, equivalently the per-sequence dNLL sum
  ÷ 511); max/min cells re-selected within each resample; the
  spread computed per resample; seed 23; 1,000 resamples; percentile
  95% interval on the spread; per-cell bridge-ratio intervals from
  the same joint resamples. Estimability floors as in PLAN-v11
  Section 2 (ratio requires Δln PPL ≥ 0.05; BF-1 estimability
  Δln PPL > 0.005 stands for the BF-1 report).
- **BF-3 mass arm**: as registered in PLAN-v11 Section 2, on the
  full-position noise control (C above), decile shares printed
  with bootstrap intervals over sequences (seed 23, 1,000
  resamples; the share recomputed per resample from the resampled
  sequences' clipped per-position KL).
- **BF-3 class arm**: REDESCRIBED as a descriptive per-class table
  (flip share, position share, their ratio, per class per cell)
  with the arithmetic cap stated where the table prints (a class
  holding share s of positions cannot reach a ratio of 2 when
  2s > 1; class 2 holds 0.730538). It is not a failure test and is
  not counted in any "no failure test fires" sentence.
- **Null form**: the bridge-holds inference is WITHDRAWN. The
  rebuild makes no bridge claim. It reports the measured bridge
  ratios with their registered intervals and the BF verdicts as
  registered (BF-2 does not fire / fires, on the registered
  interval; BF-3 mass arm likewise; BF-1 not testable). No sentence
  of the form "none of the forms fires, therefore the bridge holds"
  may appear.

## E. Restated novelty delta (SK-F1 cure; registered text)

The delta is restated in the audit-role conjunction form. The
registered text, which WO-5 prints (front matter re-screened at
Step 8 if wording shifts):

"We audit two structured pruning procedures at matched
parameter-share budgets — R-A, the structured-Wanda baseline usage
published in An et al. 2024 (FLAP), and R-B, the ShortGPT
block-removal recipe (Men et al. 2024) — measuring teacher-forced
KL divergence and top-1 token flips directly on a frozen grid, and
test whether the perplexity changes reported for such pruning
predict those quantities. A sweep of the pruning literature from
2023 to 2026, run as filed in the sweep record (Semantic Scholar
attempted, one round ended by an HTTP 429 and not repeated;
OpenAlex not queried directly; saturation not met), finds no prior
audit of this form; the sweep's limits are stated wherever its
conclusion carries weight."

At every site the word "published" touches a recipe: R-A is a
published usage, not a standalone recipe; R-B is a published
recipe. The filing-record contribution statement is restated to
match at WO-8. The title's "Structured Pruning Recipes" is
re-screened at Step 8 against this delta.

## F. Reframe scope (REF-F1, REF-M1 cures)

The rebuilt paper is a direct measurement report. Every claim is
bounded to the grid as run: four cells, one 3B model, one corpus
pair, plus the two lower-budget sensitivity cells (R-A arm only —
the R-B draw-2 cell is the identical variant, disclosed, its
duplicate table row dropped). The universal recommendation
("belongs in every pruning evaluation") is withdrawn; any
recommendation is a scoped proposal for grids of this kind. The
motivation is rewritten to the grid's regime: on this grid the
damage is NOT invisible to perplexity (perplexity rises 4.25x to
18.96x across the cells); what perplexity does not state is the
cross-recipe KL cost ratio and the flip magnitudes. The Dutta et
al. framing may appear only as the literature's motivation, with
the grid's regime stated in the same breath. The 1.2–1.7
prediction band prints with its basis (the literature review's
perplexity-to-KL bridge, PLAN-v11 Section 3 item F-1) wherever it
is tested.

## G. Analytic FLOPs (REF-M4 cure; registered formula)

Per variant, analytic FLOPs per scored token =
2 × P + 4 × L × d × c̄, where P is the variant's counted
non-embedding parameters (dense total 3,212,749,824 minus the
embedding 128,256 × 3,072 = 394,002,432, minus achieved removals:
R-A achieved channels × 9,216; R-B removed blocks × 100,663,296),
L is the variant's surviving block count (28 for R-A and the
controls; 22 / 20 for R-B lower / upper), d = 3,072, and c̄ = 256,
the mean context length over scored positions (contexts 1..511).
The formula is the standard Kaplan-form simplification (the KV
side of grouped-query attention counted at full d; stated where
printed). Latency and memory behaviour are stated as not measured.
Computed in WO-4 from the filed manifests' achieved counts; no GPU.

## H. Session S1C (the rerun; WO-3)

One Kaggle session of the S1B shape (exec_steps3_4_v2.py; SESSION
`s1c`): snapshot fetch; Step 3 calibration regenerated under the
identical draws and seeds (a consistency check, registered here:
the regenerated R-A achieved counts and R-B rankings must equal
the S1B manifests' exactly; a mismatch is a finding, filed, and
the campaign does not proceed on mismatched calibration); ref
cache rebuild with the 0.01-nat verification against the Step 0
manifest; the six variants in S1B order; then the identity and
noise controls (C). Record v2 throughout. Tripwires, RSS bound,
spot-checks, rebuild routes, and kill lines carry over from
PLAN-v11 Section 5 Steps 3–4 unchanged. Prices: as priced in the
adjudication's WO-3 (about 50 minutes expected wall; about
3 GPU-h carried with margin).

Harvest set (same night, hash-verified): results.json,
state.jsonl, step3-manifest.json, step34-manifest.json,
token-classes.json, score-<cell>.jsonl and variant-<cell>.json
for all eight cells, perpos/perpos-<cell>.bin for all eight
cells. Calibration .pt files are not harvested (regeneration is
by the campaign scripts; the step3-manifest carries the draws).

## I. What this addendum does not change

The grid, budgets, seeds, corpora, bootstrap protocol (seed 23,
1,000 resamples, joint resampling), the BF thresholds, and the
Step 10 exit standard are PLAN-v11's, unchanged. WO-0's two author
decisions (test 10 AI-use statement; test 26 repository release)
are not agent items and are not touched here. The Step 7 build of
record (PDF 32aaa578…) is superseded by the rebuild; its record
stands as filed.

End of PLAN-v12 rebuild addendum.
