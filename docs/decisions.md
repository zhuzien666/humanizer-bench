# Decision log

For new checked scoring calls, decision 36 supersedes decision 1's interpretation
of a numeric midpoint. Historical results and replay keep their frozen rules.

Why the project is shaped the way it is. Each entry records a decision, what was tried
first, and the evidence that settled it. The point is that none of these should have to be
rediscovered: if you are about to change one, read the entry first.

`docs/architecture.md` says *what* the interfaces are. This file says *why*.

---

## 1. A neutral score means "no evidence", and an abstention is not an accusation

**Decided:** `0.5` is reserved for "this detector cannot judge this input."
`BaseDetector.predict()` compares with a strict `>`, so a score sitting exactly on the
threshold is never reported as AI.

**What happened first:** `predict()` used `>=`. The heuristic detector estimates variance
across sentence lengths, so on a single sentence it has nothing to measure and returns
`0.5`. JFLEG rows are single sentences. The detector abstained on 99.3% of the corpus, and
every one of those abstentions was scored as an accusation, producing a false-positive
rate of **1.000**. The number looked like a finding. It was a tie-break convention.

**Why the fix alone was not enough:** making the comparison strict turned the same data
into **0.003**, which reads like a clean bill of health and is exactly as empty. The
second number is the more dangerous one, because 1.000 invites scrutiny and 0.003 does
not. See decision 2.

Tracked in issue #16.

---

## 2. Abstention rate is reported beside every rate metric

**Decided:** `abstention_rate(y_scores)` is part of the metrics suite and appears next to
FPR and accuracy in `RunResult` and in the formatted output.

**Why:** abstentions stay in the denominator of accuracy and FPR. Without the abstention
rate alongside, a corpus the detector could not judge at all still yields a confident
looking number, and nothing in the output distinguishes it from a corpus the detector
judged fairly.

**The rule this generalizes to:** a measurement that cannot come out empty is not a
measurement. Prefer a reported quantity that makes emptiness visible over a note in the
prose saying to watch out for it.

---

## 3. The non-native FPR study uses matched pairs, not two corpora

**Decided:** compare each JFLEG learner sentence against one of the fluent native rewrites
JFLEG itself ships in its `corrections` field. Both members of a pair carry `label=0`.

**What was planned first:** compare JFLEG's FPR against a separate human corpus. That
design cannot answer the question, because topic, genre and length move together with
fluency. In an earlier pairing, **sentence length alone separated the two corpora at 0.92
accuracy** — whatever such a comparison measured, it was not fluency.

**Result, 294 matched pairs:** learner FPR 0.003 against 0.024 for the rewrites; a learner
sentence scored more machine-like than its own rewrite in 12.2% of pairs (paired bootstrap
95% CI [0.088, 0.163], 4,000 resamples, seed 0). **The direction is opposite to the
hypothesis.** Perplexity scoring rewards fluent, predictable prose, and learner writing is
not that.

**Scope, which must be restated anywhere this result appears:** one detector, one corpus,
sentence level, an ordered sample. These are fluency corrections rather than independently
authored native text, so editing can change more than grammar and the comparison does not
establish a causal fluency effect. A low FPR on human-only data says nothing about
detection accuracy.

Full write-up: `examples/nonnative_fpr.md`. Tracked in issue #5.

---

## 4. Paired differences get a paired bootstrap

**Decided:** `bootstrap_ci_diff` draws one index set per iteration and uses it for both
prediction vectors, keeping the difference.

**Why:** `acc_clean` and `acc_attacked` are measured on the same examples, so subtracting
their marginal intervals assumes independence that is not there. On one 120-example case,
subtracting gave `[+0.000, +0.292]` and the paired resample gave `[+0.092, +0.208]` —
2.5x too wide, and the wide version touches zero, which reads as "possibly no effect."

The same reasoning applies to the 12.2% figure in decision 3: it is a confidence interval
for the proportion of pairs, not for a difference of two FPRs, and it must not be
described as the latter.

---

## 5. Tests assert properties, not produced values

**Decided:** a regression test asserts something the data makes true, not a number the
current implementation returns.

**What happened:** a test asserted `fpr == 1.0`. That 1.0 was a product of the `>=`
convention in decision 1. When the convention changed, the test broke — and changing it to
`fpr == 0.0` would have been the same mistake again, pinning a different convention.
It now asserts the abstention rate (every fake row is a single sentence, which no
convention can change) and that an abstention is not an accusation.

**The check on the check:** run a new test against the broken version first. If it passes
there, it tested nothing. This caught a missing regression test for the overflow fix in
decision 6, where the suite count had not moved.

---

## 6. The logistic is written in two branches on purpose

**Decided:** `perplexity.py` branches on the sign of the logit rather than computing
`1 / (1 + exp(-logit))` directly.

**Why:** `math.exp` raises `OverflowError` past roughly 709, which a perplexity above
about 8,900 reaches. This is not hypothetical: 2 of the first 250 JFLEG sentences crash
the single-expression form. On the negative branch the exponent stays negative, so an
extreme value underflows quietly toward 0.0 instead of raising, which is why the fix needs
no clamping constant.

