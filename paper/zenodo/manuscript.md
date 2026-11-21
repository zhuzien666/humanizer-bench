# humanizer-bench: Auditable evaluation of human-AI text detection

**Software preprint manuscript | 21 November 2026**

Author names, order, affiliations and ORCIDs pending confirmation.

## Abstract

AI-text detectors are often compared using aggregate accuracy, although their usefulness also depends on false accusations of human writers, decision thresholds, input coverage and the quality of transformations applied to machine text. We present humanizer-bench, a Python evaluation library and companion archival workflow for controlled comparisons across corpora, text-generating models, detectors and rewriting conditions. The workflow freezes generation outputs, shares exact transformed inputs across detectors, records individual scores and full-document chunk details, and separates no-evidence decisions from ordinary errors. Saved evidence supports paired uncertainty estimates and subsequent analysis without repeating model inference. A bounded English-essay application uses a recovered writing assignment and reading materials, 30 human reference essays and 30 outputs from each of two local models. Two full-document detector adaptations and three conditions produce 12 result cells, 720 scores and 120 shared transformations. The example exposes a large gap between score ranking and a transported decision threshold, and shows why edit coverage, conditional attack success and net accuracy change must be reported separately. A returned Codex-assisted replay in an external Linux environment reproduced the archived analysis within a pre-existing numerical tolerance. We contribute an inspectable implementation and reusable evidence workflow, not a new detector, a universal model ranking or a qualified meaning-preserving humanizer.

**Keywords:** AI-text detection; reproducible evaluation; research software; false-positive rate; robustness; evidence archives.

## 1. Introduction

Evaluating an AI-text detector involves more than asking whether its accuracy is high on one test set. A detector may falsely accuse human writers, miss a new generator, lose its signal after rewriting, or lack enough evidence to judge a short input. A benchmark can also reward a method for distinguishing genres or lengths rather than authorship. These possibilities call for experiments that preserve what was compared and make later inspection practical.

Our project initially investigated detector robustness and human false positives. The work exposed a recurring operational problem: conclusions depended on corpus construction, visibility limits, threshold conventions, transformation quality and the distinction between a lost detection and a recovered error. Improving the evaluation infrastructure became a separate software contribution. The software accepts existing detectors; training a more accurate detector is outside its purpose.

humanizer-bench supports a controlled workflow in which researchers can change a corpus, generator, detector or transformation while recording the other settings. Its central design objective is an auditable connection between experimental configuration, actual text, individual score and reported comparison. The English-essay experiment in this paper demonstrates that connection using genuine retained outputs. It is deliberately small and does not answer every scientific question the software could support.

## 2. Related software and contribution

MGTBench provides a benchmark framework spanning detection methods, generators and robustness conditions [1]. RAID provides a shared dataset and evaluation resources for robust machine-generated text detection [2]. MGTEval integrates generation, transformations, training and evaluation [3]. Modular components, attack evaluation, bootstrap intervals and prediction exports are therefore established capabilities.

A fixed-source examination of MGTEval found substantial overlap: its evaluator accepts detector instances, supports attack datasets and bootstrap estimates, and saves prediction information. Its inspected export retains a text preview, while complete text can remain in the supplied dataset. We also executed its inspected basic-metrics helper on common synthetic fixtures. This was a component check, not an installed-platform or model-inference comparison [E7]. It provides no basis for a speed or efficacy ranking, or for claiming that another project cannot support a similar workflow.

The contribution here is an implemented combination of explicit contracts: frozen task-generation requests, exact sharing of transformations, operational abstention, incremental failure evidence, complete text/chunk/score archives and hash-checked reconstruction. These contracts are exercised together by a small standard-library evaluation core and companion tools. Their value is a reusable and inspectable workflow. We do not claim a new statistical estimator, detection principle or first general-purpose benchmark.

## 3. Software and evidence workflow

### 3.1 Preparation and four evaluation interfaces

The evaluation core separates four interfaces: a repeatable dataset supplies text, label and source; an attack transforms text; a detector supplies a bounded machine-oriented score; and metric functions summarize labels, predictions and scores. In the laundering threat model used here, transformations affect only machine-labelled examples. Human references remain unchanged. Labels are corpus annotations, not independent certificates of human authorship.

Generation is a preparation step before evaluation. A writing task stores its assignment, required materials and source provenance. A provider callback supplies a complete response. The generation archive records the request, configuration, actual output, hashes and provider details. Verified completed requests can be replayed without calling the provider; retained failures prevent silent automatic retry. Consequently, changing a detector does not regenerate the corpus. Current task preparation requires source material; other writing-task types need explicit preparation.

