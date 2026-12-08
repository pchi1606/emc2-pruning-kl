# HARVEST RECORD — EMC2 Steps 3–4 (S1C), Kaggle Version 1

- Notebook: https://www.kaggle.com/code/aipeppers/notebook49ebf80e5e
- Version: 1, scriptVersionId 378709923, account AI_Peppers (Private)
- Launched: Dec 5, 2026 18:11:43 CST (job emc2-s1c-launch-dec5); GPU T4 x2; Internet ON
- Dataset attached: aipeppers/s1-exec02-inputs (Version 2, same as S1B v2)
- Inputs staged at launch: step1-provenance-table.json, norms3b.pt, step0-manifest.json,
  step3-manifest-s1b.json (2.13 kB — the S1B manifest, used for the section H consistency check)
- Run status: **COMPLETE (successful)** — "2782.9 second run - successful" (46m 23s), per the Logs tab
- Run clock (state.jsonl epoch times): probe 20:36:29 CST → STEP4_DONE 21:22:03 CST Dec 5
  (2,734 s span; launched 18:11:43 CST, so ~2.4 h queued — consistent with the 20:30 check
  reporting Queued, and with the 22:57 check reporting Complete)
- Checked: Dec 5, 2026 22:57–23:00 CST (status) via the live browser (account AI_Peppers)
- Harvested: Dec 5, 2026 23:0x–Dec 6, 2026 00:2x CST by job emc2-s1c-run-check-followup2
- The old failed notebook notebook429ce051af was NOT checked. No older S1C notebook exists (Version 1 of 1).

## Method note (read this before trusting any value below)

- The 8 perpos .bin files were downloaded as real files from the Output tab (exec02/perpos/)
  via each file's own Download button. All 783,874 bytes each; sha256 below.
- The 21 text files (results.json, state.jsonl, step3-manifest.json, step34-manifest.json,
  token-classes.json, 8 score-*.jsonl, 8 variant-*.json) were fetched BYTE-EXACT with curl
  from the signed raw-file URLs the browser collected from each file's own Download button
  (storage.googleapis.com/kaggle-script-versions/378709923/output/exec02/<file>, X-Goog-Expires=3600).
  All 21 returned HTTP 200; byte sizes match Kaggle's Output-tab listing exactly.
- The browser's earlier verbatim transcriptions of the same files were used ONLY as cross-checks.
  Two transcription errors were caught and corrected by the byte-exact fetch — do NOT use the
  transcribed copies for these items:
  1. The round-1 transcription of the 8 variant-*.json files reported NARROWER CI bounds than
     results.json/state.jsonl/step34-manifest.json (e.g. ra-lower kl_ci [1.4333, 1.5063]).
     The downloaded files carry the WIDE bounds, identical to results.json, state.jsonl and
     step34-manifest.json for all 8 cells. There is NO CI discrepancy in the harvested outputs.
  2. The round-1 report claimed score-ra-lower-d2.jsonl is "line-for-line identical" to
     score-ra-lower.jsonl. It is NOT: the downloaded files differ (sha256 eb1a58c4… vs 841b4017…).
     Only the rb-lower pair is identical (see below).
  3. The round-2 transcription of results.json omitted the refcache_s1c section; the downloaded
     results.json contains it, identical to step34-manifest.json's.
- The run log (run-log-transcribed.txt, 7,908 B) is a transcription of the Logs tab (62 lines),
  not a download: the "Download logs" button produced no file.

## Step 3 — calibration: COMPLETE (all four passes, no resume)

Four calibration passes, each 65,536 tokens:

| pass | file | wall_s |
|---|---|---|
| R-B draw 1 | calib-r-b-draw1.pt | 200.2 |
| R-A draw 1 | calib-r-a-draw1.pt | 206.8 |
| R-A draw 2 | calib-r-a-draw2.pt | 205.8 |
| R-B draw 2 | calib-r-b-draw2.pt | 204.0 |

- R-B first-pass time **200.2 s vs the 333.6 s bound: PASS** (133.4 s under; bound is per
  65,536-token pass, test 58 arm (b) / `RB_PASS_BOUND_S = 333.6` in exec_steps3_4.py).
- Log line: `STEP3_DONE` at state t 1796525470.5 (20:51:10 CST); state `STEP3_DONE` record:
  passes 4, ra_achieved_draws ["draw1", "draw2"].