The two forms agree to within 2 ULP over 200,000 random perplexities, and classification
never differs.

---

## 7. CI has an aggregate job with a fixed name

**Decided:** `.github/workflows/ci.yml` defines an `all tests` job with `if: always()` and
`needs: test`, and branch protection requires that name.

**Why:** GitHub names matrix jobs `test (3.10)`, `test (3.11)` and so on, and branch
protection stores required checks as literal strings. Every change to the Python matrix
silently invalidates the required check, which either blocks all merges or stops gating
them. The aggregate job's name does not depend on the matrix.

This surfaced when `ubuntu-latest` moved to Ubuntu 26.04 and dropped Python 3.9, which
broke CI through no change of ours. The project's floor is now 3.10.

---

## 8. Pair by adjacency, never by index across two lists

**Decided:** consumers of `NonNativeDataset(with_control=True)` walk the stream pairwise
and check the `:corrections` source tag.

**Why:** the loader emits a learner sentence followed by its rewrite, but a learner with no
usable rewrite is emitted unpaired. Splitting the stream into two lists and zipping them
misaligns every pair after the first gap. That bug produced **30.6%** where the correct
figure is **12.2%**, and nothing in the output looked wrong. Unequal list lengths are the
alarm.

---

## 9. Character noise is a destructive sensitivity control

**Decided:** report the noise attack as a control for sensitivity to character corruption.
Readable humanizer robustness needs evidence from back-translation and synonym
substitution, with the outputs' readability and meaning checked separately.

**Why:** noise inserts typographical errors, whereas a practical humanizer is expected to
return readable prose. The perplexity accuracy drop of 0.246 in
`results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-0736.json` is a real
measurement on the original corpus. Its attack scenario supplies limited evidence about
realistic humanizer use. C1 must carry this scope limit wherever that number appears.

---

## 10. Preserve the text and every score during an experiment

**Decided:** each experiment summary references a same-stem `.scores.jsonl`. Its rows
include clean and attacked text, score, label, source, prediction, abstention, text hash,
and stable example, detector and attack indices. Each completed score is flushed to disk;
the summary records the archive hash, expected and actual row counts, and completeness.

**Why:** additional analyses of expensive attacks must be possible from saved evidence.
Keeping the actual attacked text also enables length, readability and truncation checks.
Failed runs retain their valid partial archive and are marked incomplete. The original
P0 summary predates these archives; obtain its rows by one explicitly verified replay.

---

## 11. Necessary research references may be downloaded

**Authorized by the maintainer on 2026-11-17:** “允许下载所有你觉得必要的材料”.
This extends the original corpus/model-only network restriction to necessary papers,
author implementations, documentation and other research materials. Record their
sources and immutable versions locally. Repository work, experiments and model inference
remain local; pushing, opening pull requests and using `gh` remain outside the task.

## 12. P2's small-model gate uses independent decision calibration

**Decided before new scores:** use one pinned distilgpt2 surrogate for the analytical
Fast-DetectGPT statistic, calibrate a single cutoff on a new 400-pair development set,
and evaluate the frozen P1 2,000-per-class test corpus once. The development data must
exclude test candidate IDs and exact text. Both accuracy and AUROC need pair-bootstrap
95% lower bounds above chance; the full protocol is `docs/p2_protocol.md`.

**Why:** the paper evaluates raw-statistic AUROC across thresholds and supplies no
universal cutoff. Its demos' probability mappings depend on particular larger models
and reference data. Transferring those mappings would be unjustified. Spending part
of the frozen test corpus on calibration would also shrink P3 below its intended size.
This is a separately documented small-model variant, with a stricter operational gate
than the original paper's primary AUROC criterion.

## 13. Compare formulas at equal precision and audit finite-precision effects separately

**Authorized and fixed before the resumed diagnosis on 2026-11-17:** the maintainer
asked to locate the small gap and allowed a tolerance policy that serves the research
objective. Preserve the original failed numerical check and all subsequent evidence.

Use one captured set of logits for both implementations, evaluate both formulas in
float64, and require `abs(delta) <= 1e-10 + 1e-10 * abs(reference)`. Treat the author's
float32 versus production float64 difference as a separate sensitivity analysis.
Production retains its stable float64 statistic; neither its detector threshold nor
the held-out accuracy/AUC gate is relaxed. The protocol and practical materiality
criteria are in `docs/p2_numerical_policy.md`.

**Why:** the original real-text check combined two forward passes and two arithmetic
precisions. Raising its scalar tolerance would not identify which difference mattered.
Same-input, same-precision validation checks the implementation directly; paired
comparisons of saved development/test statistics quantify consequences for the paper.

## 14. Readable attacks need score-blind quality qualification

**Authorized by the maintainer on 2026-11-17 (local date):** upgrade attack quality
before the main P3 study. Preserve the original failed pilot and every subsequent
candidate. Use the original 32 development AI rows for exploration and freeze 64
disjoint rows for attack confirmation, before generating upgraded outputs. These
are held out from attack selection, not from the earlier P2 calibration study.