Within an evaluation matrix, each transformation runs once and its byte-identical outputs are shared across detectors. The companion runner incrementally saves original and transformed texts, source identities, labels, per-condition scores, model configuration, versions, timing and failure status. A partial run remains partial. Complete rewrite archives can be reused without loading the transformation model.

**Workflow:** recover tasks and materials; freeze actual human/model text; transform AI text once; score shared inputs; archive text, chunks and scores; verify identities and reconstruct comparisons. Inference is needed when inputs or models change, but not merely to inspect a different statistic from saved scores.

### 3.2 Scores, decisions and document coverage

Adapters orient scores toward machine text while retaining native model and decision settings. The interface does not make heterogeneous scores comparable as calibrated probabilities. This project reserves score 0.5 for an operational no-evidence state and reports its frequency alongside accuracy and human false-positive rate. At the demonstrated threshold, the strict rule `score > 0.5` counts no-evidence outputs as no accusation. They remain in metric denominators; low false-positive rate alone cannot show that useful decisions were made.

Thresholds are fixed before held-out testing. Different detectors can retain different native decision settings beneath their score wrappers. A new unlabelled input does not trigger test-label-based retuning. A detector may rank examples well while its transported operating point produces poor recall; ranking and thresholded decisions are separate outputs.

The example preserves complete essays using explicitly named full-document adaptations. Each detector's native tokenizer defines nonoverlapping chunks within its 512-token budget. Every original character is covered, and chunk scores are averaged with character-count weights, including neutral chunks. Archives retain character spans, exact chunk text, token counts and native details. This preserves input coverage but does not restore context across chunk boundaries. The resulting scores are adapted methods, not the native published document-level implementations.

### 3.3 Metrics and interpretation

The library reports accuracy, human false-positive rate (FPR), AI recall, precision, F1, AUROC, abstention and uncertainty. FPR divides false AI accusations by the number of human references; recall divides correctly detected machine texts by the number of machine texts. AUROC describes score ranking across operating points. It does not determine performance at the frozen threshold.

Clean-versus-transformed accuracy changes are paired measurements on the same source rows. Their bootstrap uses shared resampled indices, with class-stratified sampling in this example. Comparisons between independent generator responses do not manufacture semantic pairs from equal seed indices. Reported intervals are pointwise and conditional on the fixed task and exchangeable text rows; they are not simultaneous intervals or uncertainty over all writing tasks. Wilson intervals accompany FPR and recall because an empirical bootstrap at a zero-error boundary can be degenerate.

Conditional attack success uses only AI texts detected before transformation as its denominator. It differs from the net change in accuracy: previously missed texts can become detectable. Full transition counts and transformation-quality evidence are therefore retained separately. A fluent output that changes meaning is not certified as a successful meaning-preserving humanizer.

### 3.4 Running and reusing the software

The primary research entry point is the Python API. Users supply component instances and a repeatable dataset to `run_matrix`, with the threshold, uncertainty settings and seed explicit. Companion scripts add provenance and incremental archives. The installed core has no non-standard runtime dependency; model dependencies load lazily when an adapter requires them. Corpus construction and provider execution remain separate from the scoring loop.

For a concrete no-inference entry point, the companion portable demonstration includes the core wheel, immutable input/score/rewrite files, verified analysis scripts and a short tutorial. After installing that local wheel into the example's own `installed` directory, `python3 -I -S trial.py` checks file and text identities, reconstructs chunk aggregates, reanalyzes the scores and compares all selected estimates and interval endpoints with the archived reference. Explicit artifact locations replace lookup paths while retaining original expected hashes; historical provenance is not rewritten.

## 4. A bounded English-essay application

### 4.1 Corpus, generation and controls

ASAP 2.0 supplies source-based essay assignments and human reference writing [4]. We verified two tasks with text-only reading materials, using Electoral College (23337) for development and Car-Free Cities (23349) for held-out demonstration. The main cohort contains 30 human references and 30 independently generated responses from each of Qwen3-8B and Mistral-7B-Instruct-v0.3, run locally through pinned 4-bit MLX checkpoints. There are 90 distinct original texts, not 120: both balanced generator views reuse the same human reference [E2].

