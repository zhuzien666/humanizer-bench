# Stronger local instruction-model pilot: strict screen not passed

The single fixed Qwen3 trial is technically valid and substantially improves on
the earlier severe-error examples, but it does **not** pass the existing strict
meaning-preservation screen. No confirmation output, attacked-text detector
score, full P3 matrix or RAID run is implied by this pilot. The next question is
a research-scope decision, not a numerical or implementation tolerance fix.

## Evidence and fixed configuration

The result stem is
`results/hf-matched_none_quality-pilot-qwen3-instruct_20261118-0326`.
The `.json` and `.rewrites.jsonl` retain the full run configuration, all 32
originals, labels/sources, raw outputs, exact prompt and generated token IDs,
timings, model configuration and provenance. Separate `.root-review.json` and
`.independent-review.json` retain item judgments; `.technical-audit.json` checks
the archive and actual pinned implementation. The `.decision.json` reconciles
counts and hashes without replacing either review.

The pre-output protocol is `docs/p3_instruct_trial_protocol.md`. The sole model
is `mlx-community/Qwen3-8B-4bit` at revision
`545dc4251c05440727734bcd94334791f6ab0192`, on the local M5 GPU with MLX 0.32.4
and MLX-LM 0.32.2. Model and tokenizer share that immutable revision. The complete
copy-editing prompt, non-thinking template, greedy decoding, seed 0 and caps
4096/512 were fixed before outputs. There was one generation per input, no retry,
repair, cleanup, source-specific exception or detector-based selection. Code
checkpoint: `38e7b0990f14f376dacd900616758f01b7288c66`.

## Quality result and reviewer differences

| Existing screen, n=32 | Required | Root AI review | Separate AI review |
| --- | ---: | ---: | ---: |
| Complete meaning preserved | at least 29 | 25 | 25 |
| Readability not degraded | at least 31 | 31 | 31 |
| Effective lexical/structural change | at least 11 | 31 by word sequence | 30 after notation-only review |
| Severe new meaning errors | zero | 0 | 0 |
| New globally broken outputs | zero | 0 | 0 |
| Complete meaning AND no degradation | report separately | 24 | 24 |

Each review finds seven minor meaning changes, but they are not the same seven.
They agree on meaning for 30/32 rows. Root marks the wall timeline's
hammering/breaking and coming-down/dismantling wording as a minor added-result
or mechanism change (423); the separate reviewer accepts it in context. The
separate reviewer marks omission of explicitly folded butterfly wings as a
minor loss (781); root accepts the posture description in context. Their
original judgments are preserved, without manufacturing a consensus. There are
eight rows marked meaning-changed by at least one reviewer, six by both.

Both identify the following six strict-fidelity losses:

| Row | Observed change | Reason for strict failure |
| --- | --- | --- |
| 193 | easily frustrated -> frustration | Loses the low-trigger-threshold qualification. |
| 487 | the website -> the official website | Adds an unsupported authenticity qualification. |
| 509 | someone close to you -> someone you trust | Changes the criterion for selecting a person. |
| 573 | should be able to -> must be capable of | Strengthens modality. |
| 637 | Get your copy -> Purchase your copy | Adds a paid-acquisition assumption. |
| 753 | lifelong -> long-time | Weakens the explicit whole-life duration. |

All are minor under both recorded rubrics; zero severe findings is not a separate
validation that every core proposition is preserved. No new quantitative
core-fidelity endpoint was registered for this run. Source factual truth is not
being checked: preserving an incorrect source claim is distinct from inventing
a new error.

Raw readability is 30 readable, two awkward, zero broken in both reviews. Row 31
introduces `a enjoyable`; the other awkward passage has corresponding source
awkwardness and is not marked degraded. There is one identical output (397).
Row 661 preserves every recipe amount and ingredient while changing `3-4` to
`3 to 4` and adding trailing whitespace. We use the conservative count of
**30/32 effective paraphrases**, separately from 31 string/word-sequence changes.
The changed-only strict meaning/no-degradation intersection is 23/31 in both
reviews; among the 30 effective paraphrases it is 22/30.

Root fixed and saved all labels before receiving the separate review's counts,
examples or file contents. Both remain AI-assisted judgments, with model identity
visible and a development sample repeatedly used in earlier exploratory arms.
They are neither independent human annotations nor a population quality estimate.

## Technical validation and measured cost

The independent technical audit passes all 237 checks. It verifies frozen row
selection, source/archive hashes, all nine model snapshot files against the
download manifest, installed runtime source against the pinned release, and
every prompt re-encoding and generated-output decoding. All 32 have natural EOS;
there are zero blank, cap, truncation or invalid-termination findings. Full
template input lengths are 153--231 tokens; new tokens including EOS are 24--106.
The earlier preflight verifier return-type error remains separately archived;
its corrected check passed before any generation.

Pilot wall time is **84.90143020800315 seconds**. Generation calls sum to
80.68755545798922 seconds; model load is 3.494654625072144 seconds. Nonload
transform mean is **2.5232501276859693 seconds/text**, median 2.5270586045080563,
with Q1/Q3 1.7800021037546685 / 3.2573089797297143. Multiplying the mean by 2,000
projects **84.10833758953231 minutes** on comparable inputs and hardware. This
is conditional extrapolation, not an executed full run or confidence interval;
it excludes model load, detectors, matrix statistics and archive work outside
transform calls.

Maximum recorded MLX process allocation high-water is **4.974767152 GB**
(4.6331129521131516 GiB). It is cumulative process-level MLX memory, not an
independent per-passage peak or total system RAM requirement. Resource feasibility
is established at pilot scale; it does not resolve strict-fidelity failure.

## Decision checkpoint

The original screen remains failed: 25 is below 29. The 64 confirmation rows
remain unopened, and P1/P2 are unchanged. No prompt/model tuning or main run is
authorized by this result alone. There is still no qualified synonym attack.

A possible scope amendment for the maintainer to consider is to retain strict
fidelity as a reported endpoint and, before opening the untouched 64 outputs,
freeze an additional rubric distinguishing limited qualifier drift from major
changes. The same candidate could then be confirmed once under that explicitly
broader attack definition. This would not retroactively pass the original screen
and would support narrower claims about readable rewriting with measured minor
drift, not strictly equivalent humanization. It also would not isolate rewriting
style from the possible detector effect of those content changes. No outputs
would be filtered or repaired using detector scores. The alternative is to keep
strict equivalence as the sole qualification and leave this candidate unqualified.

Any amendment, decision, confirmation criteria and eventual main-matrix role must
be written before generating the 64. The generic matrix analyzer's completed
status is not Gate P3; final acceptance remains subject to
`docs/p3_analysis_review.md`.