Select on actual rewriting coverage, relative meaning and readability; never on
detector effects. Technical truncation/cap checks and local language-model
probabilities do not certify semantics. Record uncertain labels, unchanged
outputs and each review's scope; AI-assisted judgments are not human annotation.
Do not silently relax the quality screen or tune on confirmation outputs.

**Evidence:** `results/hf-matched_none_upgrade-decision_20261118-0242.json` gathers
five exploration configurations and their complete source/review hashes. Bigger
MT and wider contextual lexical candidates still introduce severe meaning
changes; a very narrow lexical candidate has inadequate coverage. No upgraded
candidate is currently qualified. Further attack direction is being discussed.
P1 population/P2 threshold remain fixed and the main P3 matrix remains unrun.

## 15. One dedicated paraphraser trial is a separate no-go result

The maintainer authorized a single fixed dedicated-model trial after the MT
upgrades. `docs/p3_paraphrase_trial_protocol.md` predates its outputs. Humarin
T5 ordinary-beam generation passes implementation/length checks but fails the
unchanged quality screen; it is not promoted to confirmation or selected as an
MT replacement. The complete source/review/cost hashes and decision are in
`results/hf-matched_none_quality-pilot-humarin-paraphrase_20261118-0300.decision.json`.
The result concerns that declared configuration, not every setting of the model.

The maintainer then chose continuing the fidelity objective with one stronger
local instruction-model trial, rather than silently narrowing C1. A read-only
resource probe established that prior MPS unavailability was specific to
restricted execution; approved local accelerator access is available on the
M5/16-GiB machine. Use the separately fixed instruction-model protocol and keep
all earlier trials, quality screens, P1/P2 settings and confirmation IDs intact.

## 16. Preserve the instruction-model strict failure before discussing scope

The single fixed Qwen3-8B 4-bit local trial is complete. Both separately saved
AI-assisted reviews find 25/32 complete meanings preserved, 31/32 without
readability degradation and zero severe new errors. They differ on two meaning
labels; even accepting both disputed cases reaches only 26, below the unchanged
29 threshold. Independent technical validation passes all 237 checks. This is
a strict quality-screen failure, not a technical or numerical-validation failure.

The conservative effective-paraphrase count is 30, excluding the identical row
and number-range notation-only row. Original per-review counts and rationales
remain unchanged. Details and hashes are in
`results/hf-matched_none_quality-pilot-qwen3-instruct_20261118-0326.decision.json`
and `docs/p3_instruct_report.md`.

The maintainer is being asked whether a separately registered supplementary
confirmation of readable rewriting with measured minor drift serves the paper's
goal. No such amendment has been approved by this result, no original gate is
retroactively passed, and no 64-row confirmation output has been generated.
Zero observed severe errors is not by itself a measured core-fidelity guarantee.
Do not tune the prompt, relabel the seven changes, or automatically promote a
broader supplemental endpoint into strict-equivalence C1 evidence.

## 17. Authorize one revised dual-endpoint supplementary confirmation

The maintainer explicitly chose the dual-endpoint supplementary confirmation on
2026-11-17 (local date). Before any of the 64 outputs, freeze
`docs/p3_instruct_dual_confirmation_protocol.md`, its hashed registration and
the unchanged model/prompt/config. The independent protocol review found no
blocking ambiguity. The original strict failure and all historical labels stay
unchanged. The new target is a possible restricted readable-rewrite condition
with measured drift, not strict-equivalence qualification.

Keep strict meaning/readability/severity and separately require positive
core-content checks for graded drift D0/D1/D2/DU. New practical eligibility uses
the conservative cross-review intersection: at least 58/64 jointly core-retained
and not degraded, at least 61/64 not degraded, at least 22 effective rewrites,
with zero original-rubric severe/new-broken/technical failures. Uncertainty and
eligibility disagreement do not count positively. Modal/action/quantity changes
are not automatically peripheral. No score-based output selection or repairs.

Run the original frozen confirmation group once, through the Python API, after
the 64-input tokenizer preflight. A one-shot wrapper must link the frozen
protocol/config/registration to actual results. Full P3 attack-set selection
and Gate acceptance remain separate; this does not qualify synonym substitution.

## 18. Consume the confirmation once and preserve its outcome

The dual-endpoint protocol was frozen in local commit `256a8e2` before any
confirmation output. The exclusive marker links that registration to the sole
64-row run. Its source stem is
`results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420`.
All 520 independent technical checks pass; there is no inference or archive
failure to repair or retry.

Root's separately saved review has 45 strict-preserved meanings, D0=45/D1=5/
D2=14/DU=0, and only 50/64 jointly core-retained and not degraded. The pre-output
cross-review joint requirement is 58. This root-only upper bound already prevents
a conservative cross-review pass; no favorable choice between reviewers can
raise their intersection above it. Original-rubric severity and each review's
other judgments remain separate, not edited toward a consensus.

