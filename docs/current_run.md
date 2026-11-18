# Completed local research checkpoint

The authorized sequence is complete: the amended four-control P3 matrix, fixed
RAID transfer, numerical reassessment, independent reviews and finished paper.
No model or validation process remains active. Do not restart these experiments
merely to analyze a new question; use the saved scores, rewrites and statistics.

Workspace: `/Users/zienzhu/Developer/humanizer-bench`, local branch `sprint`.
All Python commands use the absolute project virtualenv interpreter. Everything
remains local. No push, PR or gh was used. README/CLI/registry match the initial
sprint handover baseline f1a5c41; README's earlier difference from main is retained.

## Deliverables

- `paper/paper.md`: finished English manuscript, including all 24 matrix cells,
  source references, both figures and the scoped findings.
- `paper/supplement.md`: all 24 primary direct contrasts with pointwise and
  familywise intervals, separate 12-comparison families.
- `paper/evidence.md` and `paper/methods_notes.md`: detailed source keys and scope.
- `docs/p3_matrix_report.md` and `docs/raid_transfer_report.md`: direct Chinese
  explanations and complete numerical tables.
- `findings.md` and `docs/decisions.md`: claim judgments and decision history.

## Accepted evidence and retained failures

Main P3 analysis:
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`.
Main Gate:
`results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.
Raw0609 contains 4,000 rows, 2,000 length blocks, 8,000 rewrites and 60,000 scores;
its model source is fc74878. Independent main point/transition review075422 passes.

RAID analysis:
`results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json`.
Raw0755 contains 1,000 rows, 500 source pairs, 2,000 rewrites and 15,000 scores;
its model source is771adce. The original automatic Gate091939 remains failed:
`results/raid_three-detectors_transfer-gate_20261118-091939-412437.json`.
Both fixed float32 diagnostics flip the same unchanged human row920; pooled FPR
changes0.258→0.260, reviews0.336→0.340. No invalid references occur. Independent
review092704 proves all6,000 integer pair losses and12 primary contrast inputs
identical, and actually reruns36 cell-drop interval calls with endpoint difference0.
Absolute metrics and their CIs are not declared precision invariant.

`docs/raid_precision_adjudication.md` records the explicit judgment to retain the
registered production64 calculation. The0.001 flag threshold is not relaxed and
no observation/model/cutoff is changed. New validation source22a0415 replays the
unmodified automatic Gate to its same stop, independently checks the narrow
review evidence and completes every original remaining check. Accepted record:
`results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json`.
It explicitly says original_automated_gate_passed=false. Its replay failure is
also retained. Final independent study review094556 finds no mismatch.

The original five-arm MT attempt0557 remains a technical failure before scores;
no MT retry or fabricated effect. No readable attack passed fidelity qualification.
Qwen's held-out supplementary screen remains45/64<58 with one severe error.
These are quality-limited controls, not strictly equivalent humanizers.

## Final findings and limits

Main has11/12 familywise contrasts excluding0; RAID has3/12, all noise. Different
significance counts alone do not test corpus interaction. Noise loss ordering
reverses; structural heuristic errors do not share one universal mechanism.
RAID perplexity AUROC0.93848 coexists with FPR0.63/abstention0.001. The fixed
source-linked corpus retains word-length separation (OOF stump0.776) and unequal
prefix visibility (human168/500>512; AIclean0/noise26/Qwen5). Thresholds and cohort
are retained. C1 is a conditional evaluation finding; C2/C3 keep their own scope.

## Figures and verification

Figure1 adopted stem:
`paper/figures/word_count_ecdf_20261118-062149-105583`.
Figure2 adopted stem:
`paper/figures/detector_drop_contrasts_20261118-094654-963397`.
Each has PNG/SVG/PDF, exact-source manifest and visual QA underresults. Older
layouts are retained but not adopted. Plot packages are isolated under/private/tmp;
the model virtualenv was not changed for plotting. Source code and QA preserve
original vs post-review RAID acceptance distinctions.

Final full software result: **367 passed in 22.88s**, exit0.
`results/software_full-suite_20261118-095141-634776.json` stores command, output,
versions and producer hashes. The final paper audit records its exact word-count
method, source/link checks, immutable evidence hashes and manuscript/figure hashes.
All mandatory work is complete; optional P4 and remote publication are not performed.