Both generators received the recovered assignment and source materials. Generation used temperature 0.7, top-p 0.9 and independent seeds 100-129, with input and output ceilings of 8,192 and 1,536 tokens. All retained main outputs terminated naturally. No output was repaired, regenerated or discarded because of detector results. Archived source/format reviews retain content and formatting problems. Equal assignments do not guarantee equal factual correctness, length or semantic content, and the human and AI texts are not meaning-matched pairs.

Length remains visibly different: median whitespace-word counts are 499 for humans, 547.5 for Qwen and 459 for Mistral. Human quartiles span 378.75-658.5 words, compared with 511-576.25 and 402.5-527.75 for the two generators. Fixed 100-word-bin overlaps are 0.4333 and 0.5333; these bin-dependent descriptions do not establish length equivalence [E11]. No length filtering was introduced after observing detector scores.

We compare a one-model analytic Fast-DetectGPT-style surrogate using distilgpt2 [5] and the pretrained HC3 RoBERTa classifier [6], each with the full-document adaptation above. The surrogate implements a conditional-discrepancy statistic with its own small scoring model; it is not a reproduction of the original paper's model configuration. Its native criterion cutoff is -0.3237347833091946, fixed before this essay test. Both adapted interfaces use threshold 0.5. Full model identifiers, immutable revisions and settings are in the companion provenance files.

Conditions are clean text, sentence merging and Qwen instruction rewriting. The last two are structural and quality-limited controls. Development checks and retained quality reviews found linguistic damage and semantic drift; no new fidelity qualification is asserted. The completed matrix has 12 cells, 720 score records and 120 shared transformations [E1, E3].

### 4.2 Ranking and the transported operating point

Table 1 gives clean outcomes from the saved analysis [E1]. Every row uses 30 human and 30 AI texts. Fast-fulltext detects all AI examples but falsely flags four human references. HC3-fulltext falsely flags none, while detecting only one Qwen response and fourteen Mistral responses. All whole-document abstention rates are zero; neutral chunk fractions are a separate quantity.

| Generator | Detector | Accuracy | FPR (FP/H) | Recall (TP/AI) | AUROC | Abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen | Fast | 0.9333 | 0.1333 (4/30) | 1.0000 (30/30) | 0.9967 | 0.0000 |
| Qwen | HC3 | 0.5167 | 0.0000 (0/30) | 0.0333 (1/30) | 1.0000 | 0.0000 |
| Mistral | Fast | 0.9333 | 0.1333 (4/30) | 1.0000 (30/30) | 0.9933 | 0.0000 |
| Mistral | HC3 | 0.7333 | 0.0000 (0/30) | 0.4667 (14/30) | 0.9956 | 0.0000 |

**Table 1.** Clean outcomes at frozen settings. FP/human and TP/AI give actual numerators and denominators. Human references are shared across generators, so their repeated rates are not independent replications. Fast and HC3 denote the explicitly adapted methods described above.

HC3's Qwen AUROC is 1.0000 although its recall is 1/30. The saved operating-point diagnostic shows that every Qwen AI score exceeds every human score, while most AI scores lie below 0.5 [E4]. This is an observed ranking/decision mismatch under transported settings, not a newly discovered detector principle or a reason to select a threshold using these test labels. Conversely, 0/30 observed human errors does not imply zero population risk: the Wilson 95% upper limit is 0.1135 under the binomial sampling interpretation [E1].

![Figure 1. Fixed-setting FPR and AI recall with Wilson 95% intervals. Human controls are shared; each source contributes 30 texts. Both detector methods are full-document adaptations, and rewriting controls have documented quality limits.](figures/essay_rates.png)

### 4.3 Transformation effects, denominators and quality

Table 2 reports every transformed-cell accuracy change, its paired interval and conditional attack-success count [E1]. A positive drop means lower accuracy after transformation. These within-cell intervals do not directly test differences between detectors or interactions between generators.

| Generator | Detector | Control | Drop (pp) | Paired 95% CI (pp) | Lost / eligible AI |
| --- | --- | --- | ---: | ---: | ---: |
| Qwen | Fast | Merge | 3.33 | [0.00, 8.33] | 2/30 |
| Qwen | Fast | Instruction | 0.00 | [0.00, 0.00] | 0/30 |
| Qwen | HC3 | Merge | 1.67 | [0.00, 5.00] | 1/1 |
| Qwen | HC3 | Instruction | -1.67 | [-5.00, 0.00] | 0/1 |
| Mistral | Fast | Merge | 8.33 | [1.67, 15.00] | 5/30 |
| Mistral | Fast | Instruction | 1.67 | [0.00, 5.00] | 1/30 |
| Mistral | HC3 | Merge | 11.67 | [5.00, 20.00] | 7/14 |
| Mistral | HC3 | Instruction | 3.33 | [-5.00, 11.67] | 4/14 |