- Plan: PLAN-v11. Draw 1 seed 17, draw 2 seed 43; 128 block indices per draw (all unique;
  draw1 range 2–4746, draw2 range 18–4749; corpus has 4,755 blocks, 2,435,023 train tokens).
  NOTE: the S1C draws are corpus-block indices (0–4754), NOT the S1B manifest's 0–57 indices —
  the two manifests' draws sections are not comparable element-wise.
- Token classes (total 128,064): 0 numbers 1,110; 1 punctuation 2,194;
  2 word-initial 57,197; 3 word-continuation 67,755. Marker U+0120. Identical to S1B.
- Section H consistency check (state `step3-s1b-consistency`, t 1796525470.5, staged against
  the inputs/ copy of the S1B manifest): **ra_achieved_match true, rb_rankings_match true**.
  Independent cross-check against harvest/s1b-v2/step3-manifest.json confirms it:
  - per-budget achieved dicts identical for both draws: lower channels_removed 65,548,
    share 0.188029, target_channels 65,536 (12 over target); upper 87,388, share 0.250679,
    target_channels 87,381 (7 over target).
  - rb_rankings identical for both draws (draw1 `22,23,21,20,24,25,...`,
    draw2 `22,23,21,24,20,25,...`).
  - Shape note: S1C's ra_achieved omits S1B's redundant top-level channels_removed/share/
    target_channels keys per draw (only lower/upper sub-dicts); the values match.
- Step 3 disk check: free 20.93 GB, limit 16.74 GB, projected peak 14.28 GB, branch primary,
  scored/manifest sequences 59/59, pass true.

## Cache verification: PASS

- Rebuilt mean_nll 2.336028 = step0 mean_nll 2.336028, delta 0.0 nats vs 0.01 tolerance;
  dense PPL 10.3401 both; cache wall 100.3 s; 30,149 positions; full-corpus basis; attempts 1.
- Independent check: mean nll_r across the 59 score-file sequences (all 8 cells, identical
  nll_r per sequence) is 2.3360282151, consistent with 2.336028.
- refcache_s1c (results.json + step34): new_tok 30,149, wall 100.3 s, 300.6 tok/s,
  mean_nll 2.336028, dense PPL 10.3401, positions 30,149.

## Step 4 — COMPLETE, all eight cells scored, pass true

`STEP4_DONE` (state t 1796527323.1, 21:22:03 CST): variants_scored 8, variants_not_run 0,
cells_total 8, cache_verify_pass true, pass true. Final printed line: `STEP34_DONE`.
All cells status "scored", attempts 1, strict_load missing 0 / unexpected 0,
scored_positions 30,149, n_seq 59, resamples 1000, seed_ci 23. Peak RSS 13.96–14.14 GB
(vs the 29 GB bound). Peak VRAM on variant scores 12.04–12.44 GB (identity 7.22 GB);
S1B recorded 7.28 GB — the v2 per-position recording path carries more live state,
but nothing in the run flags it and no bound is breached.

| cell | KL [95% CI] | delta-ln-PPL [95% CI] | flip rate [95% CI] | scored |
|---|---|---|---|---|
| ra-lower | 1.4698 [1.4181, 1.5206] | 1.4468 [1.3920, 1.5035] | 0.5301 [0.5179, 0.5425] | 30,149 |
| ra-upper | 1.8719 [1.8242, 1.9215] | 1.8506 [1.7991, 1.9054] | 0.5856 [0.5735, 0.5982] | 30,149 |
| rb-lower | 1.9866 [1.8590, 2.1335] | 1.9853 [1.8615, 2.1309] | 0.5640 [0.5518, 0.5769] | 30,149 |
| rb-upper | 2.9562 [2.8873, 3.0260] | 2.9416 [2.8752, 3.0101] | 0.6727 [0.6649, 0.6800] | 30,149 |
| ra-lower-d2 | 1.4685 [1.4177, 1.5156] | 1.4441 [1.3910, 1.4983] | 0.5294 [0.5175, 0.5418] | 30,149 |
| rb-lower-d2 | 1.9866 [1.8590, 2.1335] | 1.9853 [1.8615, 2.1309] | 0.5640 [0.5518, 0.5769] | 30,149 |
| identity | 0.0000003415 | -0.0000005577 | 0.0000 (0 flips) | 30,149 |
| noise | 0.0284 [0.0269, 0.0300] | 0.0254 [0.0219, 0.0289] | 0.0793 [0.0756, 0.0830] | 30,149 |

