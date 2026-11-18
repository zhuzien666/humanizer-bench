# Research findings

## P1 corpus judgment

**Verdict: the raw Alpaca/AG News sample has substantial length confounding.**
The fixed word-histogram probe has held-out accuracy 0.794 versus perplexity's 0.716;
the paired accuracy difference CI is [0.053, 0.108]. It will be replaced by a fixed
joint word/character-length matched corpus before P2. Perplexity AUC remains 0.9101 on
the original sample's exact-word-count matched subset, so the evidence does not support
calling all its separation a length artifact. Genre, topic and common-support selection
remain limitations.

Evidence: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`;
decision: `results/hf-mixed_length+mechanisms_decision_20261117-2055.json`.

## P0 mechanism judgment

**Verdict: the proposed distinction is partly supported.**
Heuristic sentence merging produces 65 correct-to-abstention losses, 69 losses among
judged texts, and 75 corrections. Its 84 new abstentions also include 19 already
incorrect rows; all 84 trigger the sentence-count guard. Perplexity keeps the same
138 abstaining row IDs and suffers only new judged false negatives (39 after merging,
492 after noise). This is operational accounting, with limited causal interpretation.

The same result and decision files contain full transition tables and row IDs.
`docs/p1_report.md` is the report. Noise remains a destructive control; readable
attacks must support practical C1 claims. No claim about realistic humanizer robustness
is confirmed by this checkpoint.

## Fixed P1 corpus

**Validation passed:** `results/hf-matched_length_none_20261117-2100.json` freezes
2,000 examples per class with exact joint word/character-count matching. Both marginal
length distributions have overlap 1 and KS 0; fixed held-out probes have accuracy/AUC
0.5 by construction. `results/hf-matched_validation_none_20261117-2101.json` confirms
4,000 unique source rows and unique text strings, balanced complete pairs, preserved
folds, valid hashes and repeatable loading. The reusable runner configuration is
`scripts/configs/p1_matched.json`.

P1 is complete. Necessary reference downloads were subsequently authorized and completed.
P2 and P3 detection-performance measurements have not been run.

## P2 numerical implementation checkpoint

**Validation failed; further experiment work stopped.**
The float64 toy comparison matches the pinned author analytical functions within
`1.3322676295501878e-15`. The first real passage's local statistic is
`-1.333719331815901`, versus the author function's `-1.3335509300231934` on float32
logits. Absolute difference `0.0001684017927077175` exceeds the fixed `0.0001` tolerance.
Token alignment passes. No tolerance, model or statistic was adjusted after failure.

Arithmetic precision is a possible explanation requiring a separately resumed diagnosis.
This is not evidence of a held-out detection-performance failure or a failed reproduction
of the paper's larger-model settings. Development scoring, threshold calibration and
the P2 performance gate remain unrun; P3 has not started.

Source: `results/hf-matched_fast_detect_gpt_author-validation_20261117-2120.json`.
Report: `docs/p2_report.md`. The protocol remains fail-closed with no accepted
author-conformance artifact.

## Resumed P2 numerical diagnosis

The maintainer authorized further diagnosis with a practical tolerance policy. The
original failed record remains unchanged. On 15 fixed sanity/length probes, repeated
forwards are bitwise identical. The same-logit, same-float64 local/author formula
comparison has maximum error `4.090061622719077e-12`, and the revised 15-case conformance
artifact passes. The old gap is fully reproduced on one captured tensor and is caused
by float32 statistic arithmetic; the first case's numerator error dominates.

Sources: `results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json`
and `results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json`.
No probe rank or fixed-cutoff decisions change. The full P2 experiment below measures
performance and precision impact using unchanged production64 and development-only calibration.

## P2 performance and practical precision impact

**P2 passed.** `results/hf-matched_fast_detect_gpt_clean_20261117-2155.json` records
800 development and 4,000 unchanged test rows. Test accuracy is 0.8715
[0.86075, 0.88125], operational AUC 0.94292375 [0.93552275, 0.94978225], FPR 0.148
and abstention 0.0005. Both preregistered lower bounds exceed chance. The high FPR
(296/2,000 human texts) remains a material scope limitation for actual accusations.

Author32 at either the production64 cutoff or its own development-only cutoff changes
zero hard predictions. Accuracy, FPR and abstention are identical. AUC differs by
0.00000175, paired 95% CI [-0.0000015, 0.0000055]; both counterfactual Gate verdicts pass,
with no materiality flag. Raw ranks do have 17 cross-class inversions, so numerical
identity must not be claimed. Maximum test raw-score difference is 0.0005519337.

`results/hf-matched_fast_detect_gpt_precision-validation_20261117-2159.json` verifies
saved score hashes, cohort identities, development/test/probe disjointness and both
precision decision branches without new inference or threshold fitting.

Use the frozen production64 cutoff `-0.3237347833091946` for later P3 conditions.
This is a calibrated small-surrogate result on the P1 common-support population,
with remaining genre/topic limits. Attack robustness and paper-model reproduction
are not established by this gate.

## P3 development-only attack quality checkpoint

**Readable-attack qualification not approved as-is; full matrix not started.**
The score-blind 32-text pilot saved all 128 outputs in
`results/hf-matched_none_quality-pilot_20261117-2333.rewrites.jsonl`, with complete
configuration and diagnostics in its same-stem JSON. MT changed all 32 texts, but
root judged 12 meaning-changed, 4 uncertain and 16 preserved; only 13 were both
preserved and readable. An independent AI-assisted review identified the same clear
entity/concept failures, with disagreements on two borderline labels. These are
qualitative checks on a small development sample, not human annotations or a
population quality estimate. All 182 MT legs passed truncation/cap/blank checks;
technical termination is insufficient evidence of fidelity.

Synonym substitution changed 0/32 texts. The saved diagnostics contain only 24
candidate positions across 15 texts and 1,308 words, followed by fixed 0.1 sampling.
This tests almost no rewriting and cannot establish detector robustness. Root's
per-row labels and calculated counts are in
`results/hf-matched_none_quality-review_20261117-2340.json`;
`docs/p3_quality_report.md` explains the issues and pending attack-direction choice.
No detector was scored in this pilot and no attack setting was selected on detector
outcomes. The maintainer selected completing P3 followed by a small, separately
specified RAID validation before paper writing.

## C3 current-version archival audit

**Convention mechanism supported with new traceable rates, not the historical
summary's exact combination.**
`results/jfleg_heuristic_tiebreak-audit_20261117-2343.json` and its 900-row score
archive preserve two overlapping JFLEG cohorts. For the first 300 learner
sentences, current heuristic scores abstain on 298/300 (0.9933333333). Inclusive
`>= 0.5` FPR is 298/300; strict `> 0.5` FPR is 0/300. Their paired difference
interval is [0.9833333333, 1.0], 4,000 resamples, seed 0. Both rules have the same
abstention rate. Strict human-only accuracy 1.0 therefore supplies no evidence of
machine-text detection ability.

The old 1.000/0.003 combination is not reconstructed by this audit and lacks a
complete historical archive in the allowed paper evidence. Use the new
current-version numbers rather than importing the sprint's historical summary.
The raw mixed-600-row interval does not preserve source clusters and is not a
primary estimate; independent archive validation supplies its block version.
This is an evidence-completeness check on the original sentence-level design,
not the optional P4 document-level extension. Report: `docs/c3_tiebreak_report.md`.
`results/jfleg_heuristic_tiebreak-audit-validation_20261117-2343.json` independently
verifies all archive identities, counts and row intervals. For the mixed 600-row
view it retains 294 pairs plus 12 singletons and gives source-block difference CI
[0.9883527454242929, 1.0], rather than substituting the original row interval.

## P3 quality upgrade remains an open research decision

The maintainer authorized quality upgrades before main P3 inference. The fixed
quality split in `results/hf-matched_none_quality-split_20261118-0156.json` retains
the original 32 exploration rows and 64 disjoint confirmation rows. No
confirmation attack outputs have been generated or inspected; P1/P2 remain fixed.

Five new exploration configurations are archived with complete rewrites and
per-row reviews: original WordNet rate1, classic MT four-beam, larger MT four-beam,
and two contextual lexical variants. Larger MT improves some original examples
but preserves meaning on only 20/32 and retains six severe errors in the
AI-assisted reviewer labels. The first contextual lexical method changes only
1/32 texts; expansion to matching-POS WordNet senses changes 27/32 with 66 word
edits, but introduces clear wrong-sense substitutions such as sugar -> bread and
product of masses -> intersection of masses. Fluent local context does not
certify semantic fidelity. These are developmental quality findings, not
detector robustness results or population fidelity estimates.

The full P3 matrix and Gate P3 remain unrun. Further readable-attack direction is
being discussed rather than lowering the pre-confirmation screens or tuning on
the 64 rows. Exact sources and limitations are in `docs/p3_upgrade_report.md` and
the corresponding `results/*quality-pilot*.json`/reviews. The archive-only
coverage sensitivity file explicitly distinguishes derived outputs from new
inference. Software checks most recently measured `245 passed in 24.52s`.

## Dedicated T5 paraphraser trial

The authorized single Humarin T5-base ordinary-beam trial is complete and does
not replace MT. Source stem:
`results/hf-matched_none_quality-pilot-humarin-paraphrase_20261118-0300`.
All 32 outputs change lexical tokens. The independent AI-assisted review finds
12/32 meaning-preserved, 27/32 without readability degradation, and nine severe
errors; root's disclosed-order review finds 14/32 preserved and eight severe.
Both are far below the frozen 29/31/zero-severe screen. Predator -> prey and
invented recipe units/ingredients make the no-go decision robust to borderline
label disagreements. Separate labels and the decision are preserved, not merged
into human consensus. No 64-row confirmation output was generated.

Technical audit passes with no cap/blank/EOS failures. The pilot measured
41.93431741700624 seconds; nonload transform mean 1.2253681614683956 seconds/text
implies a conditional 2000-text projection of 40.84560538227985 minutes, not an
executed full run or interval. No detector was scored. Full report:
`docs/p3_paraphrase_report.md`. Software measured `254 passed in 23.92s`.

The maintainer next authorized one stronger local instruction-model trial.
`results/local_none_resource-probe_20261118-0314.json` corrects the earlier
incomplete CPU-only premise: an M5/16-GiB machine supports MPS/MLX GPU access in
approved expanded execution, while restricted execution reported unavailable.
The tiny GPU arithmetic check passes; this is not a language-model result.
The new fixed-model protocol is `docs/p3_instruct_trial_protocol.md`; P1/P2
and the confirmation selection remain frozen.

## Stronger local instruction-model pilot

The single fixed Qwen3-8B 4-bit candidate is technically valid but misses the
original strict screen. Source stem:
`results/hf-matched_none_quality-pilot-qwen3-instruct_20261118-0326`.
Both separately saved AI reviews find meaning preserved 25/32 (required 29),
readability not degraded 31/32, raw readable 30/32, joint strict preservation and
no degradation 24/32, and severe new errors zero. Their meaning labels agree on
30/32 rows; even accepting both disputed cases gives only 26/32. Six shared
minor losses include should -> must, lifelong -> long-time and adding official
to website. There are 30 effective paraphrases, one identical output and one
notation-only change. Zero severe findings does not establish population fidelity
or a separately measured core-preservation endpoint.

All 237 independent technical checks pass, including prompt re-encoding and
raw-output reconstruction from every saved token ID; EOS 32/32, cap/blank zero.
Measured pilot wall time is 84.90143020800315 seconds; nonload mean
2.5232501276859693 seconds/text gives a conditional 2000-text projection of
84.10833758953231 minutes, not a full run or interval. MLX cumulative process
allocation high-water is 4.974767152 GB, not total system RAM or a per-row peak.

The strict failure and separate reviews are retained in `.decision.json`.
Whether to add an explicitly revised, dual-endpoint confirmation for readable
rewriting with minor drift is being discussed before opening the 64 outputs.
There is no silent threshold change, confirmation generation or detector scoring.
P3 and RAID remain unrun; synonym qualification is still unresolved. See
`docs/p3_instruct_report.md` for cases, provenance and claim boundaries.

## Revised dual-endpoint supplementary confirmation

After explicit authorization, the revised protocol was committed as `256a8e2`
before the once-only 64-row run. The same model, prompt, sampler, generation
seed0 and caps remain fixed. Source stem:
`results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420`.
The selected data are the original 64 held-out-for-attack-selection development
AI rows, not the P1 test corpus. The original exploration's strict failure is
unchanged, and the 64 group is now consumed rather than available for retuning.

Root's independently saved review finds 45/64 strict preservation, D0=45/D1=5/
D2=14/DU=0, and 50/64 jointly core-retained and not degraded, below the revised
cross-review joint minimum58. All64 avoid new readability degradation; 61 have
effective rewrites, with identity293 and formatting-only419/687 separated.
Root marks the change from prices in your favor to prices to their advantage
as a severe beneficiary-role change. The individual judgments and full positive
core checks are retained, not averaged into human consensus. The final decision
reconciles the separately saved peer review without modifying either original.

The separate source-first AI review finds strict preserved41/changed22/uncertain1,
grades D0=41/D1=4/D2=17/DU=2, and joint core/no-degradation45/64. The conservative
cross-review joint is45/64<58; strict preserved by both41/64. Even accepting every
eligibility dispute gives at most50/64, so disagreement cannot account for the
failure. Both flag the same severe beneficiary-role change341. Readability and
effective coverage pass; revised fidelity qualification fails and no promotion
to main P3 is made. Changed-only conservative strict/core joint counts40/63 and
44/63; effective-paraphrase-only38/61 and42/61. The labels remain AI-assisted
judgments, not population-level fidelity rates or human consensus.

All520 technical checks pass. Actual wall=154.6343835000007s; nonload mean
2.351709111907894s/text gives a conditional2000-text projection78.39030373026314min
(not a full run or CI, excluding detectors/analysis/load). MLX cumulative
allocation high-water=5.015122068GB, not total system RAM or per-text peak.
The pre- and post-work software checks are `275 passed in 24.37s` and
`275 passed in 24.12s`. No detector outcome was inspected and no full P3/RAID
inference occurred. Detailed cases, scope and decision sources are in
`docs/p3_instruct_dual_confirmation_report.md`.

## First main stress-matrix attempt stops before scoring

The five-condition design was registered before inference in local commit5864598.
The attempted main result is
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+back_translation+synonym+instruct_paraphrase_20261118-0557.json`.
Status is failed, not a measured robustness matrix. Original Marian forward
decoding on AI row29 (15th AI input), a69-token Markdown price table, reaches
512 tokens and produces a comma plus508 hyphens. Input is untruncated; EOS may
be forced at the cap. Complete rows are merge2000/noise2000/MT14, zero detector
scores, and no Qwen calls. Wall time12.567220333992736s.

The strict validation stop and unchanged partial artifacts are retained.
Diagnosis is archive-only, with no retry or cap relaxation:
`results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json`.
The potential revised four-condition route is a pending direction choice,
not a successful Gate or removal of an unfavorable measured detector effect.
See `docs/p3_mt_failure_report.md`.


## Accepted four-control main stress matrix

The maintainer explicitly authorized dropping MT after its pre-score technical
failure, retaining the failure without repair. The replacement0609 registration
was committed before inference (fc74878). The completed main archive has4000
rows,2000length blocks,8000rewrites and60000scores. Its accepted analysis is
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+synonym+instruct_paraphrase-analyzed_20261118-0746.json`;
Gate `results/hf-matched_three-detectors_p3-gate_20261118-074917-570166.json`
passes after reconstructing all points/transitions/precision and checking frozen
paired-CI provenance/shape. CIs were not independently redrawn by the Gate.

**C1 verdict: partial; narrow to quality-limited algorithm-by-intervention
contrasts on the archived population.** Merge drops are0.0725/0.03725/0.0255 for
heuristic/perplexity/Fast, so the original exclusive structural-effect wording
is unsupported. Noise drops are-0.00025/0.3615/0.4235 but it is an unrealistic
humanizer control. Qwen drops-0.00525/0.0865/0.061; PPL-minus-Fast contrast0.0255
has familywise95%CI[0.0085,0.0425]. Eleven of twelve familywise intervals exclude
zero; PPL-minus-Fast under synonym spans zero, which is uncertainty rather than
equivalence. Synonym changes only133/2000texts. No outcome rescinds the failed
fidelity qualifications or establishes a causal linguistic signal.

Main heuristic×merge newly loses537correct decisions (401neutral,136active),
gains247, and net loses290; total neutral increases497, including96already wrong
AI rows. PPL×merge loses150active decisions and gains1, with identical abstention
IDs; Fast loses107and gains5, also with identical abstention IDs. These support
mixed versus judged-error transition accounting, not pure causal explanations.
Full matrices, all12contrasts, transition counts, coverage and numerical caveats
are in `docs/p3_matrix_report.md`, quoting the accepted result only.

The independent main token audit finds no>512input in20000row/condition
observations; reading-window truncation cannot explain these main changes.
Fast float32 at production cutoff flips one noise prediction; its accuracy
difference0.00025 is below the frozen0.001materiality threshold. Its fixed
float32 development cutoff flips none. No numerical review flag remains.
RAID keeps all previously fixed systems,cohort and analysis; no threshold or
attack choice is made from the main effects. Its detector results remain pending.


## Completed RAID transfer and final claim boundary

The fixed 500-source-pair transfer completes 1,000 texts, 2,000 rewrites and
15,000 scores. Its measured source is
`results/raid_three-detectors_declared-controls-analyzed_20261118-091851-758808.json`.
The original automatic Gate correctly stops at its numerical review flag.
Independent diagnosis, explicit adjudication and
`results/raid_three-detectors_post-review-acceptance_20261118-094109-022819.json`
complete the remaining checks and accept registered production64. The original
failed Gate, true flag, 0.001 policy and observations remain unchanged. See
`docs/raid_precision_adjudication.md` for the cause and paired-invariance proof.
The final independent study review finds no point/transition/coverage mismatch.

RAID clean accuracy/FPR/abstention are 0.665/0.198/0.004 for the heuristic,
0.680/0.630/0.001 for perplexity, and 0.858/0.258/0.001 for Fast. Perplexity's
AUROC of 0.93848 coexists with 315/500 human false positives. No RAID calibration
is performed. Only 3/12 familywise direct contrasts exclude zero, all under
noise. Qwen perplexity-minus-Fast is 0.018 with familywise interval [0, 0.037],
which does not confirm separation. The noise contrast changes from -0.062 in
main to +0.040 in RAID: a descriptive reversal, not a between-population test.
Heuristic merging loses 69 active decisions and gains 55, net 14, with no A→U
losses. Its one new neutral input was already incorrect. A general pure-abstention
mechanism is unsupported. Source pairing retains length separation and
asymmetric scoring visibility, as documented in the transfer report.

C1 is partially supported and narrowed to conditional algorithm-by-intervention
contrasts. Strictly equivalent readable-humanizer robustness, a universal ranking
and a causal style-signal account are not established. C2 remains a historical,
single-detector, sentence-level human-only result from one corpus. C3 concerns
this project's neutral-state/tie convention and does not establish machine-text
sensitivity. Optional P4 has not been added.

The finished `paper/paper.md` and `paper/supplement.md` quote archived measurements.
Both figures have source manifests, vector/raster exports and visual checks;
failed layouts remain. Scores, rewrite texts and intermediate statistics support
archive-only reassessment without model reruns. Final software verification:
`367 passed in 22.88s`, exit0, stored in
`results/software_full-suite_20261118-095141-634776.json`.