**Table 2.** Clean-minus-transformed accuracy in percentage points (pp), pointwise paired bootstrap 95% intervals, and lost detections divided by clean-detected AI. A negative drop means net accuracy increased. A denominator of one is retained visibly rather than summarized as a persuasive percentage.

Sentence merging reduces Mistral-view accuracy by 8.33 pp for Fast-fulltext and 11.67 pp for HC3-fulltext. The associated intervals are [1.67, 15.00] and [5.00, 20.00] pp. These observations are conditional on this task and these control transformations. A controlled mechanism claim would need additional interventions or ablations.

Under instruction rewriting, HC3 loses four previously detected Mistral responses but recovers two previous misses. Conditional attack success is therefore 4/14, while AI detections change from 14 to 12 and balanced-set accuracy drops by 3.33 pp. Reporting only net loss would hide the four successful detection-to-miss transitions. Reporting only conditional success would hide the recoveries [E1, E3].

Attack quality also limits interpretation. A declared post-hoc whitespace/emphasis normalization finds 20/30 Qwen rewrites differing only under that rule; 4/30 Mistral rewrites are exactly unchanged [E5]. These are descriptions of editing, not semantic equivalence scores. Limited measured evasion can result from weak edits. None of these results establishes robustness to a strong, meaning-preserving humanizer.

## 5. Software verification and assisted external replay

Archive validation checks text hashes, source/label identities, complete detector-condition coverage, unchanged human controls, shared rewrites and reconstruction of character-weighted scores. Discrete prediction and abstention states must match exactly. A prior interrupted scoring run was retained separately; its 186 overlapping scores exactly matched the accepted offline replay rather than becoming additional samples [E3]. The current full test baseline measures 423 passes [E9]. Passing tests establishes checked software behavior, not authorship validity.

A guarded author-side macOS replay installs the wheel outside the source checkout in a directory containing spaces and Unicode, disables site packages and blocks model imports, socket operations and reads from the original repository. The revised example reproduces all 630 selected numbers, including interval endpoints, with maximum difference zero. Deliberately altered input is rejected [E6]. This demonstrates archive reuse without model inference; it does not demonstrate cross-hardware regeneration.

An externally returned user-supervised Codex run used Linux x86_64 and Python 3.12.14. First recorded installation and replay exit codes are zero. Our review checks the returned analysis digest, original manifest/configuration references and numerical contents, rather than accepting its pass message alone. Of 630 compared values, 615 are exactly equal and 15 Wilson endpoints differ by at most 1.1102230246251565e-16, within the unchanged absolute tolerance of 1e-12. Selected discrete fields match exactly [E10]. The physical host OS, user identity, live execution and strict isolation were not independently verified.

This is one Codex-assisted first-use report, not unassisted human operation or a controlled usability study. Separately relayed human feedback motivated plain-language metric explanations and count-based examples. Revised summaries display actual numerators and denominators reconstructed from saved rows and checked against the analyzed rates. Three regression properties cover class-specific denominators, abstentions and inconsistent rate/count rejection. The revision was author-verified; recipient review of its readability remains pending. No participant quotation or identity is reproduced here.

## 6. Limitations and intended use

The software can accommodate additional corpora and providers, but the main application covers one held-out essay task, two generators, two adapted detectors and quality-limited controls. Human labels, collection dates, possible source pretraining and author reuse remain limitations. Shared instructions improve task alignment while leaving content, factual accuracy, length and generation-style differences. Character-weighted chunking changes the evaluated detector and loses cross-chunk context. Scores and adapted operating points are not calibrated misconduct probabilities.

The evidence does not establish a general non-native-writer effect, a ranking of generators by inherent detectability, causal detector mechanisms, population-wide false-positive risk or practical meaning-preserving evasion. The earlier local empirical audit remains separate evidence with its original qualifications. It is not silently relabelled as the new task-matched experiment. Broader task coverage, stronger independently reviewed transformations, richer applicability signals and additional user environments are future work.

The intended users are researchers constructing controlled studies and inspecting reusable evidence. The software is not an automatic disciplinary decision system for individual students. Reported errors and no-evidence outcomes should remain visible, and later analyses should preserve rather than erase inconvenient trials or failures.

