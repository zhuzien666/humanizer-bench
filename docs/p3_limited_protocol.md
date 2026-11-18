# Final P3 study: five quality-limited stress-test conditions

## Authorized scope, fixed before main scores

On 2026-11-17 (maintainer local date), after the failed 64-row supplementary
confirmation, the maintainer selected: "完成受限矩阵与论文（推荐）：明确把不合格攻击列为质量受限控制条件，保留全部失败，收窄保义 humanizer 结论，再做 RAID".
This authorizes the stress-test matrix, subsequent small RAID transfer study
and paper. It does not pass any failed quality gate or authorize calling the
rewrites strictly meaning-preserving. No attacked P3 detector score has been
used to choose this configuration.

Use `scripts/configs/p3_limited.json`: retain all four conditions from the
initial P3 configuration and add the single frozen Qwen3 candidate as a fifth.
Do not replace MT silently or select an upgraded arm according to its detector
effect. The initial `p3.json` and all failed exploration/confirmation archives
remain unchanged. This amendment supersedes the initial four-attack counts
in the P3 protocol and acceptance checklist; their archive/identity/paired-
inference requirements remain in force.

| Condition | Fixed implementation | Interpretation |
| --- | --- | --- |
| sentence_merge | rate1, seed0 | Structural perturbation; measured coverage required. |
| noise | rate0.05, seed0 | Destructive character-corruption control; unrealistic as readable humanization. |
| back_translation | Original pinned English/French Marian pair, greedy, sentence-wise, CPU default float32, max512, strict limits | Quality-limited translation control; original 32-row review preserves16/32 meanings and reports awkward outputs. |
| synonym | Original unique-shared-synset WordNet, rate0.1, seed0, pinned dictionary | Potentially weak-coverage lexical control; original32 pilot changes zero texts. Unchanged scores cannot establish robustness to effective synonym rewriting. |
| instruct_paraphrase | Frozen Qwen3-8B-4bit revision/prompt, argmax seed0, non-thinking, caps4096/1024, local MLX GPU | Fluent but fidelity-limited rewrite control; revised64 confirmation joint45/64<58 and one shared severe error. |

The two Marian revisions are
`dd7f6540a7a48a7f4db59e5c0b9c42c8eea67f18` and
`c4aed37b318c763fd177aa449b44e3b783cc6c02`. Default one-beam behavior is retained;
no big/beam4 checkpoint substitution is made. WordNet ZIP SHA256 is
`cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59`.
Qwen model/tokenizer revision remains
`545dc4251c05440727734bcd94334791f6ab0192`; its literal messages and generation
settings follow `docs/p3_instruct_trial_protocol.md`, with the sole prospective
safety-bound change below. There is no additional model/prompt search.

Before either main study generates outputs, raise the output ceiling from512
to1024 for both P3 and RAID. The tokenizer-only RAID audit
`results/raid_source-paired_tokenizers_none_20261118-0551.json` finds one AI source
with525 Qwen tokens and18 above450; a512 output ceiling risks truncating complete
rewrites. This is an input-length/resource decision made before detector outcomes,
not a selected-output repair or a new quality trial. The original64 outputs all
ended naturally by128 tokens under512. In the pinned greedy MLX implementation,
with no beam/length-dependent logits processor, the ceiling is only a stopping
bound; those earlier EOS-completed outputs are unaffected. Keep all512 pilot
configs/results unchanged and label their historical ceiling accurately. The
new1024 ceiling remains strict: a hit is retained as a technical failure and
stops progression, without automatic retries or further increases. No text is
cropped to make the new bound pass.

## Population, detectors and execution

Keep the exact P1 corpus
`results/hf-matched_length_none_20261117-2100.corpus.jsonl`, SHA256
`fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f`:
4,000 rows, 2,000 human and2,000 AI, in2,000 saved word/character-length-matched
pairs. Verify IDs, source/candidate identities, all text hashes and complete
pair membership before inference. These pairs match lengths across different
corpora; they do not match topic, prompt, genre or content.

Use the heuristic, pinned distilgpt2 perplexity and analytical Fast-DetectGPT
surrogate. The two LM statistics share `distilbert/distilgpt2`, revision
`2290a62682d06624634c1f46a6ad5be0f47f38aa`; they are not independent base-model
families. Keep threshold0.5, strict `>`, neutral-score convention and P2 raw
cutoff `-0.3237347833091946` unchanged. Production Fast statistics remain
float64, with saved same-forward float32 counterfactuals. No new calibration.