Notes:
- **Largest deviation vs the S1B record: 0.0.** All six variants' KL, flip rate and
  delta-ln-PPL are EXACTLY equal to harvest/s1b-v2/results.json (all 16 digits), as are
  all six CIs. The expected small bf16-nondeterminism deviations did not occur: the
  scoring is bit-reproducible across the S1B and S1C runs on this stack.
- rb-lower-d2 is identical to rb-lower in every value (same KL, delta-ln-PPL, flip, CIs,
  blocks, spot-check) and byte-identical in both its perpos file and its score file
  (sha256 below): the draw-2 R-B ranking selects the same six-block set, so the
  pruned model is the same. Its score file is identical to rb-lower's; ra-lower-d2's
  score file is NOT identical to ra-lower's (draw-2 calibration genuinely differs).
- Score walls: ra-lower 101.1 s, ra-upper 93.5 s, rb-lower 86.9 s, rb-upper 81.0 s,
  ra-lower-d2 89.3 s, rb-lower-d2 86.9 s, identity 104.1 s, noise 104.8 s.
  Prune times: R-A 26.0–32.5 s, R-B 1.5 s. Instantiate 118.0–128.3 s.
- R-B spot-checks pass (lower: pruned 20, dense 26, 9 tensors; upper: pruned 18,
  dense 19, 9 tensors; same for the d2 lower cell).
- CIs are the per-sequence bootstrap (seed 23, 1,000 resamples, 59 sequences).
  Independently reproduced from the perpos files to 6 decimals for all six variants;
  variant-*.json, results.json, state.jsonl and step34-manifest.json all agree.