The separate review subsequently fixed 41 strict-preserved meanings and grades
D0=41/D1=4/D2=17/DU=2, with45 jointly core-retained/not degraded. Cross-review
joint=45/64; even the union is50, still below58. Both independently mark the
same beneficiary-role change341 severe. No degradation64/64 and effective
rewrites61/64 pass, but the supplementary screen does not. All original labels
are retained; this is not a dispute that can be adjudicated into a pass.

No automatic promotion, re-generation or re-tuning of this consumed group is
allowed. The outcome and separate-review reconciliation belong in the same-stem
`.decision.json` and `docs/p3_instruct_dual_confirmation_report.md`. Any later
use as an explicitly quality-limited control requires a new main-study scope
decision; it cannot be relabeled as successful strict or supplementary fidelity
qualification. P1/P2 remain frozen, and P3/RAID inference has not started.

## 19. Finish a five-condition quality-limited matrix and narrow C1

After the failed supplementary confirmation, the maintainer explicitly selected
completion of the quality-limited stress matrix, RAID transfer study and paper,
with all failures preserved and strictly meaning-preserving-humanizer claims
withdrawn. This is the authorization required to use failed candidates as
controls; no quality-gate outcome is changed.

The final configuration is `scripts/configs/p3_limited.json`: retain the original
four conditions unchanged and add frozen Qwen as a fifth, rather than hide an
MT replacement or choose another candidate after viewing effects. Record each
condition's actual quality/coverage limits. The main matrix now requires72,000
scores,10,000 rewrites and15 direct detector-pair contrasts, with20,000 contrast
resamples fixed before inference to improve extreme-tail resolution. Cell
intervals remain1,000, seed0; P1 corpus/P2 settings stay frozen.

The full pre-output scope and acceptance amendment is `docs/p3_limited_protocol.md`.
The paper may describe algorithm-by-intervention differences, with content drift
and coverage as limitations; it may not infer pure style effects or causal signal
destruction. RAID follows the main matrix with a separately frozen cohort and
transfer protocol. All computation and repository work remain local.

## 20. Repair physical JSONL framing and prepare stratified transfer inference

The first complete RAID preparation (`results/raid_source-paired_none_20261118-0543.json`)
stopped at replay validation: the1,000 physical JSON records contained15 U+0085
characters inside five source texts, and `str.splitlines()` split them into
1,015 fragments. Fix JSONL consumers to split physical LF records, preserving
all Unicode text and hashes; do not alter or re-encode source text to hide the
reader defect. New boundary and end-to-end cache/analysis regressions first fail
on old behavior, then pass. The new0549 preparation replays the identical corpus
bytes successfully. Preserve both manifests and the original failure.

RAID requires within-domain source-pair resampling. Add optional `strata=None`
to the two existing bootstrap functions; the default RNG path stays identical,
while supplied groups independently resample their original sizes with paired
condition indices shared. Verify unchanged default draws/intervals and new
stratified properties before freezing core hashes. P3 retains its original
unstratified length-pair bootstrap.

The completed tokenizer-only RAID audit exposes one525-token AI source under
Qwen's tokenizer. Before any main P3/RAID output, prospectively use1024 new-token
ceiling in both studies, retaining all other Qwen settings. The prior64 outputs
all naturally end by128, so their512-ceiling quality failures remain unchanged.
This is a declared safety-bound adjustment, not semantic tuning or output repair.
Scoring caps and P2 cutoff stay fixed. New technical hits still stop progression.

The unexecuted0544 registration remains in the record and is superseded by a new
preflight/registration with the repaired code hashes and the explicit1024 bound.
Do not execute or amend the old registration in place.

## 21. Stop the five-condition attempt on an actual MT output-cap failure

The frozen main attempt (`5864598`, registration0557) stops before all detector
scoring. The15th AI input is a69-token Markdown price table; original pinned
Marian forward decoding yields one comma and508 hyphens, reaching512 decoder
tokens with possibly forced EOS. Complete rewrites are merge2000/noise2000/MT14;
Qwen has not run and score rows are zero. The actual failure, complete partial
archives and12.567220333992736-second duration are preserved.

Archive-only diagnosis is
`results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json`. This is a strict
validation stop, not a code regression, environmental failure, completed attack
or a reason to loosen the cap automatically. No model was rerun for diagnosis.

The maintainer is being asked whether to document MT as an uncompleted failed
condition and separately register the remaining four controls, or first design
new structured-text handling. No detector effect has been seen or used for arm
selection. Preserve the five-condition failure regardless of the next decision.

## 22. Complete the four remaining controls without repairing failed MT

The maintainer explicitly selected completion of the remaining four controls,
with MT retained in the paper as an uncompleted technical failure and no further
MT repair. New `p3_four_controls.json` removes only MT from the failed design;
all other parameters/data/detectors remain unchanged. No detector score was
available for this choice. The former five-condition attempt remains failed.