## 7. Conclusion

humanizer-bench provides a compact evaluation core with an explicit task-to-archive workflow. The bounded application demonstrates why fixed-threshold decisions, ranking, human false positives, editing strength and paired transitions must be interpreted together. The software contribution is the ability to preserve those connections, reconstruct comparisons and revise explanations without rerunning expensive inference. Existing evidence supports that implemented workflow and its bounded use; it does not support universal detector, generator or humanizer claims.

## Availability, status and AI assistance

The prepared companion package includes the portable example, source manuscript, selected machine-readable evidence, provenance index and checksums. No public record or DOI has been created for this manuscript. Authors and affiliations await confirmation, as do manuscript licensing and final human responsibility review. The software's MIT license does not replace third-party dataset terms or determine the manuscript's license. The candidate deposit is not a completed publication.

OpenAI Codex assisted software development, execution, tests, analysis, documentation and drafting. Quality assessments described as AI-assisted are not human annotations. The external replay was executed by Codex under user supervision. The maintainer set research goals and made scope decisions; named human authors must review and accept responsibility before publication. No AI system is listed as an author.

## References

[1] Xinlei He, Xinyue Shen, Zeyuan Chen, Michael Backes, and Yang Zhang. 2024. MGTBench: Benchmarking Machine-Generated Text Detection. Proceedings of the ACM SIGSAC Conference on Computer and Communications Security, 2251-2265. https://doi.org/10.1145/3658644.3670344

[2] Liam Dugan, Alyssa Hwang, Filip Trhlik, Andrew Zhu, Josh Magnus Ludan, Hainiu Xu, Daphne Ippolito, and Chris Callison-Burch. 2024. RAID: A Shared Benchmark for Robust Evaluation of Machine-Generated Text Detectors. Proceedings of ACL, 12463-12492. https://doi.org/10.18653/v1/2024.acl-long.674

[3] MGTEval contributors. MGT-Eval software repository, inspected revision 91cd8d492b7243a5855cccec37e461bfdc1e9d7e. https://github.com/Liyuuuu111/MGT-Eval/tree/91cd8d492b7243a5855cccec37e461bfdc1e9d7e

[4] Scott A. Crossley, Perpetual Baffour, L. Burleigh, and Jules King. 2025. A large-scale corpus for assessing source-based writing quality: ASAP 2.0. Preprint. Creator list follows the deposited manuscript. https://doi.org/10.5281/zenodo.14781349

[5] Guangsheng Bao, Yanbin Zhao, Zhiyang Teng, Linyi Yang, and Yue Zhang. 2024. Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature. International Conference on Learning Representations. https://arxiv.org/abs/2310.05130

[6] Biyang Guo, Xin Zhang, Ziyuan Wang, Minqi Jiang, Jinran Nie, Yuxuan Ding, Jianwei Yue, and Yupeng Wu. 2023. How Close is ChatGPT to Human Experts? Comparison Corpus, Evaluation, and Detection. arXiv:2301.07597. https://doi.org/10.48550/arXiv.2301.07597

## Appendix A. Evidence and reproduction map

Evidence identifiers refer to files copied from the local results archive. The companion `evidence-index.json` maps each identifier to its original repository path, SHA-256 digest and included artifact. They are result sources, not additional independent experiments. Complete source/model settings remain in the portable example's original summaries and input records.

| Key | Role |
| --- | --- |
| E1 | Accepted twelve-cell analysis, paired differences and generator contrasts |
| E2 | Frozen corpus preparation, sample counts and generator settings |
| E3 | Matrix acceptance/validation and interrupted-score replay evidence |
| E4 | Post-hoc fixed operating-point diagnostics; no retuning |
| E5 | Rewrite change profiles and retained quality-review scope |
| E6 | Guarded revised-bundle relocation, summary-count verification |
| E7 | Pinned MGTEval component inspection and common-fixture check |
| E8 | Figure source manifest and prior visual QA |
| E9 | Measured software-test baseline for this manuscript preparation |
| E10 | Redacted numerical review of the externally returned assisted replay |
| E11 | Frozen clean-text length distributions and tokenizer coverage counts |

To inspect the example, extract `humanizer-essay-demo.zip` and follow `START_HERE.md`. Python 3.10 or newer and pip are required. Model weights, an access token, GPU and author-specific paths are unnecessary for archive replay. Human feedback text, conversation contents and participant execution logs are not part of the candidate public supplement; their numerical review is explicitly derived and labelled.
