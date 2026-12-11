#!/usr/bin/env python3
"""EXECUTION — EMC² Candidate 2, PLAN-v11 as amended by PLAN-v12
(Route A rebuild addendum, filed 2026-12-05 under the Step 7
adjudication). Session S1C: Steps 3–4 rerun (calibration regenerated
+ fused measurement campaign) with per-position record v2 and
full-position controls, continuing the harness family of
kaggle-pilot/execution/exec_steps0_2.py (Steps 0–2) and
exec_steps3_4.py (session S1B, the file this one derives from).

Derived from plan/PLAN-v11.md §1 (grid, budgets, seeds), §2 (definitions
the campaign outputs feed), §5 Step 3 and Step 4, and §6 (prices), as
amended by plan/PLAN-v12.md (record v2, full-position controls, the
sampled reference token). The pilot's measured rates are the ONLY
rates any bound below derives from (test 58 arm (b)): R-B calibration
bound 333.6 s per 65,536-token pass; prune-construction bound 31.9 s;
peak-RSS bound 29 GB.

IMPLEMENTATION NOTES added by PLAN-v12 (binding on this execution):
  IN-11 — record v2 is 26 bytes per position (struct <ffBBffif): KL
    float32, change in NLL float32, flip uint8, token-class uint8,
    reference margin float32, variant margin float32, sampled
    reference token int32, sampled-token log-ratio float32. The
    log-ratio rides with the sampled token because neither
    distribution is retained at analysis time; the token alone
    cannot be re-scored (PLAN-v12 §A, IN-11).
  IN-12 — margins are log-probability margins: top-1 minus top-2
    log-probability of the respective distribution at the position;
    the reference margin is computed from the fp16-cached reference
    log-probs floated to float32, the variant margin from the
    float32 log-softmax (PLAN-v12 §A).
  IN-13 — the sampled reference token is drawn by the Gumbel-max
    rule from the cached reference log-probs, from a torch.Generator
    on the scoring device seeded SAMPLE_SEED_BASE + (sequence index),
    advanced chunk-sequentially in score_variant's fixed 128-position
    chunks, so the draw is exactly reproducible from the seed rule
    (PLAN-v12 §B). No extra forward pass.
  IN-14 — the full-position controls (PLAN-v12 §C) run after the six
    variants, in the adjudication's WO-3 order: identity (the dense
    reference scored against its own cache), then noise (Step 2's
    construction replicated exactly from exec_steps0_2.py: fresh
    dense copy, torch.Generator seeded 99 on CPU, per layer the
    first max(1, int(8192 x 0.01)) channels of a CPU randperm zeroed
    in gate/up rows and down columns; dose 0.01, the dose Step 2's
    escalation selected). Both controls emit record v2 files, score
    files, and manifests in the campaign's forms, under the tags
    identity and noise.

IMPLEMENTATION NOTES binding on this execution (carried from the plan
cycle; IN-1..IN-5 as in exec_steps0_2.py, plus):
  IN-6 — §1 fixes the calibration set as "128 sequences × 512 tokens,
    seed 17" and §3 F-4 names the second draw "seed 43, same size and
    source", but neither prints the sampling mechanics. This script's
    reading: the train split's text is concatenated and tokenized once
    (the harness's get_texts construction), chunked into ALL complete
    non-overlapping 512-token blocks, and a draw is 128 blocks chosen
    without replacement by numpy Generator (PCG64) at the draw's seed,
    taken in drawn order. The drawn block indices are filed in
    step3-manifest.json so either draw is exactly reproducible. Draw 1
    is seed 17, draw 2 is seed 43, for both recipes.
  IN-7 — Step 3's tripwire times the FIRST R-B pass "before the
    remaining passes run", so the pass order in this script is R-B
    draw 1 first (the tripwire gates all remaining calibration spend),
    then R-A draw 1, R-A draw 2, R-B draw 2.
  IN-8 — Step 4's per-variant "reload dense from the local snapshot
    (≈ 2.8 s)" is realized in the Step 2 loop pilot's proven form: one
    dense model stays resident for the session and each variant is
    built from a fresh CPU copy of its state dict (the dense model is
    never mutated), then instantiated with strict=True. The priced
    reload is an upper bound on this copy; no variant is ever written
    to disk.
  IN-9 — a failed strict-load assertion during a variant build is
    routed like a failed spot-check (one rebuild from that variant's
    own draw file; a second failure is a Step 4 construction failure
    under kill line K1), by analogy with §5 Step 4's spot-check route.
    A first failed spot-check files its P-7 record and the prescribed
    rebuild runs in-session; the run exits only on the second failure
    (K1), because the plan's rebuild is the continuation the P-7 stop
    prescribes before any further variant is scored.
  IN-10 — the scored-corpus size is inherited from the staged Step 0
    manifest (30,149 positions = 59 sequences on the primary branch;
    16,352 = 32 on the C-5 floor branch Step 0 itself took), because
    Step 4's cache verification compares against that manifest's value
    on the same corpus. Step 3's disk check is computed and recorded
    against the fused order's peak for the inherited branch (14.28 GB
    primary / 10.74 GB floor); if the primary peak no longer fits 80%
    of the measured free disk but the floor peak does, the campaign
    drops to the floor locally (branch recorded in every variant
    manifest) and the cache verification falls back to the manifest's
    first-8-sequences mean NLL (check (i-b') value, same positions in
    both branches). If neither peak fits, kill line K1.

SESSION. S1C is a Kaggle notebook session (Save & Run All): SESSION=s1c
runs Step 3 (regenerated; PLAN-v12 §H registers the consistency check
against the S1B manifests) then Step 4 in one session, per §6's fused
pricing. Outputs land in the same WORK layout (/kaggle/working/exec02);
resume is per-file: a calibration pass whose statistics file exists is
skipped, the ref-cache build skips sequences whose cache files exist,
scoring skips sequences already in the cell's score file, and a cell
whose manifest + per-position file + score file are complete is
skipped whole.

INPUTS — attached to the notebook (Kaggle dataset upload) under
/kaggle/working/exec02/inputs/ before Save & Run All; this script never
fetches them from the VM:
  - step0-manifest.json (Step 0's filed manifest; workspace copy:
    kaggle-pilot/execution/harvest/s0/step0-manifest.json). REQUIRED:
    Step 4's cache verification reads the Step 0 dense mean NLL /
    perplexity and the scored-position count from it. Without it the
    script writes a BLOCKED record and stops (exit 4).
  - step1-provenance-table.json (Step 1's filed table; workspace copy:
    kaggle-pilot/execution/step1-provenance-table.json). Read and
    recorded (recipe decisions carried into the variant manifests);
    its absence is recorded, not blocking — Step 2 already consumed it.
  - norms3b.pt (the pilot's filed calibration statistics, 6,017,335 B,
    sha256 e47e87d729263633b3c89d151d56a0a03b1662e09d38543688f43e54d6a33ecc;
    workspace copy: kaggle-pilot/harvest/pilot3b/norms3b.pt). Read as
    the format reference for Step 3's R-A statistics files (same dict
    format: {(layer, projection): per-channel mean |activation|});
    its absence is recorded, not blocking.

OUTPUTS — /kaggle/working/exec02/: state.jsonl (one fsynced record per
phase), results.json, step3-manifest.json, step34-manifest.json,
calib-r-a-draw1.pt, calib-r-a-draw2.pt, calib-r-b-draw1.pt,
calib-r-b-draw2.pt, refcache/s1c-seq*.pt, token-classes.json,
score-<cell>.jsonl, perpos/perpos-<cell>.bin (26 bytes per record,
record v2 per IN-11), variant-<cell>.json.
Cells: ra-lower, ra-upper, rb-lower, rb-upper (draw 1),
ra-lower-d2, rb-lower-d2 (sensitivity, draw 2, seed 43), and the
full-position controls identity and noise (PLAN-v12 §C). Harvest all
of it before the next session starts.

Run as a Kaggle notebook: upload s1c_kaggle.ipynb and Save & Run All.
Accelerator: GPU T4 x2 (this script uses ONE T4). Internet: ON (model
and dataset download). Account: kaggle-account-email.
"""
import json, os, resource, sys, time

SESSION = os.environ.get("SESSION", "s1c").strip().lower()
WORK = "/kaggle/working/exec02" if os.path.isdir("/kaggle/working") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
INPUTS = os.path.join(WORK, "inputs")
os.makedirs(os.path.join(WORK, "refcache"), exist_ok=True)
os.makedirs(os.path.join(WORK, "perpos"), exist_ok=True)
os.makedirs(INPUTS, exist_ok=True)
STATE = os.path.join(WORK, "state.jsonl")
RESULTS = os.path.join(WORK, "results.json")