The explicit amendment is `docs/p3_four_control_protocol.md`. New targets are
60,000 score rows,8,000 rewrites,12 cells/primary contrasts; keep20,000 contrast
draws and1,000 cell draws, with the corrected12-member Bonferroni family.
RAID later transfers the same four controls, not a new effect-selected subset.
The observed RAID length confound is measured and retained, not removed by
reselecting data. A new registration must be committed before any resumed model
inference; unchanged and low-quality outputs remain in the new denominators.

The initial four-control verifier0606 retained an obsolete positional WordNet
lookup and raised KeyError before inference. Its failed JSON is preserved.
Selecting components by name corrects only that verifier; corrected0607 passes
all8,011 identity/configuration/tokenizer checks. No model/data/threshold setting
was changed by this correction. Full tests most recently measured318 passed in30.12s.


## 23. Accept the four-control main archive before a dataset-name adapter

The0609 four-control run passes the independent main Gate at
`results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`.
This completes only the authorized quality-limited stress matrix. The original
five-control technical attempt and readable-attack fidelity qualifications remain
failed. The measured table is the0746 analyzed JSON named in
`docs/p3_matrix_report.md`; interpretation includes contrary/null results.

Only after that acceptance, add the script-level `raid-source-paired` alias to
SavedCorpusDataset. Preserve P1 scope text and all core/model behavior; normalize
the alias's saved path and record source-pair rather than length-matching scope.
A new end-to-end property test first fails on the missing alias and then passes.
Core SHA remainsbbb359618c85ab9cd9ff16b56085db057bf3ebddf0da4827fa19515b66754ced;
runner SHA changes froma973c5c3... tof3ce1176... and the next registration must
bind the new runner. Historical main provenance remains bound tofc74878, not
silently rewritten to the adapter's source. Final RAID settings remain the
prospective `docs/raid_final_protocol.md` and configa9bbea85...; only after a new
committed registration may RAID inference start. No core refactor or retuning.


## 24. Reassess the RAID precision trigger without changing its threshold

The original RAID Gate091939 stops correctly at the pre-existing0.001 numerical
review flag. One shared humanreviews row920 flips under both float32 diagnostics
in every condition: pooledFPR+.002 and reviewsFPR+.004. The independent092704
archive diagnosis proves all6,000 paired integer losses and all12 primary
contrast call arguments identical, and actually remeasures36 cell-drop CIs with
zero endpoint difference. Absolute rates/AUROC/intervals are not declared equal.

Under the policy's explicit reassessment language and maintainer's authorization
to judge consequences for the project objective, retain the pre-registered
production64 estimates. Original flags, failedGate and0.001 remain unchanged.
Permit a separately named post-review validation only after complete original
checks plus independently reconstructed narrow-case evidence. It must never
label the original automaticGate passed. Concrete judgment, evidence SHA and
remaining validation conditions are in `docs/raid_precision_adjudication.md`.
No model forward, cutoff, precision selection or sample change is introduced.


## 25. Finish the paper as an evaluation audit, with explicit transfer limits

The separate post-review acceptance verifies every original RAID check while
retaining the automatic failure and numerical flag. The final independent study
review reconstructs the complete archives and pooled/domain results. RAID has
3/12 familywise nonzero contrasts, all noise, versus 11/12 in main. Different
significance counts alone do not establish population interaction. Perplexity's
AUROC 0.93848, FPR 0.63 and abstention 0.001 expose a fixed-threshold transfer
problem rather than establish authorship validity.

Finish P5 with both complete matrices and primary families, quality/MT failures,
coverage, transitions, length/visibility confounds and numerical sensitivity.
Keep C1 conditional; retain C2's historical scope and the separate current C3
audit. Do not add a model, attack, calibration, cohort or optional P4 to obtain a
broader claim. The manuscript, supplement, exports and verification remain local.

README, CLI and registry match the initial sprint handover baseline f1a5c41.
README already differed from main074af86 before the experiment-runner work;
do not undo that pre-existing change.

## 26. Keep software extensible; focus the next main study on English essays

On 2026-11-19 the maintainer challenged the main corpus design and specified:
“我觉得这个软件本身可以测试多领域写作的语料库，但是论文主要覆盖英文作文即可”.
Use independently written human and freshly generated model essays for the same
recoverable tasks and necessary source materials as the next main-study direction.
Software support for other writing domains does not imply paper evidence for them.
English essays are not automatically restricted to English learners; the actual
population, corpus, models, sample size and new protocol remain to be determined.

Preserve the completed first-stage audit, every historical result and failure.
Do not relabel length matching or RAID title/domain links as full task matching.
`docs/essay_task_scope.md` records this new scope and the candidate-source inspection.
The fixed training-file inspection finds that ELLIPSE's prompt field is a short
topic label; ASAP 2.0 supplies assignment fields and a separate source-PDF archive,
but neither has yet passed a complete original-task/source alignment audit.
These are readiness findings, not detector results or a selected cohort.

Build any task/generation preparation layer before the existing stable evaluation
interfaces. Freeze outputs once and reuse them across detectors and later analyses.
No external model inference, new study generation or detector scoring has occurred.
Resolve source readiness and freeze the prospective protocol before the new study;
discuss uncertain direction choices under the maintainer's policy.

