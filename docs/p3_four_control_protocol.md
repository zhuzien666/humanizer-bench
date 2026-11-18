# Main-study amendment: four completed-control targets, MT failure retained

The maintainer explicitly selected: "完成其余四臂（推荐）：回译作为未能完成的失败条件写入论文，不再修补它".
This decision follows the actual strict MT limit failure in the registered
five-condition attempt. It is made before any detector score: the failed attempt
has zero scores and no Qwen calls. Preserve that entire attempt and its partial
archives; no failed MT score/drop/CI is invented. No new MT handling, cap change
or model retry is authorized by this amendment.

## Configuration and inherited requirements

`scripts/configs/p3_four_controls.json` is exactly `p3_limited.json` with only
the back-translation condition removed. Remaining attack order is merge, noise,
synonym, Qwen. All their parameters, source/runtime pins, rates, seeds and the
prospectively unified Qwen1024 safety cap are unchanged. All original P1 rows,
three detector configurations, P2 cutoff and neutral-score conventions stay
fixed. The predecessor protocol's data/identity/archive/quality-scope rules
apply unless specifically replaced here.

The failed attempt is
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+back_translation+synonym+instruct_paraphrase_20261118-0557.json`.
Diagnosis is `results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json`;
the explanatory report is `docs/p3_mt_failure_report.md`. The fifth attempted
implementation could not complete its output validation. Its removal from the
completed-control table must remain visible in the paper and Gate decision.

This is a new pre-output study registration, not continuation or silent repair
of the failed five-condition run. The inexpensive merge/noise prefix may be
recomputed by the ordinary API; no expensive Qwen output exists to regenerate.
Every arm in the new completed experiment is generated once and shared across
detectors, with complete per-row archives. All14 completed MT outputs and its
failed row remain historical evidence, not a substitute new condition.

## Four-condition dimensions and uncertainty

- Retain4,000 rows,2,000 per class and2,000 saved length pairs.
- Three detectors by four attacks produce12 matrix cells.
- Save60,000 score rows: `4000*3*(1+4)`.
- Save8,000 completed AI rewrites: `2000*4`.
- The primary family contains all12 detector-pair accuracy-drop contrasts:
  `choose(3,2)*4`. Keep20,000 paired contrast resamples, seed0, with pointwise95%
  and Bonferroni familywise95% intervals, per-contrast confidence `1-0.05/12`.
- Cell intervals remain1,000 paired length-block resamples, seed0. AUROC and
  state/coverage/numerical diagnostics retain their descriptive roles.

The frozen registration and explicit Gate validator must use these new dimensions
and family, while the old five-condition registration stays unchanged and failed.
Technical failures still stop progress. Quality failures are openly declared
control properties; they are not turned into successful fidelity qualification.

## RAID and paper

The later RAID transfer uses these same four controls, with no new attack or
threshold selection based on P3 effects. Its primary family is12 pooled source-
pair contrasts; resample independently within news/reviews. Domain-specific
cell/drop intervals are secondary; domain contrasts are descriptive points.
The exact500-pair corpus, length audit and source provenance will be linked in
a separate final RAID protocol before inference.

The completed RAID length audit already shows substantial separation by word
count. Preserve this result and cohort rather than selecting a more favorable
sample. Source linkage is a control for title/domain context, not length balance
or semantic equivalence. Record scoring-cap imbalance and repeated-title scope
limits. Any transfer result remains conditional on these observed properties.

The paper must distinguish: attempted five-control implementation, failed MT
validation, newly authorized four-control matrix completion, and unsuccessful
readable-attack qualification. Narrowed C1 remains an algorithm-by-intervention
observation with quality, coverage, genre, format and length limitations. No
strict-equivalence humanizer or pure-style causal claim is restored.