# Bound dependency table, plan §1 (pilot-measured values; re-verified by probe).
BOUND = {"python": "3.13.16", "torch": "2.11.0+cu130", "transformers": "5.20.2",
         "datasets": "4.8.5", "safetensors": "0.8.0", "numpy": "2.1.3"}
MODEL_ID = "unsloth/Llama-3.2-3B"          # pilot-proven fetch route
DEVICE = "cuda"

# Grid and bounds (plan §1, §5 Steps 3–4, §6). Budgets are counted units:
# R-A channels of 9,216 params each on the 229,376-channel base; R-B whole
# blocks. Draw 1 is seed 17, draw 2 is seed 43 (§1, §3 F-4).
TOTAL_CHANNELS = 28 * 8192                 # 229,376
CHANNEL_PARAMS = 9216                      # gate 3,072 + up 3,072 + down 3,072
RA_TARGETS = {"lower": 65536, "upper": 87381}
RB_TARGETS = {"lower": 6, "upper": 8}
DRAW_SEEDS = {1: 17, 2: 43}
CAL_SEQS, CAL_LEN = 128, 512               # frozen calibration set (§1)
RB_PASS_BOUND_S = 333.6                    # §6 R-B calibration bound per pass
RB_PRUNE_BOUND_S = 31.9                    # §6 prune-construction bound
RSS_BOUND_GB = 29.0                        # §5 Steps 3–4 memory bound
CACHE_TOL_NATS = 0.01                      # §5 Step 4 cache agreement (IN-3)
BOOT_SEED, BOOT_RESAMPLES = 23, 1000       # §2 bootstrap protocol
REC2_SIZE = 26                             # record v2 bytes (IN-11)
REC2_FMT = "<ffBBffif"                     # record v2 layout (IN-11)
SAMPLE_SEED_BASE = 777000                  # sampled-token seed (IN-13)
NOISE_DOSE, NOISE_SEED = 0.01, 99          # Step 2's control (IN-14)

def rss_gb():
    """Return the process peak resident set size, ru_maxrss divided by 1e6."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6

def state(phase, **kw):
    """Append a JSON record containing phase, the current time rounded to one decimal, and any keyword fields to the STATE file, flushing and fsyncing it. Also print the record prefixed with STATE and return None."""
    rec = {"phase": phase, "t": round(time.time(), 1), **kw}
    with open(STATE, "a") as fh:
        fh.write(json.dumps(rec) + "\n"); fh.flush(); os.fsync(fh.fileno())
    print("STATE", json.dumps(rec))

def dump_fsynced(obj, path):
    """Write obj to path as JSON with one-space indentation, then flush and fsync the file before returning None."""
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1); fh.flush(); os.fsync(fh.fileno())

def probe():
    """Collect the Python version and platform, GPU name and total memory from nvidia-smi, versions or missing-package errors for torch, transformers, datasets, safetensors, and numpy, free disk space, and total RAM from /proc/meminfo where available. Log the resulting dictionary through state as the probe phase and return it."""
    import platform, subprocess
    info = {"python": sys.version.split()[0], "platform": platform.platform()}
    try:
        info["nvidia_smi"] = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total",
                                             "--format=csv,noheader"],
                                            capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:
        info["nvidia_smi"] = f"ERR {e}"
    for pkg in ("torch", "transformers", "datasets", "safetensors", "numpy"):
        try:
            m = __import__(pkg)
            info[pkg] = getattr(m, "__version__", "unknown")
        except Exception as e:
            info[pkg] = f"MISSING {e}"
    import shutil
    du = shutil.disk_usage("/kaggle/working") if os.path.isdir("/kaggle/working") else shutil.disk_usage(WORK)
    info["disk_free_gb"] = round(du.free / 1e9, 1)
    # Host RAM total (Step 0 smoke needs probed RAM total >= 16 GB).
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    info["ram_total_gb"] = round(int(line.split()[1]) / 1e6, 1)
                    break
    except Exception as e:
        info["ram_total_gb"] = f"ERR {e}"
    state("probe", **info)
    return info

def check_bound_versions(info):
    """Compare the probe against the bound table (plan §1, arm (k)).
    A mismatch is a bound-dependency change: record it and STOP before any
    download. It is a plan-amendment matter, never a silent proceed."""
    mism = {}
    for k, want in BOUND.items():
        got = str(info.get(k, "MISSING"))
        if got != want:
            mism[k] = {"bound": want, "measured": got}
    if mism:
        state("BOUND-MISMATCH", mismatches=mism)
        print("BOUND-MISMATCH: installed versions differ from the §1 bound table:")
        print(json.dumps(mism, indent=1))
        print("STOP: bound-dependency change under arm (k); needs the parent's adjudication.")
        sys.exit(2)
    state("bound-versions-match", **{k: info[k] for k in BOUND})
    return True

def token_classes(tok):
    """Token-class assignment table (§2): precedence numbers, punctuation,
    word-initial, word-continuation. A leading space marker is stripped before
    class matching for numbers AND punctuation alike. Assigned from the
    tokenizer's vocabulary file alone."""
    import re, unicodedata
    vocab = tok.get_vocab()
    # The space marker as printed in the vocabulary file (Llama-3 BPE: U+0120).
    marker = "Ġ" if "Ġ" in "".join(vocab.keys()) else " "
    table = {}
    for token_str, tid in vocab.items():
        s = token_str
        stripped = s[1:] if s.startswith(marker) else s
        if re.fullmatch(r"[0-9][0-9,\.]*", stripped):
            cls = 0  # numbers
        elif stripped and all(unicodedata.category(ch).startswith("P") for ch in stripped):
            cls = 1  # punctuation
        elif s.startswith(marker):
            cls = 2  # word-initial
        else:
            cls = 3  # word-continuation
        table[tid] = cls
    return table, marker

# ================= pure helpers (unit-tested off-host) ===================
def ra_keep_per_layer(inter, keep_frac):
    """Channels kept per layer at a keep fraction — the exact arithmetic
    prune_wanda_from_norms applies (int(round(inter * keep_frac)))."""
    return int(round(inter * keep_frac))

def ra_total_removed(inter, n_layers, keep_frac):
    """Total channels removed across all layers at a keep fraction."""
    return n_layers * (inter - ra_keep_per_layer(inter, keep_frac))

def share_of_total(count, per_unit_params, total_params):
    """A removal count's share of total parameters (§1's common base)."""
    return count * per_unit_params / total_params

def remap_block_state_dict(sd, blocks_to_remove, n_layers=28):
    """Step 2's R-B remapping procedure (§5 Step 2, steps (2)–(3)), pure
    over state-dict keys: build the survivor list in original order,
    renumber 0..(n_layers-N-1), and remap every model.layers.{i}.* key to
    its survivor's new index, leaving all other keys unchanged. Values are
    carried by reference. Returns (new_sd, survivors, new_index)."""
    removed = set(blocks_to_remove)
    survivors = [i for i in range(n_layers) if i not in removed]
    new_index = {old: new for new, old in enumerate(survivors)}
    new_sd = {}
    for k, v in sd.items():
        if k.startswith("model.layers."):
            li = int(k.split(".")[2])
            if li in new_index:
                new_sd[k.replace(f"model.layers.{li}.",
                                 f"model.layers.{new_index[li]}.")] = v
        else:
            new_sd[k] = v
    return new_sd, survivors, new_index

def first_renumbered(survivors):
    """The first renumbered survivor (§5 Step 4 spot-check): the
    lowest-index survivor whose new index differs from its dense index.
    Returns (new_index, dense_index), or None if no layer moved."""
    for new, old in enumerate(survivors):
        if new != old:
            return new, old
    return None

def perpos_records(nbytes):
    """Per-position record count from a perpos file's size (26 B/record,
    record v2, IN-11)."""
    return nbytes // REC2_SIZE

def bootstrap_cis(records, seed=BOOT_SEED, resamples=BOOT_RESAMPLES):
    """Bootstrap 95% CIs over sequences (§2 protocol): numpy Generator
    (PCG64) at the given seed; resample indices drawn as
    rng.integers(0, n_seq, size=(resamples, n_seq)); all means accumulated
    in float64. `records` are per-sequence dicts with kl_sum, flips,
    nll_r, nll_v, ntok (the score-<cell>.jsonl form). Returns the pooled
    point estimates and percentile CI bounds for KL, flip rate, Δln PPL."""
    import numpy as np
    kl = np.array([r["kl_sum"] for r in records], dtype=np.float64)
    fl = np.array([r["flips"] for r in records], dtype=np.float64)
    dn = np.array([(r["nll_v"] - r["nll_r"]) * r["ntok"] for r in records],
                  dtype=np.float64)
    nt = np.array([r["ntok"] for r in records], dtype=np.float64)
    n = len(records)
    tot = nt.sum()
    point = {"kl": float(kl.sum() / tot), "flip_rate": float(fl.sum() / tot),
             "dlnppl": float(dn.sum() / tot)}
    rng = np.random.Generator(np.random.PCG64(seed))
    idx = rng.integers(0, n, size=(resamples, n))
    ntok_b = nt[idx].sum(axis=1)
    out = dict(point)
    for name, arr in (("kl", kl), ("flip_rate", fl), ("dlnppl", dn)):
        vals = arr[idx].sum(axis=1) / ntok_b
        lo, hi = np.percentile(vals, [2.5, 97.5])
        out[name + "_ci"] = [float(lo), float(hi)]
    out["n_seq"] = n
    out["resamples"] = resamples
    out["seed"] = seed
    return out