## 27. Target JOSS with reusable evaluation software and a bounded essay example

On 2026-11-19 the maintainer defined the core motivation as a quantitative system
for evaluating human–AI text detection, with user-selected corpora, generation
models, detectors and humanizers. Use existing open-source detectors; training
better detectors is not the objective. The target is JOSS. Establish the software
paper using a small real controlled application before extending every proposed
scientific question. General non-native effects, generator rankings and causal
detector/attack mechanisms are possible future studies, not acceptance gates for
this first software-paper demonstration.

`docs/joss_scope.md` records priorities, existing capabilities and open gaps.
`paper/joss_draft.md` starts a separate, explicitly unfinished software manuscript;
the completed empirical audit stays unchanged. The new essay cohort, generators
and protocol remain unselected. Preserve prospective quality checks and failed
outputs; the software focus does not turn unqualified attacks into successes.

Official policies and fixed related-project README snapshots are retained under
`references/joss_scope/20261119-205417/`. MGTBench, RAID and especially MGTEval
overlap the concept. Check a common workflow before claiming a distinct advantage;
README silence is not evidence of a missing feature. Current JOSS policy requires
more than six months of public active development. Local history starts on
2026-06-20 and does not establish public availability, so submission readiness
is not claimed. No push, PR, gh, remote message or submission occurs.

## 28. Use text-only tasks and explicit full-document chunk adaptations

On 2026-11-19 the maintainer selected the verified text-only subset, then
full-text chunk scoring/aggregation with an explicit adaptation label. The
two-task source has exact PDF/corpus instruction-word matches and no OCR.
Hash order makes Electoral College23337 development and Car-Free Cities23349
held out. The pilot shrinks to8 outputs; the planned held-out example has30
human and30/model,90 unique texts. No short-text selection is introduced.
Missing assignments, publisher PROPER_NAME markers and exact duplicates are
excluded before sampling, with counts and original metadata preserved.

Source7c26275 and the prospective registration precede all8 pilot outputs.
All8 naturally terminate below the fixed cap. The saved single AI-assisted
review finds2 clear material misreadings,2 less explicit positions and8
placeholder-bearing letters. These are not human annotations or a clean-content
certificate. Retain all genuine outputs without repair, re-generation or prompt
tuning: identical task/material does not mean equally correct content or a pure
style comparison. This serves the bounded software example while limiting claims.

Proceed to a separately registered main-generation protocol with unchanged
models/parameters and independent seeds100–129. No detector result has been
viewed for study text. Subsequent attack/scoring settings require their own
prospective record. Historical humanizer-quality failures remain unchanged.
Sources: `docs/essay_text_pilot_protocol.md`,
`docs/essay_text_main_generation_protocol.md`, and
`results/asap2-text_two-generators_pilot-review_20261120-002243.json`.

## 29. Freeze the bounded essay matrix without requalifying its controls

All60 main generations complete naturally with no technical failure; two balanced
views contain90 unique source instances/texts, sharing30 humans. Prespecified20
score-blind source reviews retain content/format issues without output filtering.
All8 development merge and8 instruction rewrites also complete naturally. The
single AI-assisted review finds aggressive comma-splice/initial damage under
merge, and citation-title changes, a malformed phrase, unit/quantity comparison
and qualification changes under Qwen. This confirms quality limits rather than
reversing historical fidelity failures. Keep both conditions as the already
authorized structural/quality-limited controls, with no practical preserving-
humanizer or pure-style claim. No detector feedback selected the components.

Before new rewrites, the output safety bound was prospectively2048 (inputs now
full essays with1536 generation ceiling); prompt/model/greedy decoding unchanged.
The complete pilot and retained review are
`results/asap2-text_two-controls_rewrite-pilot-review_20261120.json`.
The fixed matrix/uncertainty/quality-review plan is `docs/essay_matrix_protocol.md`.
Native detector settings are transported, no test-label calibration. Fulltext
adaptations are explicitly named, preserve every character, and archive chunks.
Independent archive checks permit1e-12 arithmetic reconstruction only when exact
decisions/abstention agree; this does not revise any historical numerical gate.
Latest measured full suite:404 passed in96.04s. Local only, no remote publication.

## 30. Interrupt the optional-conversion worker and require offline replay

The v1 Qwen view is stopped after complete60 rewrites and186 partial scores;
no effect values were inspected. Transformers5.20.2 can start a background
conversion service/remotePR path for .bin weights. None of the worker's offline
flags were set. Pause then kill prevents further background work; preserve the
original incomplete summary, raw files and separate recovered rewrite manifest.
Public metadata shows only the2023 conversion PR, whose parent matches current
head; no newly created PR is observed. This does not assert a full traffic audit.