Run locally through the Python API, offline after cache validation. Set torch
threads4, Python/torch seed0 and retain actual runtime versions. The Qwen wrapper
sets its fixed MLX seed per passage. Torch models remain on CPU; Qwen uses the
approved local GPU. Validate input token caps before generation; retain runtime
strict checks on translated intermediates, generated caps, blanks and termination.
Any technical validation failure is logged and stops progress. Quality limitations
are the authorized study conditions, not a reason to repair or discard outputs.

Each attack starts from clean AI text, transforms all2,000 AI rows once, saves
complete output/diagnostics immediately, and shares those exact bytes across
the three detectors. Human texts are untouched. Save72,000 score rows
(`4000*3*(1+5)`) and10,000 complete rewrites (`2000*5`). No rows, including
identities or poor-quality outputs, are filtered on quality, success or scores.
Do not substitute development-pilot outputs for main-test examples. Archive
hashes/configuration and full identity checks govern any later complete-cache reuse.

## Paired inference and the declared comparison family

Reconstruct every result from the archives using `scripts/analyze_p3.py`.
Primary resampling unit is the saved P1 pair ID. Every draw retains both labels
and all aligned detector/condition observations. Compute cell accuracy/FPR/
abstention intervals with1,000 resamples, seed0; every clean-minus-attacked
accuracy drop uses `bootstrap_ci_diff`, not marginal-interval subtraction.

The primary detector-effect comparison family includes all three detector pairs
for each of five attacks: **15 direct accuracy-drop contrasts**. Positive
`drop(A)-drop(B)` means A loses more accuracy. Freeze20,000 contrast resamples,
seed0, with pointwise95% and Bonferroni familywise95% intervals (per-contrast
confidence `1-0.05/15`). This pre-output increase from4,000 improves Monte Carlo
tail resolution for the larger family; it does not change data or select effects.
Use the same seeded pair resampling scheme across contrasts. A significant
cell beside a nonsignificant one is not evidence of a detector difference.

Report accuracy and FPR with abstention in every condition; AUROC is descriptive.
Class-specific transitions, length changes, lexical coverage and fixed-cutoff
precision branches are diagnostic. Do not promote a favorable diagnostic into
an undeclared primary test. Inspect numerical review flags before accepting
the Gate; analyzer completion alone is insufficient. A material unresolved
precision difference stops Gate acceptance for diagnosis.

The separate RAID replication has its own15-contrast family and stratified
source-pair bootstrap, fixed before RAID inference. Its point estimates and
directions are transfer evidence. Do not claim a confirmed effect merely because
it is significant in either of the two studies; any joint confirmatory family
would need to include both prospectively.

## Gate and paper claim boundaries

Before inference, save a provenance-complete frozen registration under `results/`
with this protocol/config hash, source/model/resource hashes, P1/P2 references,
quality-failure evidence and the maintainer's explicit control authorization.
Commit it locally. Validate the final full matrix against that registration,
not just against whatever config happens to accompany an output file.

A separate Gate decision must verify all72,000 scores,10,000 rewrites,2,000 pairs,
15 cells/contrasts, all artifact hashes, exact human invariance, fixed detector
settings, declared paired intervals/family and precision review status. The
measured analyzed JSON is the main table; the Gate links it to the approved
design. Record stress-matrix completion and readable-attack qualification as
separate fields. The latter remains false.

The narrowed C1 asks whether **these specified text interventions have different
measured effects on these detector algorithms in this population**. The data
cannot establish a pure stylistic effect, the signal each algorithm causally
depends on, strict-equivalence humanizer robustness, or a general ranking of
practical humanizers. Quality/coverage and attack strength differ across arms.
All original quality failures belong in the paper, alongside remaining genre/
topic confounds, shared LM family, limited language/length and AI-assisted review.

Complete this matrix, then the previously authorized small RAID transfer check,
then write the paper from archived evidence. P4 remains optional and is skipped
unless these required stages leave a clear reason to extend scope. No upload,
push, pull request, leaderboard submission or publication is part of this run.