# ================= STEPS 3–4 ============================================
def steps3_4(probe_info):
    """Run the Step 3 calibration and Step 4 fused scoring campaign: load the staged manifests and dense model, build the reference cache, and score the six variants plus the identity and noise controls, writing state, score, per-position, variant-manifest, Step 3 manifest, Step 3-4 manifest, and results files under WORK. Enforce the coded disk, timing, memory, cache, construction, and per-position checks, skipping already-complete variants and controls and exiting nonzero on blocked or failed checks, with the model snapshot deleted near the end. The probe_info argument is accepted but not used in the body, and the function returns None on success."""
    import struct
    import numpy as np
    import torch
    import torch.nn.functional as F
    from transformers import AutoTokenizer, AutoModelForCausalLM

    torch.backends.cuda.matmul.allow_tf32 = True
    results = {}

    def vram_gb():
        """Return peak CUDA memory allocated, divided by 1e9 and rounded to two decimals."""
        return round(torch.cuda.max_memory_allocated() / 1e9, 2)

    # ---- inputs ---------------------------------------------------------
    # Step 0 manifest: REQUIRED (Step 4's cache verification reads it).
    s0m_path = os.path.join(INPUTS, "step0-manifest.json")
    if not os.path.exists(s0m_path):
        state("step0-manifest-absent",
              note="step0-manifest.json not attached: Step 4's cache "
                   "verification has no Step 0 value to compare against. "
                   "BLOCKED — never a silent skip.")
        print("BLOCKED: attach step0-manifest.json (Step 0's filed manifest) "
              "as an input before launching S1B.")
        sys.exit(4)
    s0m = json.load(open(s0m_path))
    s0_step0 = s0m.get("results", {}).get("step0", {})
    s0_mean_nll = s0_step0.get("mean_nll")
    s0_dense_ppl = s0_step0.get("dense_ppl")
    s0_positions = s0_step0.get("scored_positions")
    s0_first8_nll = s0m.get("results", {}).get("check_i_b_prime", {}).get("mean_nll")
    manifest_seqs = {30149: 59, 16352: 32}.get(s0_positions)
    if s0_mean_nll is None or manifest_seqs is None:
        state("step0-manifest-incomplete", mean_nll=s0_mean_nll,
              scored_positions=s0_positions,
              note="The staged Step 0 manifest lacks the full-corpus mean NLL "
                   "or a recognized scored-position count. BLOCKED.")
        print("BLOCKED: the staged step0-manifest.json is incomplete.")
        sys.exit(4)
    state("step0-manifest-loaded", mean_nll=s0_mean_nll, dense_ppl=s0_dense_ppl,
          scored_positions=s0_positions, sequences=manifest_seqs,
          first8_mean_nll=s0_first8_nll)

    # Step 1 provenance table: read and recorded; absence is not blocking.
    step1_path = os.path.join(INPUTS, "step1-provenance-table.json")
    step1 = None
    if os.path.exists(step1_path):
        step1 = json.load(open(step1_path))
        state("step1-table-loaded", path=step1_path,
              decisions={r: row.get("decision")
                         for r, row in step1.get("recipes", {}).items()})
    else:
        state("step1-table-absent",
              note="Recorded, not blocking: Step 2 already consumed the table; "
                   "the variant manifests carry null provenance decisions.")

    # norms3b.pt: the R-A statistics format reference; recorded either way.
    norms_ref_path = os.path.join(INPUTS, "norms3b.pt")
    if os.path.exists(norms_ref_path):
        ref_norms = torch.load(norms_ref_path, map_location="cpu")
        fmt_ok = all((li, name) in ref_norms
                     for li in range(28) for name in ("gate", "down"))
        state("norms-reference-loaded", path=norms_ref_path,
              keys=len(ref_norms), format_ok=fmt_ok)
        del ref_norms
    else:
        state("norms-reference-absent",
              note="Recorded, not blocking: Step 3 files its own statistics "
                   "in the same format by construction.")

    # ---- load the dense model (resident for the whole session, IN-8) ----
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    from huggingface_hub import snapshot_download
    snapshot_path = snapshot_download(repo_id=MODEL_ID)
    t0 = time.time()
    model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.bfloat16,
                                                 low_cpu_mem_usage=True).to(DEVICE)
    model.eval()
    load_s = round(time.time() - t0, 1)
    nparams = sum(p.numel() for p in model.parameters())
    cfg = model.config
    inter = cfg.intermediate_size  # 8192
    n_layers = cfg.num_hidden_layers  # 28
    results["load"] = {"wall_s": load_s, "params": nparams,
                       "snapshot": snapshot_path,
                       "peak_vram_gb": vram_gb(), "peak_rss_gb": round(rss_gb(), 2)}
    state("load", **results["load"])

    # --- token-class table (Step 4's per-position emission needs it) -----
    cls_table, marker = token_classes(tok)
    cls_counts = {c: sum(1 for v in cls_table.values() if v == c) for c in range(4)}
    dump_fsynced({"marker": marker, "counts": cls_counts,
                  "classes": {0: "numbers", 1: "punctuation",
                              2: "word-initial", 3: "word-continuation"}},
                 os.path.join(WORK, "token-classes.json"))
    state("token-classes", **{str(k): v for k, v in cls_counts.items()}, marker=marker)

    # --- corpus builders --------------------------------------------------
    def get_texts(split, n, length):
        """Load the named wikitext-2-raw-v1 split, join its non-blank texts, and tokenize the result with the enclosing tokenizer. Return n consecutive length-token blocks as batch-dimension tensors on DEVICE."""
        from datasets import load_dataset
        ds = load_dataset("Salesforce/wikitext", "wikitext-2-raw-v1", split=split)
        text = "\n\n".join(t for t in ds["text"] if t.strip())
        ids = tok(text, return_tensors="pt")["input_ids"][0]
        return [ids[i * length:(i + 1) * length].unsqueeze(0).to(DEVICE) for i in range(n)]

    def get_all_blocks(split, length):
        """All complete non-overlapping length-token blocks of the split's
        concatenated text, as CPU tensors (IN-6's draw base)."""
        from datasets import load_dataset
        ds = load_dataset("Salesforce/wikitext", "wikitext-2-raw-v1", split=split)
        text = "\n\n".join(t for t in ds["text"] if t.strip())
        ids = tok(text, return_tensors="pt")["input_ids"][0]
        n_blocks = int(ids.numel()) // length
        return [ids[i * length:(i + 1) * length] for i in range(n_blocks)], int(ids.numel())

    # ================= STEP 3 — calibration ==============================
    # Disk check, computed and recorded (§5 Step 3 check): the fused
    # order's projected peak store against 80% of the measured free disk
    # (IN-10 carries the branch logic).
    import shutil
    du = shutil.disk_usage("/kaggle/working") if os.path.isdir("/kaggle/working") else shutil.disk_usage(WORK)
    free_gb = round(du.free / 1e9, 2)
    limit_gb = round(0.8 * free_gb, 2)
    if manifest_seqs == 59 and 14.28 <= 0.8 * free_gb:
        disk_branch, projected_peak = "primary", 14.28
    elif 10.74 <= 0.8 * free_gb:
        disk_branch = "c5-floor" if manifest_seqs == 32 else "c5-floor-local"
        projected_peak = 10.74
    else:
        disk_rec = {"free_gb": free_gb, "limit_80pct_gb": limit_gb,
                    "projected_peak_gb": 14.28, "floor_peak_gb": 10.74,
                    "branch": "k1", "pass": False}
        results["step3_disk"] = disk_rec
        state("step3-disk-k1", **disk_rec,
              note="Neither the primary peak (14.28 GB) nor the C-5 floor peak "
                   "(10.74 GB) fits 80% of free disk: kill line K1.")
        dump_fsynced({"plan": "PLAN-v11", "results": results},
                     os.path.join(WORK, "step34-manifest.json"))
        with open(RESULTS, "w") as fh:
            json.dump(results, fh, indent=1)
        print("STEP 3 DISK K1: neither peak fits. Stop.")
        sys.exit(3)
    n_score_seqs = 59 if disk_branch == "primary" else 32
    disk_rec = {"free_gb": free_gb, "limit_80pct_gb": limit_gb,
                "projected_peak_gb": projected_peak,
                "branch": disk_branch, "scored_sequences": n_score_seqs,
                "manifest_sequences": manifest_seqs, "pass": True}
    results["step3_disk"] = disk_rec
    state("step3-disk", **disk_rec)

    # Calibration draws (IN-6): seeded selection of 128 blocks per draw.
    blocks, train_tokens = get_all_blocks("train", CAL_LEN)
    draws = {}
    for d, seed in DRAW_SEEDS.items():
        rng = np.random.Generator(np.random.PCG64(seed))
        idx = rng.choice(len(blocks), size=CAL_SEQS, replace=False)
        draws[d] = {"seed": seed,
                    "block_indices": [int(i) for i in idx],
                    "seqs": [blocks[int(i)] for i in idx]}
    state("calibration-draws", n_blocks=len(blocks), train_tokens=train_tokens,
          draw1_seed=DRAW_SEEDS[1], draw2_seed=DRAW_SEEDS[2], seqs_per_draw=CAL_SEQS)

    @torch.no_grad()
    def collect_norms(seqs):
        """R-A calibration pass: per-channel mean |input activation| for
        every projection, the pilot's collect_norms form (norms3b.pt's
        format). Sequences arrive as CPU tensors and move one at a time."""
        sums, counts, handles, targets = {}, {}, [], {}
        for li, layer in enumerate(model.model.layers):
            for name, mod in [("q", layer.self_attn.q_proj), ("k", layer.self_attn.k_proj),
                              ("v", layer.self_attn.v_proj), ("o", layer.self_attn.o_proj),
                              ("gate", layer.mlp.gate_proj), ("up", layer.mlp.up_proj),
                              ("down", layer.mlp.down_proj)]:
                targets[(li, name)] = mod
        def mk(key):
            """Return a forward hook bound to key that accumulates absolute input-activation sums and token counts in the enclosing sums and counts dictionaries."""
            def hook(mod, inp, out):
                """Add the per-channel sum of absolute values of inp[0], converted to float and summed over dimensions 0 and 1, into sums[key], and add its batch-by-sequence token count to counts[key]. The mod and out arguments are ignored and None is returned."""
                x = inp[0].detach().float()
                s = x.abs().sum(dim=(0, 1))
                sums[key] = sums[key] + s if key in sums else s
                counts[key] = counts.get(key, 0) + x.shape[0] * x.shape[1]
            return hook
        for key, mod in targets.items():
            handles.append(mod.register_forward_hook(mk(key)))
        t0 = time.time(); ntok = 0
        for s in seqs:
            model(s.unsqueeze(0).to(DEVICE)); ntok += s.shape[0]
        for h in handles:
            h.remove()
        norms = {k: (sums[k] / counts[k]).double().cpu() for k in sums}
        return norms, ntok, time.time() - t0

    @torch.no_grad()
    def compute_bi(seqs):
        """R-B calibration pass: block influence per layer, hidden states
        streamed per sequence (one sequence resident at a time; the full
        cache is never held). The aggregation is the harness's
        compute_bi_rankings form (the Repair 5 re-specification of
        ShortGPT's compute_bi): per token 1 - cos(h_i, h_{i+1}), a NaN
        cosine read as 0.5, summed over tokens and over sequences."""
        importances = [0.0] * n_layers
        t0 = time.time(); ntok = 0
        for s in seqs:
            hiddens = model(s.unsqueeze(0).to(DEVICE),
                            output_hidden_states=True).hidden_states
            for i in range(n_layers):
                a = hiddens[i].float(); b = hiddens[i + 1].float()
                na = a.norm(dim=-1); nb = b.norm(dim=-1)
                sim = (a * b).sum(-1) / (na * nb)
                sim = torch.nan_to_num(sim, nan=0.5)
                importances[i] += float((1 - sim).sum())
            ntok += s.shape[0]
            del hiddens
        return importances, ntok, time.time() - t0

    def save_torch_fsynced(obj, path):
        """Save obj to path with torch.save in binary mode, then flush and fsync the file before returning None."""
        with open(path, "wb") as fh:
            torch.save(obj, fh); fh.flush(); os.fsync(fh.fileno())

    step3 = {"passes": {}, "ra_achieved": {}, "rb_rankings": {}}
    step3_manifest = {"plan": "PLAN-v11",
                      "draws": {str(d): {"seed": draws[d]["seed"],
                                         "block_indices": draws[d]["block_indices"]}
                                for d in draws},
                      "files": {}}
    # Pass order (IN-7): R-B draw 1 first — its tripwire gates the rest.
    for recipe, d in (("R-B", 1), ("R-A", 1), ("R-A", 2), ("R-B", 2)):
        fname = f"calib-{recipe.lower()}-draw{d}.pt"
        fpath = os.path.join(WORK, fname)
        key = f"{recipe}-draw{d}"
        if os.path.exists(fpath):
            rec = {"file": fname, "resumed": True,
                   "peak_rss_gb": round(rss_gb(), 2)}
            if recipe == "R-B":
                saved = torch.load(fpath, map_location="cpu")
                step3["rb_rankings"][f"draw{d}"] = saved["ranking"]
            else:
                saved_norms = torch.load(fpath, map_location="cpu")
                ach = {}
                for budget, target in RA_TARGETS.items():
                    keep_frac = 1 - target / TOTAL_CHANNELS
                    removed = ra_total_removed(inter, n_layers, keep_frac)
                    ach[budget] = {"channels_removed": removed,
                                   "share": round(share_of_total(removed, CHANNEL_PARAMS, nparams), 6),
                                   "target_channels": target}
                step3["ra_achieved"][f"draw{d}"] = ach
                del saved_norms
            step3["passes"][key] = rec
            step3_manifest["files"][fname] = {"resumed": True}
            state("step3-pass", recipe=recipe, draw=d, **rec)
            continue
        if recipe == "R-A":
            norms, ntok, wall = collect_norms(draws[d]["seqs"])
            save_torch_fsynced(norms, fpath)
            ach = {}
            for budget, target in RA_TARGETS.items():
                keep_frac = 1 - target / TOTAL_CHANNELS
                removed = ra_total_removed(inter, n_layers, keep_frac)
                ach[budget] = {"channels_removed": removed,
                               "share": round(share_of_total(removed, CHANNEL_PARAMS, nparams), 6),
                               "target_channels": target}
            step3["ra_achieved"][f"draw{d}"] = ach
            rec = {"file": fname, "resumed": False, "tokens": ntok,
                   "wall_s": round(wall, 1),
                   "tok_per_s": round(ntok / max(wall, 0.01), 1),
                   "peak_vram_gb": vram_gb(), "peak_rss_gb": round(rss_gb(), 2)}
            del norms
        else:
            bi, ntok, wall = compute_bi(draws[d]["seqs"])
            ranking = sorted(range(n_layers), key=lambda i: bi[i])
            save_torch_fsynced({"bi": bi, "ranking": ranking,
                                "seed": DRAW_SEEDS[d], "draw": d,
                                "n_seq": CAL_SEQS, "tokens": ntok}, fpath)
            step3["rb_rankings"][f"draw{d}"] = ranking
            rec = {"file": fname, "resumed": False, "tokens": ntok,
                   "wall_s": round(wall, 1),
                   "tok_per_s": round(ntok / max(wall, 0.01), 1),
                   "peak_vram_gb": vram_gb(), "peak_rss_gb": round(rss_gb(), 2)}
        step3["passes"][key] = rec
        step3_manifest["files"][fname] = {"wall_s": rec["wall_s"],
                                          "tokens": rec["tokens"]}
        state("step3-pass", recipe=recipe, draw=d, **rec)
        # Tripwires (§5 Step 3 check): the FIRST R-B pass is timed against
        # the 333.6 s bound before the remaining passes run; a breach by
        # more than 50% stops under P-7. The 29 GB peak-RSS bound stops
        # under P-7 on the first R-B pass and on any later pass alike.
        if recipe == "R-B" and d == 1 and wall > RB_PASS_BOUND_S * 1.5:
            state("step3-tripwire-rb-time", wall_s=round(wall, 1),
                  bound_s=RB_PASS_BOUND_S,
                  note="First R-B calibration pass breached its §6 bound by "
                       "more than 50%: P-7 stop before the remaining passes.")
            results["step3"] = step3
            dump_fsynced(step3_manifest, os.path.join(WORK, "step3-manifest.json"))
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            print("STEP 3 TRIPWIRE: first R-B pass overran its bound by >50%. "
                  "P-7 stop; record filed.")
            sys.exit(9)
        if rec["peak_rss_gb"] > RSS_BOUND_GB:
            state("step3-tripwire-rss", recipe=recipe, draw=d,
                  peak_rss_gb=rec["peak_rss_gb"], bound_gb=RSS_BOUND_GB,
                  note="Peak RSS breached the 29 GB bound: P-7 stop.")
            results["step3"] = step3
            dump_fsynced(step3_manifest, os.path.join(WORK, "step3-manifest.json"))
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            print("STEP 3 TRIPWIRE: peak RSS breached 29 GB. P-7 stop; record filed.")
            sys.exit(9)
    step3_manifest["ra_achieved"] = step3["ra_achieved"]
    step3_manifest["rb_rankings"] = step3["rb_rankings"]
    # PLAN-v12 §H consistency check: the regenerated calibration must
    # reproduce the S1B record exactly (same draws, same seeds, same
    # snapshot). The S1B manifests ride in the staged inputs only as
    # step3-manifest-s1b.json when the parent stages it; when it is
    # absent the check is recorded as not staged, and the harvest-side
    # comparison (WO-3 harvest verification) carries it instead.
    s1b_s3_path = os.path.join(INPUTS, "step3-manifest-s1b.json")
    if os.path.exists(s1b_s3_path):
        s1b_s3 = json.load(open(s1b_s3_path))
        # Compare only the like-for-like substructures the S1B record
        # carries in the campaign's own form: the per-budget achieved
        # dicts and the R-B rankings. (The S1B manifest's draw-level
        # summary keys and its block-index lists are not in the form
        # this script writes; they are not comparators.)
        s1b_ra = s1b_s3.get("ra_achieved", {})
        ra_match = all(
            step3["ra_achieved"].get(dk, {}).get(b) == s1b_ra.get(dk, {}).get(b)
            for dk in s1b_ra for b in ("lower", "upper")) \
            and set(step3["ra_achieved"]) == set(s1b_ra)
        cons = {"ra_achieved_match": bool(ra_match),
                "rb_rankings_match": bool(
                    step3["rb_rankings"] == s1b_s3.get("rb_rankings"))}
        step3["s1b_consistency"] = cons
        state("step3-s1b-consistency", **cons)
        if not (cons["ra_achieved_match"] and cons["rb_rankings_match"]):
            state("step3-consistency-finding",
                  note="Regenerated calibration differs from the S1B "
                       "record: a finding under PLAN-v12 section H; the "
                       "campaign does not proceed on mismatched "
                       "calibration.")
            results["step3"] = step3
            dump_fsynced(step3_manifest, os.path.join(WORK, "step3-manifest.json"))
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            print("STEP 3 CONSISTENCY FINDING: calibration differs from "
                  "S1B. Stop; record filed.")
            sys.exit(8)
    else:
        state("step3-s1b-consistency-not-staged",
              note="step3-manifest-s1b.json not staged as an input; the "
                   "comparison is carried by the WO-3 harvest "
                   "verification instead (PLAN-v12 section H).")
    dump_fsynced(step3_manifest, os.path.join(WORK, "step3-manifest.json"))
    results["step3"] = step3
    state("STEP3_DONE", passes=len(step3["passes"]),
          ra_achieved_draws=sorted(step3["ra_achieved"].keys()))

    # ================= STEP 4 — fused campaign ===========================
    sco = get_texts("test", n_score_seqs, 512)
    n_positions = n_score_seqs * 511

    # --- reference cache rebuild, in-session (Step 0's builder form,
    #     which also accumulates the pooled mean NLL from cache files) ---
    @torch.no_grad()
    def build_ref_cache(seqs, tag):
        """For each sequence, load its cached reference log-probabilities and shifted targets from WORK/refcache, or run the enclosing model and save fp16 log-probabilities for all but the last position together with the shifted targets. Accumulate target NLL over all sequences and return a dictionary with token and position counts, wall time, tokens per second, mean NLL, dense perplexity, and peak VRAM and RSS values."""
        t0 = time.time(); ntok = 0; nll_sum = 0.0; npos = 0
        for i, s in enumerate(seqs):
            fp = os.path.join(WORK, "refcache", f"{tag}-seq{i}.pt")
            if os.path.exists(fp):
                ref = torch.load(fp)
                lp = ref["lp"]; tgt = ref["tgt"]
            else:
                logits = model(s).logits[0, :-1]
                lp = F.log_softmax(logits.float(), dim=-1).half().cpu()
                tgt = s[0, 1:].cpu()
                torch.save({"lp": lp, "tgt": tgt}, fp)
                del logits
            lp32 = lp.float()
            nll_sum += float(-lp32.gather(-1, tgt.unsqueeze(-1)).sum())
            npos += int(tgt.numel())
            ntok += int(s.shape[1] - 1)
            del lp, lp32, tgt
        dt = time.time() - t0
        mean_nll = nll_sum / max(npos, 1)
        return {"new_tok": ntok, "wall_s": round(dt, 1),
                "tok_per_s": round(ntok / max(dt, 0.01), 1),
                "mean_nll": round(mean_nll, 6),
                "dense_ppl": round(float(np.exp(mean_nll)), 4),
                "positions": npos,
                "peak_vram_gb": vram_gb(), "peak_rss_gb": round(rss_gb(), 2)}

    def verify_cache():
        """The rebuilt cache's dense perplexity against the Step 0
        manifest value, within 0.01 nats on mean NLL (IN-3). On the
        primary branch the comparison is full-corpus against the
        manifest's step0 mean NLL; on a locally-forced floor it is the
        first-8-sequences mean NLL against the manifest's (i-b') value
        (IN-10). Breach: rebuild once; a second breach stops K1-style."""
        first8 = build_ref_cache(sco[:8], "s1c")
        full = build_ref_cache(sco, "s1c")
        if n_score_seqs == manifest_seqs:
            rebuilt_nll, ref_nll, basis = full["mean_nll"], s0_mean_nll, "full-corpus"
        else:
            rebuilt_nll, ref_nll, basis = first8["mean_nll"], s0_first8_nll, "first-8-sequences"
        delta = abs(rebuilt_nll - ref_nll) if ref_nll is not None else None
        rec = {"rebuilt_mean_nll": rebuilt_nll, "step0_mean_nll": ref_nll,
               "delta_nats": round(delta, 6) if delta is not None else None,
               "tolerance_nats": CACHE_TOL_NATS, "basis": basis,
               "rebuilt_dense_ppl": full["dense_ppl"],
               "step0_dense_ppl": s0_dense_ppl,
               "cache_wall_s": full["wall_s"], "positions": full["positions"],
               "pass": bool(delta is not None and delta <= CACHE_TOL_NATS)}
        return rec, full

    cache_verify, cache_full = verify_cache()
    if not cache_verify["pass"]:
        state("cache-verify-breach", **cache_verify,
              note="First breach: the cache is rebuilt once and the "
                   "comparison repeated (§5 Step 4).")
        for fn in os.listdir(os.path.join(WORK, "refcache")):
            if fn.startswith("s1c-seq"):
                os.remove(os.path.join(WORK, "refcache", fn))
        cache_verify, cache_full = verify_cache()
        cache_verify["attempts"] = 2
        if not cache_verify["pass"]:
            state("cache-verify-k1", **cache_verify,
                  note="Second breach of the 0.01-nat cache agreement: kill "
                       "line K1 (the 0.01-nat tolerance breached twice).")
            results["cache_verify"] = cache_verify
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            dump_fsynced({"plan": "PLAN-v11", "results": results},
                         os.path.join(WORK, "step34-manifest.json"))
            print("STEP 4 CACHE VERIFICATION FAILED twice — K1. Record filed.")
            sys.exit(3)
    else:
        cache_verify["attempts"] = 1
    results["cache_verify"] = cache_verify
    results["refcache_s1c"] = cache_full
    state("cache-verify", **cache_verify)
    if cache_full["peak_rss_gb"] > RSS_BOUND_GB:
        state("step4-rss-k1", phase="cache-build",
              peak_rss_gb=cache_full["peak_rss_gb"], bound_gb=RSS_BOUND_GB,
              note="Peak RSS breached the 29 GB bound: K1 memory arm.")
        print("STEP 4 K1 (memory): cache build breached 29 GB peak RSS.")
        sys.exit(3)

    # --- scoring vs cache with PER-POSITION emission (Step 2's form, the
    #     cache tag parameterized): per scored position one 26-byte
    #     record v2 (IN-11) in perpos-<cell>.bin, sequence-major in
    #     511-position blocks, fsynced; resume truncates the perpos file
    #     to the last fully completed sequence. -------------------------
    @torch.no_grad()
    def score_variant(m, seqs, tag, cache_tag):
        """Score model m against the cache_tag reference cache for sequences not already recorded in score-{tag}.jsonl, appending fsynced per-sequence KL, flip, and NLL records and packed per-position records containing KL, change in NLL, flip, token class, reference and variant margins, a Gumbel-max sampled reference token seeded by sequence index, and its log-ratio; on resume, truncate any per-position bytes beyond the completed sequences. Return aggregate KL, flip rate, mean per-sequence change in NLL, token counts, timing, and peak VRAM and RSS values."""
        path = os.path.join(WORK, f"score-{tag}.jsonl")
        done = {}
        if os.path.exists(path):
            for line in open(path):
                r = json.loads(line); done[r["seq"]] = r
        perpos_path = os.path.join(WORK, "perpos", f"perpos-{tag}.bin")
        if os.path.exists(perpos_path):
            expect = len(done) * 511 * REC2_SIZE
            if os.path.getsize(perpos_path) > expect:
                with open(perpos_path, "r+b") as fh:
                    fh.truncate(expect)
        perpos_fh = open(perpos_path, "ab")
        t0 = time.time(); new_tok = 0
        with open(path, "a") as fh:
            for i in range(len(seqs)):
                if i in done:
                    continue
                s = seqs[i]
                ref = torch.load(os.path.join(WORK, "refcache", f"{cache_tag}-seq{i}.pt"))
                pr = ref["lp"].float().to(DEVICE); tgt = ref["tgt"].to(DEVICE)
                lv = m(s).logits[0, :-1]
                kl_sum = 0.0; flip_sum = 0; nllr = 0.0; nllv = 0.0
                # Sampled-token generator for THIS sequence (IN-13):
                # seeded by sequence index alone, so a resumed run draws
                # identically; advanced chunk-sequentially below.
                gen = torch.Generator(device=DEVICE)
                gen.manual_seed(SAMPLE_SEED_BASE + i)
                CH = 128
                for a in range(0, lv.shape[0], CH):
                    b = min(a + CH, lv.shape[0])
                    pv = F.log_softmax(lv[a:b].float(), dim=-1)
                    pc = pr[a:b]
                    kl_vec = (pc.exp() * (pc - pv)).sum(-1)  # per-position KL
                    flips_vec = (pc.argmax(-1) != lv[a:b].argmax(-1))
                    kl_sum += float(kl_vec.sum())
                    flip_sum += int(flips_vec.sum())
                    tt = tgt[a:b]
                    nllr += float(-pc.gather(-1, tt.unsqueeze(-1)).sum())
                    nllv += float(-pv.gather(-1, tt.unsqueeze(-1)).sum())
                    # Record v2 fields (IN-11, IN-12, IN-13): per-position
                    # change in NLL at the scored token; the two top-1
                    # margins; one token sampled from the reference
                    # distribution (Gumbel-max on the cached log-probs)
                    # and its log-ratio. Vectors move to CPU once per
                    # chunk; the packed values are the same float32 bits.
                    dnll_vec = pc.gather(-1, tt.unsqueeze(-1)).squeeze(-1) \
                        - pv.gather(-1, tt.unsqueeze(-1)).squeeze(-1)
                    top_r = pc.topk(2, dim=-1).values
                    top_v = pv.topk(2, dim=-1).values
                    mref_vec = top_r[:, 0] - top_r[:, 1]
                    mvar_vec = top_v[:, 0] - top_v[:, 1]
                    u = torch.rand(pc.shape, generator=gen, device=DEVICE)
                    u = u.clamp_(1e-6, 1.0 - 1e-6)
                    gumb = -torch.log(-torch.log(u))
                    samp_vec = (pc + gumb).argmax(-1)
                    lrs_vec = pc.gather(-1, samp_vec.unsqueeze(-1)).squeeze(-1) \
                        - pv.gather(-1, samp_vec.unsqueeze(-1)).squeeze(-1)
                    kl_c = kl_vec.cpu().numpy(); dn_c = dnll_vec.cpu().numpy()
                    fl_c = flips_vec.cpu().numpy(); mr_c = mref_vec.cpu().numpy()
                    mv_c = mvar_vec.cpu().numpy(); st_c = samp_vec.cpu().numpy()
                    lr_c = lrs_vec.cpu().numpy(); tt_c = tt.cpu().numpy()
                    for j in range(b - a):
                        tid = int(tt_c[j])
                        perpos_fh.write(struct.pack(
                            REC2_FMT, float(kl_c[j]), float(dn_c[j]),
                            1 if bool(fl_c[j]) else 0,
                            cls_table.get(tid, 3),
                            float(mr_c[j]), float(mv_c[j]),
                            int(st_c[j]), float(lr_c[j])))
                    del pv, dnll_vec, top_r, top_v, mref_vec, mvar_vec
                    del u, gumb, samp_vec, lrs_vec
                npos = int(tgt.numel())
                rec = {"seq": i, "ntok": npos, "kl_mean": kl_sum / npos, "kl_sum": kl_sum,
                       "flips": flip_sum, "nll_r": nllr / npos, "nll_v": nllv / npos}
                fh.write(json.dumps(rec) + "\n"); fh.flush(); os.fsync(fh.fileno())
                perpos_fh.flush(); os.fsync(perpos_fh.fileno())
                done[i] = rec; new_tok += npos
                del lv, pr, ref
        perpos_fh.close()
        tot = sum(r["ntok"] for r in done.values())
        wall = time.time() - t0
        return {"kl": sum(r["kl_sum"] for r in done.values()) / tot,
                "flip_rate": sum(r["flips"] for r in done.values()) / tot,
                "dlnppl": float(np.mean([r["nll_v"] - r["nll_r"] for r in done.values()])),
                "ntok": tot, "wall_s": round(wall, 1), "new_tok": new_tok,
                "tok_per_s": round(new_tok / max(wall, 0.01), 1),
                "peak_vram_gb": vram_gb(), "peak_rss_gb": round(rss_gb(), 2)}

    # --- variant construction (Step 2's forms, closing over the dense) --
    def prune_wanda_from_norms(norms_dict, keep_frac):
        """Build a CPU copy of the enclosing model state dict and a deep copy of its config, scoring each layer's MLP channels from gate and up weight magnitudes weighted by the gate norms plus down weight magnitudes weighted by the down norms. Keep the top ra_keep_per_layer(inter, keep_frac) channels per layer by slicing gate and up rows and down columns, set the config intermediate size accordingly, and return the config, new state dict, and total channels removed."""
        import copy as _copy
        sd = {k: v.cpu() for k, v in model.state_dict().items()}
        cfg2 = _copy.deepcopy(model.config)
        new_sd = dict(sd); total_removed = 0
        for li in range(model.config.num_hidden_layers):
            p = f"model.layers.{li}."
            xn = norms_dict[(li, "gate")]; an = norms_dict[(li, "down")]
            Wg = sd[p + "mlp.gate_proj.weight"].double()
            Wu = sd[p + "mlp.up_proj.weight"].double()
            Wd = sd[p + "mlp.down_proj.weight"].double()
            chan = (Wg.abs() * xn).sum(1) + (Wu.abs() * xn).sum(1) + (Wd.abs() * an.unsqueeze(0)).sum(0)
            k = ra_keep_per_layer(inter, keep_frac)
            cfg2.intermediate_size = k
            keep = torch.topk(chan, k).indices.sort().values
            total_removed += inter - k
            new_sd[p + "mlp.gate_proj.weight"] = sd[p + "mlp.gate_proj.weight"][keep]
            new_sd[p + "mlp.up_proj.weight"] = sd[p + "mlp.up_proj.weight"][keep]
            new_sd[p + "mlp.down_proj.weight"] = sd[p + "mlp.down_proj.weight"][:, keep]
        return cfg2, new_sd, total_removed

    def remap_rb(blocks_to_remove):
        """Copy the enclosing model state dict to CPU and deep-copy its config with num_hidden_layers reduced by len(blocks_to_remove). Delegate removal and reindexing to remap_block_state_dict and return the config, remapped state dict, and surviving block indices."""
        import copy as _copy
        sd = {k: v.cpu() for k, v in model.state_dict().items()}
        cfg2 = _copy.deepcopy(model.config)
        cfg2.num_hidden_layers = n_layers - len(blocks_to_remove)
        new_sd, survivors, _new_index = remap_block_state_dict(
            sd, blocks_to_remove, n_layers)
        return cfg2, new_sd, survivors

    def build_variant(spec):
        """One construction attempt: prune in memory from the variant's
        own draw file, instantiate with strict=True asserting 0 missing /
        0 unexpected. Returns the build record; the variant model is in
        rec["model"] and is the caller's to discard."""
        recipe, budget, d = spec["recipe"], spec["budget"], spec["draw"]
        rec = {"recipe": recipe, "budget": budget, "draw": d,
               "seed": DRAW_SEEDS[d]}
        if recipe == "R-A":
            target = RA_TARGETS[budget]
            keep_frac = 1 - target / TOTAL_CHANNELS
            norms = torch.load(os.path.join(
                WORK, f"calib-r-a-draw{d}.pt"), map_location="cpu")
            t0 = time.time()
            cfg2, new_sd, removed = prune_wanda_from_norms(norms, keep_frac)
            rec["prune_s"] = round(time.time() - t0, 1)
            del norms
            rec["target_channels"] = target
            rec["achieved_channels_removed"] = removed
            rec["achieved_share"] = round(
                share_of_total(removed, CHANNEL_PARAMS, nparams), 6)
            rec["target_share"] = round(
                share_of_total(target, CHANNEL_PARAMS, nparams), 6)
            rec["achieved_pass"] = bool(
                abs(rec["achieved_share"] - rec["target_share"]) <= 0.005)
        else:
            target = RB_TARGETS[budget]
            saved = torch.load(os.path.join(
                WORK, f"calib-r-b-draw{d}.pt"), map_location="cpu")
            blocks = saved["ranking"][:target]
            t0 = time.time()
            cfg2, new_sd, survivors = remap_rb(blocks)
            rec["prune_s"] = round(time.time() - t0, 1)
            rec["target_blocks"] = target
            rec["blocks_removed"] = sorted(int(b) for b in blocks)
            rec["achieved_blocks_removed"] = len(blocks)
            rec["achieved_pass"] = bool(len(blocks) == target)
            rec["survivors"] = survivors
        t0 = time.time()
        var = AutoModelForCausalLM.from_config(cfg2, dtype=torch.bfloat16)
        miss = var.load_state_dict(new_sd, strict=True)  # campaign form
        assert len(miss.missing_keys) == 0 and len(miss.unexpected_keys) == 0, \
            f"strict load failed for {spec['tag']}: {miss}"
        var = var.to(DEVICE).eval()
        rec["instantiate_s"] = round(time.time() - t0, 1)
        rec["strict_load"] = {"missing": 0, "unexpected": 0}
        del new_sd
        rec["model"] = var
        rec["peak_rss_gb"] = round(rss_gb(), 2)
        return rec

    def spot_check_rb(var, survivors):
        """§5 Step 4 spot-check: the first renumbered survivor's weights
        equal its dense source's — pruned layer j against dense layer i,
        all tensors, exact equality."""
        fr = first_renumbered(survivors)
        if fr is None:
            return {"checked": False, "pass": True,
                    "note": "no renumbered survivor (no block removed)"}
        j, i = fr
        var_sd = var.state_dict(); dense_sd = model.state_dict()
        n_tensors = 0; ok = True
        for k in sorted(var_sd.keys()):
            if k.startswith(f"model.layers.{j}."):
                dk = f"model.layers.{i}." + k[len(f"model.layers.{j}."):]
                ok = ok and bool(torch.equal(var_sd[k].cpu(), dense_sd[dk].cpu()))
                n_tensors += 1
        return {"checked": True, "pruned_layer": j, "dense_layer": i,
                "tensors_compared": n_tensors, "pass": bool(ok)}

    def variant_complete(tag):
        """Resume unit (§5 Step 4): the variant's manifest, per-position
        file (frozen record count), and score file are all complete."""
        man_path = os.path.join(WORK, f"variant-{tag}.json")
        perpos_path = os.path.join(WORK, "perpos", f"perpos-{tag}.bin")
        score_path = os.path.join(WORK, f"score-{tag}.jsonl")
        if not (os.path.exists(man_path) and os.path.exists(perpos_path)
                and os.path.exists(score_path)):
            return None
        if perpos_records(os.path.getsize(perpos_path)) != n_positions:
            return None
        n_scored = sum(1 for _ in open(score_path))
        if n_scored != n_score_seqs:
            return None
        return json.load(open(man_path))

    VARIANTS = [
        {"tag": "ra-lower",    "recipe": "R-A", "budget": "lower", "draw": 1},
        {"tag": "ra-upper",    "recipe": "R-A", "budget": "upper", "draw": 1},
        {"tag": "rb-lower",    "recipe": "R-B", "budget": "lower", "draw": 1},
        {"tag": "rb-upper",    "recipe": "R-B", "budget": "upper", "draw": 1},
        {"tag": "ra-lower-d2", "recipe": "R-A", "budget": "lower", "draw": 2},
        {"tag": "rb-lower-d2", "recipe": "R-B", "budget": "lower", "draw": 2},
    ]
    provenance = ({r: row.get("decision")
                   for r, row in step1.get("recipes", {}).items()}
                  if step1 is not None else None)
    variants_out = {}
    first_rb_build = True
    for spec in VARIANTS:
        tag = spec["tag"]
        done_man = variant_complete(tag)
        if done_man is not None:
            variants_out[tag] = done_man
            state("variant-resumed-skip", variant=tag,
                  status=done_man.get("status"))
            continue
        built = None; dropped = False; attempts = 0
        for attempt in (1, 2):
            attempts = attempt
            try:
                built = build_variant(spec)
            except AssertionError as e:
                # IN-9: a failed strict-load assertion routes like a
                # failed spot-check — one rebuild, then K1.
                state("variant-construction-failure", variant=tag,
                      attempt=attempt, error=str(e)[:400],
                      note="Strict-load assertion failed (IN-9 route).")
                built = None
                if attempt == 2:
                    results["variants"] = variants_out
                    with open(RESULTS, "w") as fh:
                        json.dump(results, fh, indent=1)
                    dump_fsynced({"plan": "PLAN-v11", "results": results},
                                 os.path.join(WORK, "step34-manifest.json"))
                    print(f"STEP 4 K1: {tag} construction failed twice. "
                          "Record filed.")
                    sys.exit(3)
                continue
            # First R-B construction tripwire (§5 Step 4): the prune
            # phase only, against the 31.9 s bound; a breach by more
            # than 50% stops under P-7 before the remaining R-B cells.
            if spec["recipe"] == "R-B" and first_rb_build:
                first_rb_build = False
                if built["prune_s"] > RB_PRUNE_BOUND_S * 1.5:
                    state("step4-tripwire-rb-prune", variant=tag,
                          prune_s=built["prune_s"], bound_s=RB_PRUNE_BOUND_S,
                          note="First R-B cell construction breached the "
                               "31.9 s prune bound by more than 50%: P-7 "
                               "stop before the remaining R-B cells commit.")
                    results["variants"] = variants_out
                    with open(RESULTS, "w") as fh:
                        json.dump(results, fh, indent=1)
                    dump_fsynced({"plan": "PLAN-v11", "results": results},
                                 os.path.join(WORK, "step34-manifest.json"))
                    print("STEP 4 TRIPWIRE: first R-B prune overran its bound "
                          "by >50%. P-7 stop; record filed.")
                    sys.exit(9)
            # Achieved-removal check (§5 Step 4 check; IN-4): R-A within
            # ±0.5pp of the total-param target; R-B exactly 6 / 8 blocks.
            # One rebuild on a miss; a second miss drops the cell as
            # filed not-run, never silently omitted.
            if not built["achieved_pass"]:
                state("variant-achieved-miss", variant=tag, attempt=attempt,
                      achieved=built.get("achieved_channels_removed",
                                         built.get("achieved_blocks_removed")),
                      note="Achieved removal missed its Step 4 bound.")
                del built["model"]
                torch.cuda.empty_cache()
                built = None
                if attempt == 2:
                    dropped = True
                continue
            # R-B spot-check (§5 Step 4 check): first failure files the
            # P-7 record and rebuilds once from the variant's own draw
            # file; the rebuilt variant is spot-checked again before it
            # is scored; a second failure goes to K1 (IN-9).
            if spec["recipe"] == "R-B":
                spot = spot_check_rb(built["model"], built["survivors"])
                built["spot_check"] = spot
                if not spot["pass"]:
                    state("variant-spot-check-failure", variant=tag,
                          attempt=attempt, **spot,
                          note="P-7: no further variant is scored until the "
                               "rebuilt variant passes this check.")
                    del built["model"]
                    torch.cuda.empty_cache()
                    built = None
                    if attempt == 2:
                        results["variants"] = variants_out
                        with open(RESULTS, "w") as fh:
                            json.dump(results, fh, indent=1)
                        dump_fsynced({"plan": "PLAN-v11", "results": results},
                                     os.path.join(WORK, "step34-manifest.json"))
                        print(f"STEP 4 K1: {tag} spot-check failed twice. "
                              "Record filed.")
                        sys.exit(3)
                    continue
            break
        man = {"tag": tag, "recipe": spec["recipe"], "budget": spec["budget"],
               "draw": spec["draw"], "seed": DRAW_SEEDS[spec["draw"]],
               "provenance_decision": (provenance or {}).get(spec["recipe"]),
               "c5_floor": disk_branch != "primary",
               "scored_positions": n_positions, "attempts": attempts}
        if dropped:
            man.update({"status": "not-run",
                        "note": "Achieved removal missed its bound twice; the "
                                "cell is dropped and filed as not-run (§5 "
                                "Step 4 check), never silently omitted."})
            dump_fsynced(man, os.path.join(WORK, f"variant-{tag}.json"))
            variants_out[tag] = man
            state("variant-dropped", variant=tag, **{"status": "not-run"})
            continue
        var = built.pop("model")
        built.pop("survivors", None)
        agg = score_variant(var, sco, tag, "s1c")
        del var
        torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
        # Per-position shape (§5 Step 4 check): record count = bytes / 26
        # must equal the frozen count before the next variant begins.
        perpos_path = os.path.join(WORK, "perpos", f"perpos-{tag}.bin")
        n_rec = perpos_records(os.path.getsize(perpos_path))
        if n_rec != n_positions:
            state("variant-perpos-mismatch", variant=tag, records=n_rec,
                  expected=n_positions,
                  note="Per-position file does not carry the frozen record "
                       "count: harness defect; stop with the record filed.")
            results["variants"] = variants_out
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            dump_fsynced({"plan": "PLAN-v11", "results": results},
                         os.path.join(WORK, "step34-manifest.json"))
            print(f"STEP 4 CHECK FAILED: {tag} perpos shape. Record filed.")
            sys.exit(7)
        # Bootstrap CIs over sequences (§2 protocol), logged per variant.
        seq_records = [json.loads(line)
                       for line in open(os.path.join(WORK, f"score-{tag}.jsonl"))]
        ci = bootstrap_cis(seq_records)
        state("variant-ci", variant=tag, **ci)
        man.update({"status": "scored", **built, "score": agg, "ci": ci,
                    "perpos_file": f"perpos-{tag}.bin",
                    "perpos_records": n_rec,
                    "score_file": f"score-{tag}.jsonl"})
        # The variant manifest is written + fsynced before the next
        # variant begins (the loop's unit check); variant weights are
        # already discarded above.
        dump_fsynced(man, os.path.join(WORK, f"variant-{tag}.json"))
        variants_out[tag] = man
        state("variant", variant=tag, status="scored",
              prune_s=built["prune_s"], instantiate_s=built["instantiate_s"],
              score_wall_s=agg["wall_s"], kl=agg["kl"],
              flip_rate=agg["flip_rate"], dlnppl=agg["dlnppl"],
              peak_rss_gb=round(rss_gb(), 2))
        if rss_gb() > RSS_BOUND_GB:
            state("step4-rss-k1", phase=f"variant-{tag}",
                  peak_rss_gb=round(rss_gb(), 2), bound_gb=RSS_BOUND_GB,
                  note="Peak RSS breached the 29 GB bound: K1 memory arm.")
            results["variants"] = variants_out
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            dump_fsynced({"plan": "PLAN-v11", "results": results},
                         os.path.join(WORK, "step34-manifest.json"))
            print("STEP 4 K1 (memory): peak RSS breached 29 GB. Record filed.")
            sys.exit(3)
    # --- full-position controls (PLAN-v12 §C; IN-14): identity, then
    #     noise, each scored on the full corpus in the campaign's forms.
    def score_control(tag, var, extra):
        """Return the existing manifest and log a skip if variant_complete(tag) finds the control already complete; otherwise score var on the enclosing scoring sequences against the s1c cache, verify the per-position record count, compute bootstrap confidence intervals, and write the variant manifest merging extra. On a per-position count mismatch, write the results and Step 3-4 manifest and exit with status 7; on success, log the control result and return its manifest."""
        done_man = variant_complete(tag)
        if done_man is not None:
            state("control-resumed-skip", control=tag,
                  status=done_man.get("status"))
            return done_man
        agg = score_variant(var, sco, tag, "s1c")
        perpos_path = os.path.join(WORK, "perpos", f"perpos-{tag}.bin")
        n_rec = perpos_records(os.path.getsize(perpos_path))
        if n_rec != n_positions:
            state("control-perpos-mismatch", control=tag, records=n_rec,
                  expected=n_positions,
                  note="Control per-position file does not carry the "
                       "frozen record count: harness defect; stop with "
                       "the record filed.")
            results["variants"] = variants_out
            with open(RESULTS, "w") as fh:
                json.dump(results, fh, indent=1)
            dump_fsynced({"plan": "PLAN-v11 + PLAN-v12",
                          "results": results},
                         os.path.join(WORK, "step34-manifest.json"))
            print(f"STEP 4 CHECK FAILED: {tag} control perpos shape. "
                  "Record filed.")
            sys.exit(7)
        seq_records = [json.loads(line)
                       for line in open(os.path.join(WORK, f"score-{tag}.jsonl"))]
        ci = bootstrap_cis(seq_records)
        state("control-ci", control=tag, **ci)
        man = {"tag": tag, "recipe": "control", "status": "scored",
               "scored_positions": n_positions, **extra,
               "score": agg, "ci": ci,
               "perpos_file": f"perpos-{tag}.bin",
               "perpos_records": n_rec,
               "score_file": f"score-{tag}.jsonl"}
        dump_fsynced(man, os.path.join(WORK, f"variant-{tag}.json"))
        state("control", control=tag, status="scored", kl=agg["kl"],
              flip_rate=agg["flip_rate"], dlnppl=agg["dlnppl"],
              score_wall_s=agg["wall_s"])
        return man

    # identity: the dense reference scored against its own cache.
    variants_out["identity"] = score_control(
        "identity", model,
        {"kind": "identity",
         "note": "Dense reference scored against its own fp16 cache on "
                 "the full corpus (PLAN-v12 section C); its KL is the "
                 "fp16 rounding floor at full size."})
    # noise: Step 2's construction at its selected dose (IN-14).
    noisy = AutoModelForCausalLM.from_config(cfg, dtype=torch.bfloat16)
    miss = noisy.load_state_dict(model.state_dict(), strict=True)
    assert len(miss.missing_keys) == 0 and len(miss.unexpected_keys) == 0, \
        f"strict load failed for the noise control: {miss}"
    noisy = noisy.to(DEVICE).eval()
    g_noise = torch.Generator().manual_seed(NOISE_SEED)
    with torch.no_grad():
        for li in range(n_layers):
            layer = noisy.model.layers[li]
            idx = torch.randperm(inter, generator=g_noise)[
                : max(1, int(inter * NOISE_DOSE))].to(DEVICE)
            layer.mlp.gate_proj.weight[idx] = 0
            layer.mlp.up_proj.weight[idx] = 0
            layer.mlp.down_proj.weight[:, idx] = 0
    variants_out["noise"] = score_control(
        "noise", noisy,
        {"kind": "noise", "dose": NOISE_DOSE, "seed": NOISE_SEED,
         "note": "Step 2's noise construction replicated exactly "
                 "(exec_steps0_2.py), at the dose its escalation "
                 "selected, scored on the full corpus (PLAN-v12 "
                 "section C)."})
    del noisy
    torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()

    results["variants"] = variants_out
    n_scored = sum(1 for m in variants_out.values() if m.get("status") == "scored")
    n_dropped = sum(1 for m in variants_out.values() if m.get("status") == "not-run")
    results["step4"] = {"variants_scored": n_scored, "variants_not_run": n_dropped,
                        "cells_total": len(VARIANTS) + 2,
                        "cache_verify_pass": cache_verify["pass"],
                        "pass": bool(n_scored + n_dropped == len(VARIANTS) + 2
                                     and cache_verify["pass"])}
    state("STEP4_DONE", **results["step4"])
    dump_fsynced({"plan": "PLAN-v11 + PLAN-v12", "results": results},
                 os.path.join(WORK, "step34-manifest.json"))
    with open(RESULTS, "w") as fh:
        json.dump(results, fh, indent=1)

    # §5 Step 4: the dense snapshot files stay on disk through the session
    # and are deleted after the last variant's scoring (hashes and the
    # Step 0 verification already stand on the filed records; a later
    # resume re-downloads, the plan's UNMEASURED network line).
    try:
        import shutil as _shutil
        _shutil.rmtree(snapshot_path, ignore_errors=True)
        state("snapshot-deleted", path=snapshot_path)
    except Exception as e:
        state("snapshot-delete-failed", error=str(e))
    if not results["step4"]["pass"]:
        print("STEP 4 CHECK FAILED — see step34-manifest.json.")
        sys.exit(7)
    print("STEP34_DONE")

def main():
    """Probe the environment, check the bound versions, and run steps3_4 when SESSION is s1c. For any other SESSION value, print an unknown-session message and exit with status 1."""
    info = probe()
    check_bound_versions(info)
    if SESSION == "s1c":
        steps3_4(info)
    else:
        print(f"Unknown SESSION={SESSION!r}; set SESSION=s1c.")
        sys.exit(1)

if __name__ == "__main__":
    main()