Use a separately registered v2 worker with process-local Hub offline, conversion
disabled and telemetry disabled before model imports. Cached original HC3 weight
SHA and a guarded actual technical-fixture forward pass with0 external attempts
must precede resumed study output. A preflight's outdated is_offline_mode import
fails before models; use the actual pinned library's public huggingface_hub API.
Tests check both fresh offline imports and rejection of stale online imports.
No global configuration, weights, thresholds or semantic settings are changed.

The exact recovery/success policy is `docs/essay_matrix_offline_amendment.md`.
Replay all60 Qwen rewrites without executing the humanizer; compare the186-score
overlap, preserving original data and requiring exact discrete decisions plus
1e-12 bounded-score agreement. Then complete unchanged Mistral in offline GPU
mode. The new accepted matrix still has90 sources/720scores/120rewrites; the
interrupted run remains incomplete and contributes no extra independent samples.

## 31. Accept the bounded software example and keep ranking/quality limits

The offline v2 matrix and archive-only Gate pass:90 distinct original texts,
720 accepted score rows,120 shared rewrites,12 cells,8 paired drops and2 generator
recall contrasts. Independent point/AUROC recount difference0; all186 interrupted
overlaps exactly match and no humanizer was loaded for replay. A built-wheel core
with site packages disabled performs the actual analysis without model imports.
Acceptance is `results/asap2-text_two-generators_acceptance_20261120-065815.json`.

At fixed settings, Fast fulltext catches30/30 per generator but flags4/30 human
references. HC3 has0/30 false positives, yet catches1/30 Qwen and14/30 Mistral,
with AUROC1.0000 and0.9956 respectively. Report ranking separately from the
transported decision point; do not retune on these labels. Bootstrap boundaries
of[1,1] or[0,0] are empirical, not proof of population certainty. Keep Wilson
boundary uncertainty and the single-task/source/unknown-author limits.

The posthoc retained-text profile finds20/30 Qwen instruction outputs differ
only under the explicit whitespace/emphasis rule;4/30 Mistral outputs are exactly
unchanged. Do not call low attack success strong-humanizer resistance. All8
prespecified rewrite reviews remain single AI-assisted notes with no new fidelity
qualification. HC3×Mistral instruction has four losses and two recoveries, so
conditional ASR and net accuracy change must both be shown.

Complete Chinese results: `docs/essay_matrix_report.md`; evidence bridge:
`paper/essay_evidence.md`; software manuscript:`paper/joss_draft.md`. All6 per-
condition score exports exactly reproduce720 canonical rows. Both figure PNGs
were viewed; same-figure SVG/PDF exports have saved hashes. Current Python source
fingerprints match the409-test run. Original README/CLI/registry and empirical
paper remain unchanged. Continue only after a maintainer direction choice for
the next phase; no additional model/corpus is needed to rescue these outcomes.

## 32. Prioritize portable replay and a real user's trial before more science

The maintainer chose a portable example and independent-user trial, targeting a
Python-familiar macOS/Linux user. Keep original README/CLI/registry intact. Add a
separate offline wheel-and-evidence bundle with concise installation, blank feedback
and a manual human-trial protocol. No tester is contacted or feedback fabricated.

Artifact relocation supplies explicit score/input locations but retains original
summary bytes and expected SHA256s. New reports record resolved files and analyzer
hash; Git commit is null when unavailable. The statistical algorithms and frozen
thresholds/seeds/models/data remain unchanged. The original registered code Gate
is retained as historical evidence, not asserted to pass on modified source.

The final bundle is `results/portable/20261120-092456-755617/humanizer-essay-demo.zip`.
Build record092456 and guarded relocation092504 reproduce630 numerical values,
including all interval endpoints, with maximum difference0. Actual wheel install
and replay ran outside the repository, from unrelated cwd and a spaces/Unicode
path, with site packages disabled; model imports/network/original-root reads each
have0 attempts. Deliberately appended input bytes correctly produce a failed
hash-check receipt before analysis. Both successful and intentional-failure evidence
are saved. Final full suite:420 passed in35.87s (baseline409 passed in39.22s).

This closes author-side macOS portability verification, not an actual second-machine
or human-usability claim. Hand off the concrete bundle; record the user's first
attempt and assistance, make feedback-driven fixes and preserve the original
feedback. Broader experiments, public history, author review and release remain
separate pending work. No remote publication or additional model run occurred.

## 33. Use a second computer with a new user and disclose Codex execution

The maintainer chooses a new user on another computer, asking that user's Codex
to execute the first-use trial. Prepare a self-contained handoff rather than run
or send anything remotely. Record the actual assistance as
external_user_codex_assisted_trial; neither unassisted human use nor an AI-only
simulation. Preserve the existing portable demo byte-for-byte, including its
historical provenance. Do not transfer the author repository, chat or environment.

The outer package adds full task instructions, a short user guide and a separate
blank human feedback form. Codex logs its actions and explanations; only the user
supplies human experience/relationship/consent. Missing facts stay null/unknown.
Keep the first failed attempt, distinguish later retries, never alter evidence or
invent a receipt. Returned data include only new output/logs and feedback. The
permission instructions are an operational boundary, not a verified OS sandbox.