- No failure lines anywhere: the log contains no FAIL, Error, or Traceback lines.
  Warnings only: M2M step4/step5 "not present / skipping" (missing_step4_skipped,
  missing_step5_skipped, pass=True — the M2M wrapper's steps, not the exec steps);
  Qwen2 layer-23 weights newly initialized rather than loaded from the checkpoint;
  HF_TOKEN unset (anonymous HF access); mistune/nbconvert SyntaxWarnings.
  None of these stopped the run.

## Controls

- identity: KL mean 3.415357083241101e-07 (the fp16 floor at full size), flip count 0
  (flip rate 0.0, CI [0.0, 0.0]), delta-ln-PPL -5.577360956128e-07. Score-file
  kl_mean values are ~±1e-05 per sequence (fp16 rounding noise, both signs), flips 0
  on all 59 sequences. PASS as the floor control.
- noise (dose 0.01, seed 99, Step 2's construction replicated exactly): KL 0.028408526856292953,
  flip rate 0.07927294437626456 (2,390 flips of 30,149), delta-ln-PPL 0.025419193538465973.

## Per-position files (record v2, 26 bytes/record)

Layout (analysis_v2.py DT): kl float32, dnll float32, flip uint8, cls uint8, mref float32,
mvar float32, stok int32, slr float32; sequence-major in 511-position blocks.
All 8 files: 783,874 bytes = 30,149 records x 26 bytes. Parsed with numpy only; never
loaded as code. Class counts identical across all 8 files (same scored positions):
[1567, 4181, 22025, 2376] for classes 0–3; sampled-token ids range 0–128,001.

Independent perpos verification (per-file mean KL / mean dnll / flip count vs the
variant file's score; differences are float32 rounding only):

| cell | perpos KL vs variant | perpos dnll vs variant | flips (perpos = score file) |
|---|---|---|---|
| ra-lower | 1.4697985286 vs 1.4697985226 (+6.0e-09) | 1.4467930980 vs 1.4467931056 (-7.6e-09) | 15,981 |
| ra-upper | 1.8718625213 vs 1.8718625199 (+1.4e-09) | 1.8505635832 vs 1.8505635830 (+2.3e-10) | 17,654 |
| rb-lower | 1.9866186160 vs 1.9866186281 (-1.2e-08) | 1.9853245787 vs 1.9853245639 (+1.5e-08) | 17,003 |
| rb-upper | 2.9561693506 vs 2.9561693534 (-2.8e-09) | 2.9416131697 vs 2.9416131797 (-1.0e-08) | 20,282 |
| ra-lower-d2 | 1.4684583542 vs 1.4684583513 (+2.9e-09) | 1.4440709729 vs 1.4440709617 (+1.1e-08) | 15,961 |
| rb-lower-d2 | 1.9866186160 vs 1.9866186281 (-1.2e-08) | 1.9853245787 vs 1.9853245639 (+1.5e-08) | 17,003 |
| identity | 0.0000003415 vs 0.0000003415 (-1.1e-13) | -0.0000005580 vs -0.0000005577 (-2.6e-10) | 0 |
| noise | 0.0284085269 vs 0.0284085269 (+4.0e-11) | 0.0254191863 vs 0.0254191935 (-7.3e-09) | 2,390 |

Score-file cross-check (per-sequence kl_sum / flips / (nll_v-nll_r)*ntok vs perpos
per-sequence sums): max |kl_sum| difference 8.0e-05, max |dnll| difference 1.8e-04
(float32 rounding); flips exact for all 8 cells; nll_r identical across all 8 cells
for every sequence (same reference cache).

Perpos sha256:
- perpos-identity.bin 1d628d1dd52c7f7f97897552e1744fbfd7f393676d8486e8b6e4b318f1fd3a70
- perpos-noise.bin be67a73cb6652ce44b481d4ca5cd2a25c3dfd3ec93c2c9170ddb17a9e81c9669
- perpos-ra-lower.bin 1a38d486c7933978f31570de1383aa0ce553f987b019ad7ea2bdc8ee899c3ad8
- perpos-ra-lower-d2.bin d7bcbdd282d0f918c45e8e49c192bc6a7b44e17c73c00e6884399b4744a58d21
- perpos-ra-upper.bin 4d1e8a3b7f5fccbc93c818bb8e8beb794e0a70407de421bd1a5b49da571fe90c
- perpos-rb-lower.bin ed76809e7f9ef99fa3b57d6cf886f322e72c84e95fe46a60419f59cd6eb4b87d
- perpos-rb-lower-d2.bin ed76809e7f9ef99fa3b57d6cf886f322e72c84e95fe46a60419f59cd6eb4b87d (identical to rb-lower)
- perpos-rb-upper.bin c80b3ec4fadfb2a473799d0c1859750d5c135cd28e42f40824d871546c065833

## Harvested files in this directory (29 files)

| file | bytes | sha256 (first 16) | provenance |
|---|---|---|---|
| `results.json` | 13,360 | 14cc935a441edf83… | curl, signed raw-file URL, HTTP 200 |
| `state.jsonl` (34 lines) | 8,209 | 335b0586c06b8333… | curl, signed raw-file URL, HTTP 200 |
| `step3-manifest.json` | 3,828 | fbe3679a3d8afcac… | curl, signed raw-file URL, HTTP 200 |
| `step34-manifest.json` | 14,064 | 86db619d198ee838… | curl, signed raw-file URL, HTTP 200 |
| `token-classes.json` | 201 | e9ace2f86affd14f… | curl, signed raw-file URL, HTTP 200 |
| `variant-identity.json` | 926 | 1ee316e618d3589b… | curl, signed raw-file URL, HTTP 200 |
| `variant-noise.json` | 1,010 | bf2656ef06ffc567… | curl, signed raw-file URL, HTTP 200 |
| `variant-ra-lower.json` | 1,175 | cc2e35784571d08f… | curl, signed raw-file URL, HTTP 200 |
| `variant-ra-lower-d2.json` | 1,183 | 86a0adc1a0314d46… | curl, signed raw-file URL, HTTP 200 |
| `variant-ra-upper.json` | 1,169 | 3b53cbf2b3b2aa28… | curl, signed raw-file URL, HTTP 200 |
| `variant-rb-lower.json` | 1,288 | 7db5a908409f0a68… | curl, signed raw-file URL, HTTP 200 |
| `variant-rb-lower-d2.json` | 1,297 | d2a7290ab5d651df… | curl, signed raw-file URL, HTTP 200 |
| `variant-rb-upper.json` | 1,294 | f43d5c6c8fe01b26… | curl, signed raw-file URL, HTTP 200 |
| `score-identity.jsonl` (59 lines) | 9,521 | 1ea86b42d8f96a99… | curl, signed raw-file URL, HTTP 200 |
| `score-noise.jsonl` (59 lines) | 9,258 | 3272194285caccb1… | curl, signed raw-file URL, HTTP 200 |
| `score-ra-lower.jsonl` (59 lines) | 9,157 | 841b401742f401e5… | curl, signed raw-file URL, HTTP 200 |
| `score-ra-lower-d2.jsonl` (59 lines) | 9,170 | eb1a58c4bd88cfc4… | curl, signed raw-file URL, HTTP 200 |
| `score-ra-upper.jsonl` (59 lines) | 9,161 | 98764a1861eb9bd5… | curl, signed raw-file URL, HTTP 200 |
| `score-rb-lower.jsonl` (59 lines) | 9,160 | 927dec6cc9d0d8d7… | curl, signed raw-file URL, HTTP 200 |
| `score-rb-lower-d2.jsonl` (59 lines) | 9,160 | 927dec6cc9d0d8d7… | curl, signed raw-file URL, HTTP 200 (identical to rb-lower) |
| `score-rb-upper.jsonl` (59 lines) | 9,194 | c6f3c240d3a43eb9… | curl, signed raw-file URL, HTTP 200 |
| `perpos-*.bin` (8 files) | 783,874 each | see list above | browser download, Output tab |
| `run-log-transcribed.txt` (62 lines) | 7,908 | 9977ff528bb0a26d… | transcribed from Logs tab |

All JSON files validate by JSON parse; every .jsonl line validates; state.jsonl has 34
lines; every score file has 59 records (seq 0–58, ntok 511). results.json ==
step34-manifest.json["results"] exactly (all 7 keys, including refcache_s1c).
Signed URLs were used transiently for the fetch and are not stored here (1-hour expiry).

## Output-tab inventory (all 96 files, 7.75 GB)

exec02/ (25 files): calib-r-a-draw1.pt 6.02 MB; calib-r-a-draw2.pt 6.02 MB;
calib-r-b-draw1.pt 1.65 kB; calib-r-b-draw2.pt 1.65 kB; results.json 13.36 kB;
score-*.jsonl (8 files) 9.16–9.52 kB each; state.jsonl 8.21 kB;
step3-manifest.json 3.83 kB; step34-manifest.json 14.06 kB; token-classes.json 201 B;
variant-*.json (8 files) 926 B–1.3 kB each.
exec02/inputs/ (4 files): norms3b.pt 6.02 MB; step0-manifest.json 3.24 kB;
step1-provenance-table.json 5.04 kB; step3-manifest-s1b.json 2.13 kB.
exec02/perpos/ (8 files, 783.87 kB each — downloaded, see above).
exec02/refcache/ (59 files, s1c-seq0.pt through s1c-seq58.pt, 131.08 MB each;
59 × 131.08 MB = 7.73 GB, essentially the whole 7.75 GB output). NOT downloaded.
Total 25 + 4 + 8 + 59 = 96 files, matching the sidebar count.
`__results__.html` (1,361,018 bytes per the log line) is NOT among the 96 output files
and was not downloaded: the UI offers no separate link for it.

NOT harvested, by scope: the 59 refcache .pt files, the 4 calib .pt files, the 3 input
files (already held locally as the run's inputs), and __results__.html.

## Open items / discrepancies (all recorded, none blocking)

1. Log-clock discrepancy (unresolved, not blocking): the Logs tab [TRAIN] timestamps read
   19:05:29–19:52:08 UTC Dec 5 (13:05–13:52 CST), while state.jsonl's epoch times place
   the same run 20:36:29–21:22:03 CST (02:36:29–03:22:03 UTC Dec 6) — a ~7.5 h offset,
   with durations agreeing (2,782.6 s log vs 2,734 s state span + nbconvert).
   The state.jsonl times are consistent with the external checks (Queued at 20:30,
   Complete at 22:57), so the run is placed 20:36–21:22 CST and the log's absolute
   timestamps are treated as a stale/wrong clock. The first status report's "finished
   around 18:58 CST" (launch + runtime) was wrong for the same reason; the run in fact
   finished 21:22:03 CST.
2. The S1C run's variant-score peak VRAM (12.04–12.44 GB) is higher than S1B's 7.28 GB;
   no bound is breached (peak RSS 13.96–14.14 GB vs the 29 GB bound) and no check flags
   it. Noted, not investigated.
3. Transcription corrections applied (see Method note): variant-file CIs, the
   score-ra-lower-d2 identity claim, and the missing refcache_s1c section in the
   results.json transcription. All corrected against the byte-exact downloads; the
   transcriptions themselves are not retained as harvest files.