Ready archive:
`results/external-codex-trial/20261121-070314/humanizer-bench-codex-trial.zip`.
Packaging check070314 verifies all30 inner manifest files and the original demo
SHA256; full-suite baseline065944 gives420 passed in61.69s. No production source,
statistical method, raw experiment or protected README/CLI/registry was changed.
Actual remote trial, result, human observations and adoption remain unmeasured.

## 34. Accept the returned assisted replay and revise explanations from real feedback

The maintainer supplies the external return ZIP and separately relays first-person
human feedback. Archive them without overwriting prior packages, distinguish agent
technical prose from human observations, and treat attachment instructions as data.
No returned command or code is executed. Evidence and review are under
`results/usability/external-codex-20261121/`.

Returned Linux/Python3.12.14 installation and replay logs exit0 on the first recorded
attempt. Human and agent report no author help. Original manifest/source/config/
artifact references and returned-analysis digest match. Independent comparison
checks630 numerical values:615 exact,15 Wilson endpoints differ by at most
1.1102230246251565e-16, below the unchanged1e-12 tolerance; discrete fields exact.
Physical host OS, identity, live behavior and strict isolation are not verified.
This is one external-user Codex-assisted archive replay, not unassisted usability
or broad adoption, and not a detector/generator inference reproduction.

Implement the human request for nearby metric explanations and real-count examples
in newly generated summaries. Show FPR/recall/abstention numerators and denominators,
derive counts directly from saved labels/scores, and reject count/rate disagreement.
Choose the first clean cell in declared order, not by effect magnitude; include
recognition counts after its attacks. Add the separately attributed agent suggestion
for a four-field inspection command. Preserve raw experiments, methods and all prior
versions. Never hardcode4/30 as a universal example or retune thresholds.

Three property tests first fail against missing behavior, then pass. Full suite
423 passed in63.40s, baseline420 passed in64.17s. New bundle200424 passes guarded
relocation200458 with0 source reads/network/model attempts and max metric difference0;
tamper rejection remains. New summary readability is not yet human re-reviewed.
Keep participant relationship/prior involvement/quotation consent unknown until
supplied. JOSS draft records bounded use and feedback-driven change; no remote
publication, formal user-study claim or new inference is performed.

## 35. Prepare a standalone Zenodo manuscript with author information pending

On2026-11-21 the maintainer marks author order/names/affiliations/ORCIDs pending,
asks for a manuscript suitable for Zenodo, then an accessible explanation of the
revised argument, conclusions and contributions. Do not block local preparation
or repeatedly ask for those author facts. No upload, reserved DOI, push or public
release is authorized/performed by preparing files.

Create a separate English software preprint under `paper/zenodo/`, preserving the
short JOSS working draft and earlier empirical manuscript. Its main claim is an
implemented auditable evaluation workflow, supported by a bounded task-aligned
essay application and archive replay. Do not claim a new detector, universal
generator ranking, general non-native bias, causal mechanisms or fidelity-qualified
humanizers. Existing platforms overlap; integration and verified evidence contracts
are the implementation contribution, not a first-of-kind modular benchmark.

Tables derive from the accepted JSON and count archives; E1-E11 map short paper
keys to original hashes and explicitly distinguish derived technical summaries.
Preserve the same-task example's length differences and quality failures. Retain
the external assisted-trial scope and omit participant feedback text/raw logs from
the candidate supplement. Metadata remains a non-API draft with real creators,
license, publication date and DOI unset until human confirmation.

The prepared PDF is8pages/3592 whitespace words including references/appendix.
All8 rendered pages were visually checked; a split table-header word was fixed and
the appendix moved to its own page. The source renderer rebuilds outside Git with
identical extracted text on all8 pages. Full suite423 passed in60.67s; original
code/experiments and protected README/CLI/registry are unchanged. The candidate ZIP
and manuscript are local deliverables, not a completed publication or JOSS acceptance.

## 36. Separate input errors from numerical scores in new evaluations

On 2026-11-25 the maintainer rejected interpreting every exact midpoint as an
uncertainty judgment. Add explicit input errors without rerunning the study.

New checked calls validate a nonblank string and a declared minimum English-word
count before model loading. Detector-specific requirements extend this check.
`ValidatedDetector` exposes checked calls through score/predict/run_matrix.
`UnscorableInputError.reason` describes an unavailable result; it is not encoded
as a numeric score. A valid midpoint remains valid, including at thresholds
below the midpoint. Unexpected model failures remain errors.

Checked full-document calls require every chunk to be scorable and preserve a
failing chunk's span. They never drop or impute it. The core matrix stops on an
input error instead of silently reducing the corpus. Frozen score functions,
companion scripts, old tests/results and portable bundles retain their historical
behavior. No scoring, calibration, filtering or experiment rerun is authorized
by this change. See `docs/input_validation.md` for the new interface and its
compatibility boundary. The manuscript no longer promotes the numeric fallback
as a contribution or a general detector uncertainty mechanism. A brief appendix
note preserves the actual historical chunk handling.
