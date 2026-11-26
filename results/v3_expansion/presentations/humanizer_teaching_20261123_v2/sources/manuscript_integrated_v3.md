# humanizer-bench: Auditable evaluation of human-AI text detection

## Abstract

AI-text detector evaluation depends on operating points, document coverage, and the quality of transformed inputs. We present humanizer-bench, a standard-library Python evaluation core and companion workflow that freezes actual inputs, shares byte-identical transformations, retains chunk-level evidence and operational abstentions, and supports hash-checked analysis without new model inference. A task-aligned application uses source-based English essays from one development task and two held-out tasks, three generator families, and four adapted detectors, yielding 4,800 document scores over 1,200 original or transformed text instances. Thresholds fitted to a 5% empirical development false-positive rate yield Exploring Venus false-positive rates of 18.3% for HC3 and 16.7% for RADAR. At that operating point, extensive paragraph rewriting reduces RADAR recall on Car-Free Cities from 64.4% to 25.0%, while increasing HC3 recall on Gemma outputs in that task from 3.3% to 70.0%. Desklib detects all 180 AI texts per task under each condition at this point, with Car-Free Cities and Venus human false-positive rates of 1.7% and 10.0%, respectively. Document-level abstention is zero throughout the scored test archive. A returned twenty-case rating form labels seven rewrites preserved, eight minor drift, and five major drift, so reduced detection is not treated as fidelity-qualified evasion. Rater-process metadata remain unverified. Nested diagnostics expose ranking–threshold mismatches, aggregation sensitivity, and weak-edit robustness illusions. The contribution is an implemented audit workflow with replayable, task-conditional evidence, not a new detection algorithm or a demonstrated advantage over existing benchmark platforms.

**Keywords** AI-text detection, research software, robustness evaluation, false-positive rate, reproducibility, evidence archives

## 1. Introduction

AI-text detection estimates whether a passage contains statistical evidence of machine generation. Early work visualized generation artifacts to support human inspection, and subsequent experiments showed that decoding choices and excerpt length affect what human and automatic readers can detect [1,2]. The field now includes supervised classifiers trained on human–model comparison corpora, probability-based zero-shot methods, and detectors explicitly trained against paraphrasing [3,4,5,6,7]. These approaches make different assumptions about training data, access to language models, and the evidence available in a passage. A detector score therefore needs an experimental context before it can support a claim about performance.

The practical stakes run in both directions. Missed machine text can undermine an intended authorship-screening task, while a false positive can cast suspicion on genuine human writing. Liang et al. documented substantial false-positive disparities for non-native English essays among the historical tools they examined [8]. Weber-Wulff et al. evaluated educational detection tools by error type and by their responses to translation and obfuscation [9]. These studies motivate population- and condition-specific error reporting. Their findings also make clear why a detector output should not be treated as sufficient evidence of academic misconduct.

### 1.1 The hidden validity traps of aggregate detector benchmarks

Detection performance depends on the text distribution and the transformation applied to it. MGTBench, RAID, MAGE, and MULTITuDE have established evaluation settings spanning multiple methods, generators, domains, languages, and robustness conditions [10,11,12,13]. RAID and MAGE expose failures under changed generation settings or previously unseen sources [11,12]. The relevant scientific question is consequently more specific than which detector has the highest aggregate score. It asks how a defined detector, at a declared operating point, behaves on an identified population of texts under a particular intervention.

Rewriting makes this dependence especially visible. DIPPER demonstrates that substantial paraphrasing can evade several detectors, while also investigating retrieval as a defense [14]. Sadasivan et al. stress-test detection with recursive paraphrasing and relate achievable discrimination to the separation between human and machine text distributions [15]. Editing is not a uniform intervention, however. Beemo distinguishes expert editing from LLM editing and reports different detection outcomes across those settings [16]. Together, this work motivates recording the actual rewritten text, its editing procedure, and its quality instead of treating an instruction such as “humanize this passage” as a reproducible experimental condition.

Ranking and decisions require separate scrutiny. AUROC summarizes discrimination across operating points, whereas recall and human false-positive rate describe decisions at a specified threshold [17]. A detector can rank every machine example above every human example and still miss most machine examples at an unsuitable threshold. More broadly, uncertainty research shows that calibration can degrade under dataset shift [18]. Although this evidence concerns general classification, it motivates testing transported decision rules on held-out writing tasks. Attaining a target empirical development-set FPR does not guarantee that FPR on a new task.

The evidence a detector sees also belongs in the evaluation specification. Excerpt-length effects are established in detection research [2], yet a document-level result additionally depends on tokenization, truncation, chunk boundaries, and score aggregation. A comparison that silently changes those choices changes the implemented detector. Similarly, regenerating a stochastic response for each detector changes the input being compared. These observations motivate explicit input and coverage contracts. We examine truncation and aggregation directly using saved scores.

Finally, a low detection rate after editing is interpretable only alongside evidence about what changed. Paraphrase-evaluation research finds that common automatic metrics can align poorly with human judgments and emphasizes both semantic similarity and lexical divergence [19]. In the neighboring task of summarization, research separately demonstrates the need to evaluate factual consistency with source material [20]. For detector evaluation, editing intensity, similarity, fluency, and meaning preservation should therefore be recorded as separate dimensions. Item-level transitions also matter. A net change can conceal previously detected texts becoming misses and previously missed texts becoming detectable.

### 1.2 Software contracts and empirical findings

We present humanizer-bench, an evaluation library and companion archival workflow that makes these choices inspectable. Its contribution builds on established multi-method benchmarks [10,11] and on broader principles of reproducible machine learning and dataset documentation [21,22]. The software freezes actual generation outputs, shares byte-identical transformations across detectors, retains full-document chunk spans and scores, and records an explicit operational no-evidence state. Partial failures remain visible. Hash-checked archives support reconstructing reported comparisons without repeating model inference.

The software and its applications provide different kinds of evidence. Software contracts specify identities, coverage, decision conventions, failure handling, and the information required for replay. Empirical studies measure what selected detectors actually do under those contracts. Corpus, generator, detector, and transformation remain replaceable research objects. Their interchangeability permits controlled comparisons, but does not make heterogeneous scores calibrated probabilities or remove residual corpus confounding.

### 1.3 Contributions

Our contributions are threefold.

1. **An auditable evaluation workflow.** We provide a standard-library evaluation core and companion archives connecting frozen inputs, shared transformations, complete scoring evidence, explicit abstention, and paired comparisons.
2. **A task-aligned cross-prompt application.** We apply this workflow to source-based English essays, separating development-set operating-point selection from held-out testing and comparing detector behavior across generators and rewriting conditions. The study separates editing intensity and automatic quality proxies from reported meaning and fluency ratings, whose collection process requires separate documentation.
3. **Diagnostic counterexamples and replayable evidence.** Saved item- and chunk-level records support direct examinations of ranking–threshold mismatches, coverage and aggregation choices, weak editing, and bidirectional detection changes. The resulting archive makes alternative summaries testable without regenerating text or rescoring models.

The paper presents the software contracts and task-aligned application before using nested diagnostic archives to examine particular evaluation choices. The reusable contribution is the connection among frozen text identities, chunk evidence, decisions, quality records, and replay checks. The experiments demonstrate why these records matter; they do not establish that this connection is absent from every existing toolkit.

## 2. Related software and auditability contracts

MGTBench provides a common framework for evaluating machine-generated text detectors, including statistical and learned methods [10]. RAID supplies shared human and generated texts together with adversarial and out-of-domain evaluation resources [11]. MAGE and MULTITuDE extend the empirical picture across sources and languages [12,13]. These projects establish that detector evaluation should span more than one source distribution. Modular benchmarking, robustness evaluation, and exporting predictions are not new capabilities introduced here.

**Table 1. Audit contracts and implementation boundaries.** Core and companion responsibilities are separate; this is an implementation map, not a ranking against other platforms. Sources E3,E6–E10,E12–E15.

| Audit contract | Scope boundary | Implemented by | Checkable evidence |
| --- | --- | --- | --- |
| Identical transformed inputs across detectors | A prompt alone does not fix a stochastic output | Core matrix plus frozen companion inputs | Shared outputs and text hashes, E3,E13 |
| Complete chunk spans and aggregation | Coverage does not restore context across chunks | Full-document adapters | Spans, token counts, scores and recount, E9,E13 |
| Explicit operational abstention | Core default and calibrated companion rules differ | Adapter convention and decision analysis | Sentinel counts and denominators, E9,E13 |
| Interrupted work remains incomplete | This is not a transaction guarantee for every plugin | Companion execution and recovery | Retained interrupted and accepted archives, E3 |
| Hash-checked analysis without model inference | External replay covers the historical cohort | Portable replay and archive analyzers | Relocation, tamper check and returned replay, E6,E9,E10 |
| Editing, quality and rating records joined | A valid join does not validate rater provenance or fidelity | Companion quality and rating analysis | Text-hash joins, E12,E15 |

MGTEval is a particularly close software comparison [23]. We inspected its evaluator, attack-success, and quality modules at a fixed source revision and executed its basic-metrics helper on shared synthetic fixtures. The inspected evaluator accepts detector instances, datasets, thresholds, attack datasets, and bootstrap settings. Its export retains item identifiers, labels, scores, decisions, length, and a short text preview. Complete text can also remain in the supplied dataset. Its attack-success calculation conditions on correct-before-attack examples, and a separate module implements quality metrics. These capabilities overlap substantially with our workflow. The component check establishes neither end-to-end platform equivalence nor an accuracy or latency advantage [E7].

Our MGTBench and RAID inspection covered papers and fixed README snapshots, whereas the MGTEval inspection also covered selected source modules. This unequal inspection depth cannot establish comparative feature completeness. We therefore do not rank the platforms or interpret undocumented features as absent. Table 1 instead states the contracts implemented and checked in our own core and companion workflow. The related projects establish the methodological overlap [10,11,23], while our archived checks establish only the behavior of this implementation.

humanizer-bench combines a small embeddable core with companion procedures that connect frozen text, transformations, bounded-input adaptations, decisions, failures, quality evidence, and replay. Executable checks and archived applications evaluate this combination. Neither first-of-kind modularity nor superior detector accuracy, execution speed, or auditability over competing software is established.

## 3. Software architecture and auditability contracts

### 3.1 Four interfaces and frozen shared inputs

The core separates four interfaces. A repeatable Dataset yields text, label, and source identity. An Attack transforms a string. A Detector returns a finite machine-oriented score between zero and one. Metrics summarize labels, scores, and decisions. The laundering threat model transforms only AI-labelled texts. Human references pass through unchanged, so a rewrite comparison does not silently change the human denominator.

Figure 1 summarizes the interfaces and evidence flow.

![Figure 1](figures/figure_1.png)

**Figure 1.** Architecture and evidence flow. Frozen task inputs and actual responses enter the Dataset interface. Transformations are computed once for AI texts and shared across detector backends; human controls and clean AI inputs bypass transformation. The optional full-document adapter retains character spans and chunk scores. Companion instrumentation records text hashes, scores and completion status; partial runs remain incomplete. Offline replay reads a hash-checked archive without new model inference. Dashed connections supply frozen thresholds and separately joined quality records to study analysis. Detector tiles illustrate the application rather than a fixed requirement of the core. Quality joins do not certify fidelity. Sources E3,E9,E12–E14,E18.

Generation precedes the evaluation loop. A task archive fixes the writing assignment, required reading materials, provider request, model settings, and actual response. SHA-256 digests identify the request and returned text. Completed outputs are reused rather than regenerated when a detector changes. Each transformation is computed once, and every detector receives the same transformed bytes. Incremental checkpoints retain completed work and partial failures instead of converting an interrupted run into a complete result. This operationalizes reproducibility and dataset-documentation principles in a specific workflow [21,22].

### 3.2 Document coverage and operational decisions

Each evaluated adapter uses its native tokenizer to construct contiguous, nonoverlapping character spans that fit within a 512-token budget, including required special tokens. Every original character is covered. The archive retains the exact chunk text, character offsets, token counts, underlying scores, and neutral-character fraction. For chunk length l and score s, the document score is the character-weighted arithmetic mean.

$$S(x)=\frac{\sum_{j=1}^{m}l_j s_j}{\sum_{j=1}^{m}l_j}$$

Neutral chunks remain in that mean. If opposing non-neutral evidence averages to exactly 0.5, the implementation stores the raw mean and shifts the decision score one representable floating-point step toward zero. This preserves the strict tie convention without labelling a cancellation of evidence as absence of evidence. A wholly neutral document retains 0.5.

We use 0.5 as an operational no-evidence sentinel, not a calibrated 50% probability or a validated uncertainty estimate. This is an adapter convention, not a universal interpretation of a native detector score. The flagship companion analysis accuses a text only when `score != 0.5 and score > threshold`. This condition applies even when a fitted threshold is below 0.5. The minimal core API uses the strict comparison `score > threshold`, so its default 0.5 operating point has the same no-accusation tie behavior. The companion rule is additionally required for the calibrated study. A custom core-API threshold alone does not implement the companion's sentinel exclusion.

The development human cohort fixes two empirical operating points. `cal_fpr_strict` sets the threshold to the largest of the 60 development scores. `cal_fpr05` uses the 57th ascending score, allowing at most three strict exceedances. Ties are not jittered or interpolated. Full saved floating-point thresholds, rather than display-rounded values, are applied unchanged to held-out tasks [E13].

### 3.3 Paired uncertainty and transition accounting

Human FPR is the number of accused human references divided by all human references. AI recall is the number of accused AI texts divided by all AI texts. Abstention is the fraction of all relevant scores equal to the sentinel. Abstentions remain in the FPR, recall, and accuracy denominators. Wilson 95% intervals accompany binomial rate estimates [24]. AUROC measures ranking, with half credit for ties [17]. Its human–AI comparison pairs share documents, so those pairs are not treated as independent binomial observations.

The companion analysis uses 4,000 class-stratified percentile bootstrap draws with seed 0. Documents are resampled independently within the human and AI label classes. A clean AI original and its transformed counterpart retain the same sampled document identity. Human references are shared within a comparison, not counted as independent replications across generator views. This pairing follows the dependence structure of the experiment [25]; equal seeds across generators do not pair independently generated essays. In pooled summaries, AI rows are resampled together rather than stratified by generator, so the bootstrap mixture can vary across draws. The fitted thresholds remain fixed during resampling. These intervals therefore exclude threshold-fitting, task-selection, model-training, and between-task uncertainty [E13].

For AI texts, Lost counts detection-to-miss transitions and Recovered counts miss-to-detection transitions. Their difference determines net recall change.

$$\Delta\mathrm{Recall}=\frac{\mathrm{Recovered}-\mathrm{Lost}}{N_{\mathrm{AI}}}$$

Conditional attack success divides Lost by the number detected before rewriting. It answers a different question from net recall change. We retain the complete two-by-two transition matrix, including texts that remain missed or remain detected. Throughout this paper, signed empirical changes mean after minus before. The core API's `drop` field instead means clean minus attacked accuracy. Reported intervals are pointwise, conditional on the frozen tasks and exchangeable document rows, and not adjusted for multiple comparisons. Wilson intervals are row-level binomial approximations under that assumption. Student identifiers are unavailable, so possible within-student dependence cannot be modeled. A degenerate empirical bootstrap interval at zero change is not proof that the population effect is exactly zero.

### 3.4 Minimal Python API and offline replay

The following ten-line example exercises the installed standard-library core without loading a model. It illustrates the normal entry point, not the full flagship protocol.

```python
from humanizer_bench.runner import run_matrix
from humanizer_bench.datasets.toy import ToyDataset
from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
from humanizer_bench.detectors.heuristic import HeuristicDetector
results = run_matrix(
    detectors=[HeuristicDetector()], attacks=[SentenceMergeAttack()],
    dataset=ToyDataset(), threshold=0.5, with_ci=True,
    n_bootstrap=4000, ci_seed=0,
)
print(results[0].as_dict())
```

Optional model dependencies load lazily inside the relevant component. Companion scripts add frozen generation, score archives, expanded operating-point analysis, stratified uncertainty, and quality joins. These layers remain explicit so that the capabilities of the ten-line example are not confused with the complete research workflow.

The portable example installs a local wheel and runs `python3 -I -S trial.py`. It checks input identities, reconstructs chunk aggregates, recomputes archived statistics, and compares them with retained references. No generator, rewriter, or detector inference is needed when only the analysis changes. Hash mismatch is a failure, not a request to silently rebuild the input [E6].

## 4. Task-aligned essay study

### 4.1 Prespecified protocol and experimental population

ASAP 2.0 provides source-based writing tasks, reading materials, and human reference essays [26]. We use Electoral College, task 23337, for development and Car-Free Cities, task 23349, and Exploring Venus, task IN3, as held-out grade-ten tasks. The essays come from the publisher's training release. Development and held-out refer to our task partition, not an official test split. Local protocol and authorization records freeze generation, rewriting, quality measures, and scoring before their corresponding execution stages. We call these prespecified local protocols, rather than implying registration with an external public registry. The expansion was motivated by already observed historical results. Held out means excluded from fitting the present development thresholds, not that the whole research program was designed without prior outcome knowledge [E12–E14].

The development set contains 60 human essays used to choose thresholds. Each held-out task has 60 human references and 60 independently generated responses from each of three model families. Thus, there are 120 held-out human originals and 360 AI originals. Applying two transformations to every AI original adds 720 text instances. The resulting 1,200 distinct input hashes yield 4,800 scores from four detectors. Transformed views are paired derivatives, not additional independently authored essays. Human references are shared across generator-specific comparisons [E13]. Human selection retains frozen historical samples and extends them by deterministic hash order from eligible essays. Eligibility requires an available assignment, nonblank text, no publisher PROPER_NAME marker, and exact-text deduplication, without filtering on length, writing quality, or detector score. These exclusions and deterministic sampling define the evaluated population; they do not provide a population-representative sample. Source materials and writing assignments are frozen with the generation requests. The Venus prose transcript was visually corrected from scanned source material before freezing [E12,E17].

The generators are Qwen3-8B, Mistral-7B-Instruct-v0.3, and Gemma-2-9B-it, using pinned local four-bit MLX checkpoints [27,28,29]. All receive the corresponding assignment and recovered reading materials. Generation uses temperature 0.7, top-p 0.9, an 8,192-token input ceiling, and a 1,536-token output ceiling. The Car-Free Cities Qwen and Mistral groups retain the historical responses with seeds 100–129 and add seeds 130–159. All other seed ranges and immutable model revisions are given in Appendix A. Gemma's native end-of-turn token 107 is an explicit stopping condition. Retained token records distinguish stopping from post-hoc editing [E12].

We evaluate a Fast-DetectGPT-style analytic surrogate with distilgpt2, the HC3 RoBERTa classifier, RADAR-Vicuna-7B, and Desklib's DeBERTa-based detector [3,4,6,30]. Hereafter Fast denotes this one-model distilgpt2 analytic surrogate, not the original Fast-DetectGPT configuration. Its sigmoid wrapper and frozen criterion cutoff define the reported score. The generator reports identify model families; the actual instruction checkpoints, four-bit conversions, and revisions are specified in Appendix A, rather than inferred from the family papers. All four methods use the named full-document adaptation in Section 3.2. The native Falcon model pair for Binoculars was not selected because the installed MLX loader lacked the required original Falcon architecture. Desklib was selected before held-out scoring. No substitute Falcon family is presented as a Binoculars reproduction [7;E17].

The structural control, `sentence_merge`, greedily joins adjacent sentence pairs at merge rate 1.0, removes terminal sentence punctuation, inserts a comma, and lowercases the next initial character. It can damage grammar and is not a fidelity-certified humanizer. Its median whitespace-token dissimilarity is 0.0408. The strong-edit control, `v2b`, uses Llama-3.1-8B-Instruct across generator families, with one prose paragraph per fresh call [31]. It preserves structural spans and paragraph delimiters, uses temperature 0.7 and top-p 0.9, and allows at most 1,024 output tokens per paragraph. The exact raw paragraph outputs are concatenated without cleanup. All 360 rewrites remain in analysis, including those that violate a quality or length criterion. None is unchanged or format-only under the declared normalization. Median dissimilarity is 0.5900, with interquartile range 0.5432–0.6441. Dissimilarity is one minus the Python SequenceMatcher ratio on whitespace-token sequences, with autojunk disabled. Format-only means that removing literal Markdown ** from both strings leaves identical whitespace-token sequences; exact unchanged strings are counted separately. The engineering effective-edit rule requires a non-unchanged, non-format-only output, dissimilarity at least 0.15, and rewritten/original whitespace-word ratio in [0.8,1.2]. It is met by 284/360 (78.9%); the remainder exceed the allowed word-count ratio, rather than failing to edit. This rule measures editing coverage, not factual fidelity [E12].

Three-axis audits keep editing intensity, semantic similarity, and language-model fluency separate. We use all-MiniLM-L6-v2 with complete nonoverlapping chunk coverage and token-weighted document embeddings, following the distinction between the MiniLM architecture, the sentence-embedding method, and the actual checkpoint [32,33,34]. Pythia-160m-deduped scores every eligible token for mean negative log likelihood and perplexity, with sliding context when necessary [35]. Delta perplexity means rewritten minus original. The v2b median cosine is 0.9656 and median delta perplexity is +3.74. These are descriptive proxies, not acceptance filters. The full-document embedding aggregation is our coverage adaptation, not a fidelity criterion validated by the cited architecture or sentence-embedding papers. A fixed hash-based selection made before main rewriting and held-out detector scoring identifies the 20 cases in the masked review package [E12,E15].

### 4.2 Cross-prompt transport of development operating points

Table A1 and Figure 2 show that development-set FPR control does not transfer uniformly across writing tasks. At the default 0.5 threshold, RADAR accuses 17/60 (28.3%) development humans, while Desklib accuses 6/60 (10.0%). The strict point yields 0/60, and the 5% point yields 3/60 for each detector. Fitting does not necessarily reduce FPR relative to the default: HC3 moves from 0/60 at the default to 3/60 at the 5% point. The fitted thresholds enforce development exceedance counts, not an improvement over every native operating point. These are fitted counts, not estimates from an independent validation sample [E13].

On Exploring Venus, the 5%-development point produces 11/60 (18.3%) for HC3 and 10/60 (16.7%) for RADAR. Their strict-point counts are 8/60 (13.3%) and 7/60 (11.7%). Fast and Desklib yield 0/60 (0.0%) and 1/60 (1.7%) at the strict point, and 2/60 (3.3%) and 6/60 (10.0%) at FPR05. The between-task pattern is therefore detector-specific. A frozen threshold makes transport measurable, but is not itself a guarantee of population error control. FPR05 denotes a common empirical development target, not a common held-out FPR. Recall differences between detectors at that label must therefore be read beside the task-specific FPRs, not as an equal-test-error ranking.

![Figure 2](figures/figure_2.png)

**Figure 2.** Human false-positive rates under default and development-frozen working points. Each split has 60 human essays. Points and Wilson 95% intervals are retained from the archived statistics. Strict and FPR05 have zero and three development exceedances, respectively; these fitted counts do not guarantee corresponding held-out rates. Shared humans are shown once per split, and human abstention is 0/60 throughout. The common 0–50% viewport contains every interval. Complete thresholds and counts appear in Table A1. Sources E13,E18.

### 4.3 Strong rewriting under frozen operating points

At FPR05, RADAR detects 116/180 (64.4%) clean AI texts in Car-Free Cities and 45/180 (25.0%) after v2b rewriting. The recall change is -39.4 pp (95% CI -47.2 to -31.7), comprising 76 losses and 5 recoveries. At the strict point, v2b recall is 8/180 (4.4%). RADAR's higher default-threshold recall coexists with human FPRs of 10/60 (16.7%) on Car-Free Cities and 18/60 (30.0%) on Venus. These are detector responses to the retained rewriting intervention at specified operating points. Because semantic drift is documented and most outputs have no returned meaning label, lower recall is not an estimate of successful meaning-preserving evasion [E13,E15].

HC3 shows the opposite direction for Gemma. Clean AUROC is 0.2636 on Car-Free Cities and 0.1936 on Venus. At FPR05, Gemma recall changes from 2/60 (3.3%) to 42/60 (70.0%) on the former, and from 0/60 (0.0%) to 27/60 (45.0%) on the latter. The same Llama rewriter can therefore expose texts that the detector originally missed. The records establish rewrite-associated reversals. They do not isolate whether the cause is a model-family signature, formatting, local phrasing, or another correlated change.

Pooling generators can hide those movements. On Venus, HC3 loses 40 clean detections and recovers 35 misses. Its small net recall change, -2.8 pp (95% CI -12.2 to +6.7), combines large transitions in both directions. Table 2 reports pooled uncertainty, while Table A2 and Table A3 retain generator-specific comparisons. Figure 3 places rewritten recall beside actual test FPR, and Figure 4 separates score ranking from frozen-threshold behavior [E13].

**Table 2. Pooled rewrite effects at the development-frozen FPR05 point.** Human FP is out of 60 and AI TP is out of 180. Recall intervals are Wilson 95% intervals in percent; Delta is v2b minus clean recall in percentage points with paired bootstrap 95% intervals (4,000 draws, seed 0). Human FP counts are copied from the same task and operating point in Table A1. FPR05 is a common development target, not a matched held-out FPR. Abstention is 0/240 in every row. Sources E13.

| Task | Detector | Human FP | Clean TP [95% CI] | v2b TP [95% CI] | Delta pp [95% CI] |
| --- | --- | --- | --- | --- | --- |
| Cars | Fast | 5/60 | 179/180 [96.9, 99.9] | 165/180 [86.7, 94.9] | -7.8 [-12.2, -3.9] |
| Cars | HC3 | 2/60 | 114/180 [56.1, 70.0] | 153/180 [79.1, 89.5] | +21.7 [+14.4, +28.9] |
| Cars | RADAR | 1/60 | 116/180 [57.2, 71.1] | 45/180 [19.2, 31.8] | -39.4 [-47.2, -31.7] |
| Cars | Desklib | 1/60 | 180/180 [97.9, 100.0] | 180/180 [97.9, 100.0] | +0.0 [+0.0, +0.0] |
| Venus | Fast | 2/60 | 177/180 [95.2, 99.4] | 175/180 [93.7, 98.8] | -1.1 [-4.4, +2.2] |
| Venus | HC3 | 11/60 | 100/180 [48.3, 62.6] | 95/180 [45.5, 59.9] | -2.8 [-12.2, +6.7] |
| Venus | RADAR | 10/60 | 180/180 [97.9, 100.0] | 169/180 [89.4, 96.6] | -6.1 [-10.0, -2.8] |
| Venus | Desklib | 6/60 | 180/180 [97.9, 100.0] | 180/180 [97.9, 100.0] | +0.0 [+0.0, +0.0] |
At FPR05, Desklib detects all 180 AI texts in each task under all three conditions. Pooled AUROC across these conditions ranges from 0.9998 to 1.0000. At the strict point, its clean recall is 177/180 (98.3%) on Car-Free Cities and 180/180 (100.0%) on Venus. Car-Free Cities merge recall is 174/180 (96.7%), its lowest strict-point recall across the retained conditions. Test human FPR remains as reported in Table A1 [E13]. Desklib is therefore a strong positive detection result on this archive, not evidence that every detector fails under rewriting. Its empirical zero misses do not establish population-perfect detection, and its degenerate paired bootstrap interval reflects the absence of observed transitions, not certainty about unseen texts.

![Figure 3](figures/figure_3.png)

**Figure 3.** Recall after v2b rewriting against actual held-out human FPR. Filled circles use Default and open squares use development-frozen Strict; the omitted FPR05 results remain in Table 2 and Table A1. Each task has 60 shared human references and 180 AI rewrites pooled across Qwen, Mistral and Gemma. Horizontal and vertical bars are marginal Wilson 95% intervals for FPR and recall, not joint regions or an ROC curve. Abstention is 0/240 at each setting. Retained rewrites are not filtered for favorable scores or certified fidelity. Sources E13,E18.

![Figure 4](figures/figure_4.png)

**Figure 4.** Pooled AUROC before transformation (Clean), after sentence merging (Merge), and after paragraph rewriting (v2b). Each task contains 60 human references and 180 AI texts pooled across three generators. Error bars are the archived class-stratified percentile bootstrap 95% intervals (4,000 draws, seed 0). The vertical axis starts at the chance-ranking value 0.5 and contains every complete interval. Whole-document abstention is 0/240. Ranking is distinct from frozen-threshold recall; marginal interval overlap is not a paired significance test. Sources E13,E18.

### 4.4 Returned ratings of rewrite meaning and fluency

The reviewer package contains exact source–rewrite pairs identified only by opaque case numbers, without generator identity, request seeds, detector scores, or automatic quality metadata. A completed form was subsequently supplied by the maintainer and joined to the frozen hashes. The archive establishes how the package was masked, but not who completed the form, how many raters participated, their expertise or independence, whether AI assistance was used, or whether masking was maintained during rating. We therefore analyze the entries as returned assessments, not an independently validated human-annotation study. Twenty rows mean twenty cases, not twenty raters [E15].

The returned ratings classify 7/20 (35.0%) as preserved, 8/20 (40.0%) as minor drift, and 5/20 (25.0%) as major drift. Median fluency is 4/5 in every meaning group. The median cosine is 0.9665 for preserved cases, 0.9688 for minor drift, and 0.9521 for major drift. Conditional on these returned assessments, high cosine and high reported fluency can coexist with marked content changes. The small group medians do not establish a calibrated relationship between cosine and fidelity, nor validate the rating labels themselves [E15]. This complements prior evidence on paraphrase metrics and factual consistency [19,20].

Figure 5 compares absolute score changes with editing amount and the returned fluency labels.

![Figure 5](figures/figure_5.png)

**Figure 5.** Absolute detector-score change versus token dissimilarity and returned fluency for the same 20 v2b cases. Rows identify HC3 and RADAR; colors and shapes identify the source generator. The ordinate is |score(v2b) − score(clean)|, not a change in authorship probability. Both columns within each row share a scale; row scales differ as labelled. No jitter or fitted trend is used. Seventeen cases have fluency 4/5. These descriptive views do not establish statistical independence, zero correlation or causality, and do not validate score change as a fidelity proxy. Repeated views do not increase the case count. Sources E15,E18.

The figure is descriptive: similar editing amounts or fluency labels can accompany different score changes. It does not establish independence between these variables.

The case notes identify concrete content changes. Case 017 adds a Copenhagen example that is absent from its original. Case 016 introduces congestion-pricing and low-emission-zone claims. Case 019 recasts a reference to the evening star as a high-altitude balloon flight. These cases were rated major drift. Case 020, rated preserved but less fluent, begins with a stray refusal-like instruction artifact despite cosine 0.9683. The latter separates a reported meaning label from an output-format defect rather than reclassifying the returned rating after seeing it. No case was removed and no returned rating altered to improve a detection or fidelity result [E15].

## 5. Diagnostic counterexamples

The historical diagnostics below use an earlier Car-Free Cities archive nested within the expanded cohort; Section 5.2 additionally distinguishes a comparison from the expanded archive. It contains 30 human originals and 30 responses from each of Qwen and Mistral, two detectors, and three conditions, yielding 720 archived score rows. The historical instruction rewrite is a different Qwen-based intervention, not v2b. All diagnostics reanalyze saved texts, chunks, and scores without new detector inference. The historical subset is explicitly identified rather than presented as an independent replication of the expanded study [E1–E5,E16].

### 5.1 Reading AUROC without an operating point

For clean HC3–Qwen text, AUROC is 1.0000. The highest human score is 0.0064, below the lowest AI score of 0.0221. Nevertheless, the fixed 0.5 threshold detects only 1/30 (3.3%), with human FPR 0/30 (0.0%) and abstention 0/60. The detector ranks this sample perfectly while its frozen decisions miss most AI examples. Figure A1 in the appendix makes the gap visible, with development-derived thresholds overlaid only as post-hoc references. This is a concrete archived instance of the established distinction between discrimination and a decision threshold, not a new property of AUROC [17;E4].

### 5.2 Truncation and aggregation choices

Native-tokenizer coverage checks on the historical cohort find that 21/30 human essays, 30/30 Qwen responses, and 21/30 Mistral responses require multiple chunks. First-chunk evaluation therefore discards content for much of that cohort [E11]. The expanded archive also permits direct first-chunk versus full-document comparisons without a new scoring run. Figure A2 fixes the task to Car-Free Cities and generator to Mistral, retaining clean, merged and v2b conditions and human-FPR controls for Fast and RADAR.

For RADAR-v2b, first-chunk recall is 32/60 (53.3%), compared with 49/60 (81.7%) under character-weighted full-document aggregation. The +28.3 pp difference has a paired bootstrap 95% interval of [16.7,40.0] pp (4,000 draws, seed 0). This is the largest observed recall gap among 72 expanded task–detector–generator–condition cells, selected post hoc to illustrate possible sensitivity. It is not a typical effect or evidence of uniform full-document superiority, and its pointwise interval is not selection-adjusted [E13,E18]. The full-document adapter still cannot restore context across chunks.

Aggregation sensitivity is not limited to truncation. On historical clean HC3–Qwen scores, replacing the character-weighted mean with the maximum changes detections from 1/30 to 27/30 at 0.5, while human FP stays 0/30. The same alternative doubles Fast human FP from 4/30 to 8/30. These are post-hoc sensitivity checks, not newly selected preferred configurations; complete historical aggregation records remain in the local archive [E16].

### 5.3 Weak edits and item-level instability

The historical same-model greedy Qwen rewrite leaves 20/30 Qwen responses equivalent after removing literal Markdown `**` and comparing whitespace tokens. Fast detects all 30 before and after that intervention, with human FPR 4/30 and abstention 0/60. Its zero net loss therefore does not establish resistance to the stronger cross-family edits in Section 4. The complete item-level records remain available for auditing this weak-edit control [E5,E16].

**Case anatomy.** In historical Mistral row 54, deleting the leading token `Title:` is the only whitespace-token edit. Its dissimilarity is 0.11%, while HC3's document score changes from 0.9917 to 0.1106. Row 31 removes a title line and changes from 0.0694 to 0.9952. The saved token boundaries and per-chunk scores allow the entire adapter response to be inspected, including changes to chunking. These observations establish sensitivity to the recorded edits, not a clean causal ablation of an internal detector feature [E16].

Task alignment also leaves surface differences. Historical median whitespace-word counts are 499 for humans, 547.5 for Qwen, and 459 for Mistral. Median sentence-length coefficients of variation are 0.4593, 0.2931, and 0.3626. The archive retains these confounder profiles rather than treating a shared assignment as a style-matched experiment. Human essay ASAP2:5420707 contains conspicuous misspellings and colloquial phrasing, yet Fast scores it 0.5576 at the unchanged threshold. That item is a counterexample to explaining every false accusation by polished or uniformly formal prose, not proof of a general spelling mechanism [E11,E16].

## 6. Software verification and reproducibility

The current repository suite records 423 passing tests. The archived expansion checks separately record 17 corpus/rewrite contracts, 9 preflight contracts, and 8 execution contracts, totaling 34 checks. Those regression suites include existing model-backed technical fixtures. They are not new generation or detector experiments on study texts [E9,E14].

Historical parity checks align 150 unique overlapping inputs and 300 unique new detector scores with 480 repeated historical archive-view rows. The maximum score difference is 0.0, and default decisions, abstention, chunk identity, and neutral-character fractions agree exactly. Repeated historical rows arise from shared controls and overlapping views, not additional observations [E14]. Figure A3 compares the nested historical and expanded Qwen/Mistral views without introducing Gemma into the historical subset.

The underlying archive-only recount checks all 4,800 score records, 7547 chunk records, 504 statistical cells, and 672 paired point effects and transition matrices. It reconstructs the document scores with maximum discrepancy 0.0 and independently recomputes the eight pooled FPR05 strong-rewrite recall intervals. All twenty returned rating joins are checked against their raw quality and detector records. The integrated figures retain their selected source artwork; a separate integration check verifies source hashes, retained table values and cross-references [E9,E18].

The original portable essay example provides a distinct reproducibility check. An author-side relocated macOS installation reproduces 630 selected estimates and endpoints with maximum difference 0.0, while guards record no model-import, network, or original-repository-read attempt. Deliberate tampering is rejected [E6]. A separately returned Codex-assisted Linux replay matches 615 of 630 numbers exactly. The other 15 are Wilson endpoints, with maximum difference 1.1102230246251565e-16, within the frozen tolerance 1e-12. Selected discrete fields match exactly [E10].

These checks concern archive analysis. The external replay covers the earlier portable cohort, not fresh inference for the flagship experiment. The returned execution environment is recorded, while the physical host and strict isolation were not independently observed. A proposed multi-platform workflow remains unexecuted remotely. The manuscript claims local and returned assisted replay evidence, not a completed public CI campaign.

The four detector stages take 2,316.3 seconds in their retained execution receipts. This sum includes historical-gate scoring and checkpoint reuse, and excludes preparation and later analysis. It is an implementation resource record, not a controlled speed benchmark against other software [E17].

## 7. Limitations and intended use

The implemented audit contracts do not establish generalization beyond the evaluated tasks and populations. The core API and companion procedures also have distinct responsibilities; the minimal core does not automatically enforce every study-specific contract. Pointwise conditional intervals do not provide multiplicity-controlled conclusions or population FPR guarantees.

Same-task generation improves assignment alignment but does not match human and AI writing on correctness, ability, length, or content. Task identity changes the writing population and source material together; observed cross-task differences do not isolate the wording of the prompt as a causal factor. Historical outputs retained in the expanded cohort also mean the study is not an entirely fresh external validation. Potential overlap of source material or essays with model pretraining and detector-training data was not exhaustively audited. Full-document chunking preserves coverage without restoring context across chunks. Model quantization, proxy scoring, software versions, and the deliberately explicit adaptation are part of each evaluated method.

The returned-rating audit is descriptive. Hash-based score-blind selection avoids selection by a detector outcome, but unverified rater-process information prevents treating these labels as independently established human ground truth. These twenty cases support neither a validated population fidelity estimate nor inter-rater agreement. Rater provenance, expertise, masking, and any assistance require author confirmation before stronger annotation claims. More generally, rewrite-associated score changes do not establish internal mechanisms. The evidence does not demonstrate a universal generator ranking, a general non-native-writer effect, or successful meaning-preserving evasion across all edited outputs.

The intended use is research evaluation and inspection of aggregate and item-level evidence. A detector output should not serve as the sole basis for accusing a student of misconduct. Dataset labels are retained corpus annotations, not an independent forensic certification of every author's process. Operational abstention is a workflow convention and must remain visible even when an empirical cohort happens to produce no whole-document abstentions.

Third-party assets retain their own terms. The pinned RADAR model card states a non-commercial restriction inherited from its Vicuna source. Desklib's pinned card declares MIT licensing. The ASAP 2.0 distributor README declares CC BY 4.0 for its dataset, while recovered reading materials and any underlying source works must be checked separately before redistribution. The core software's MIT license does not override model, corpus, source-material, or manuscript terms. A deposit should provide permitted evidence and acquisition instructions rather than assume that model weights or all source texts can be relicensed with the code [26,30;E17].

## 8. Conclusion and availability

humanizer-bench connects experimental configuration to actual text, chunk-level evidence, item scores, decisions, and replayable comparisons. In the task-aligned essay application, development-derived thresholds yield different observed human FPRs across tasks, and rewriting changes detector responses in different directions across the selected generators. Desklib retains high recall on these inputs. High embedding similarity coexists with semantic drift in the returned ratings, subject to the provenance limits of that form. The nested counterexamples show how ranking summaries, incomplete coverage, aggregation choices, or weak edits can support an incomplete interpretation of otherwise correctly calculated scores. The software makes those dependencies inspectable without requiring a new detector or repeated inference for every analysis.

This software-and-evidence manuscript is prepared for local review before any deposit or submission. The local companion retains the manuscript source, full table and case-level records, figure provenance, numbered reference mapping, immutable evidence index, and verification records. Appendix tables contain the precision and configuration needed to interpret the main results; long file listings, historical aggregation tables and the full twenty-case rating ledger remain local rather than being reproduced in the paper. The earlier portable demonstration provides the no-inference replay entry point described in Section 3.4. The portable replay covers the historical example; the flagship archive recount is a separate analysis. A public deposit must identify the released software version and provide stable links to the permission-cleared evidence and analysis entry points. Model weights and source materials remain subject to their own terms.

### AI assistance and human responsibility

OpenAI Codex assisted software development, execution, verification, analysis, documentation, and manuscript preparation. The external replay used Codex under user supervision. The twenty meaning and fluency entries in Section 4.4 were supplied in a completed review form and joined by the analysis script. The script did not generate those labels, but that fact alone does not establish how they were produced. The present archive does not independently verify a human rater process or the absence of AI assistance. Earlier AI-assisted quality reviews are separate evidence and are not relabelled as human annotations. Human authors must review the manuscript and accept responsibility for its claims and release. No AI system is an author.

## References

[1] Sebastian Gehrmann, Hendrik Strobelt, and Alexander M. Rush. 2019. GLTR: Statistical Detection and Visualization of Generated Text. Proceedings of ACL: System Demonstrations, 111–116. [Source](https://doi.org/10.18653/v1/P19-3019)

[2] Daphne Ippolito, Daniel Duckworth, Chris Callison-Burch, and Douglas Eck. 2020. Automatic Detection of Generated Text is Easiest when Humans are Fooled. Proceedings of ACL, 1808–1822. [Source](https://doi.org/10.18653/v1/2020.acl-main.164)

[3] Guangsheng Bao, Yanbin Zhao, Zhiyang Teng, Linyi Yang, and Yue Zhang. 2024. Fast-DetectGPT: Efficient Zero-Shot Detection of Machine-Generated Text via Conditional Probability Curvature. International Conference on Learning Representations. [Source](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6b8c6f846c3575e1d1ad496abea28826-Abstract-Conference.html)

[4] Biyang Guo, Xin Zhang, Ziyuan Wang, Minqi Jiang, Jinran Nie, Yuxuan Ding, Jianwei Yue, and Yupeng Wu. 2023. How Close is ChatGPT to Human Experts? Comparison Corpus, Evaluation, and Detection. arXiv preprint arXiv:2301.07597v1. [Source](https://arxiv.org/abs/2301.07597v1)

[5] Eric Mitchell, Yoonho Lee, Alexander Khazatsky, Christopher D. Manning, and Chelsea Finn. 2023. DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature. Proceedings of ICML, PMLR 202, 24950–24962. [Source](https://proceedings.mlr.press/v202/mitchell23a.html)

[6] Xiaomeng Hu, Pin-Yu Chen, and Tsung-Yi Ho. 2023. RADAR: Robust AI-Text Detection via Adversarial Learning. Advances in Neural Information Processing Systems 36, 15077–15095. [Source](https://doi.org/10.52202/075280-0662)

[7] Abhimanyu Hans, Avi Schwarzschild, Valeriia Cherepanova, Hamid Kazemi, Aniruddha Saha, Micah Goldblum, Jonas Geiping, and Tom Goldstein. 2024. Spotting LLMs With Binoculars: Zero-Shot Detection of Machine-Generated Text. Proceedings of ICML, PMLR 235, 17519–17537. [Source](https://proceedings.mlr.press/v235/hans24a.html)

[8] Weixin Liang, Mert Yuksekgonul, Yining Mao, Eric Wu, and James Zou. 2023. GPT detectors are biased against non-native English writers. Patterns 4(7), 100779. [Source](https://doi.org/10.1016/j.patter.2023.100779)

[9] Debora Weber-Wulff, Alla Anohina-Naumeca, Sonja Bjelobaba, Tomáš Foltýnek, Jean Guerrero-Dib, Olumide Popoola, Petr Šigut, and Lorna Waddington. 2023. Testing of detection tools for AI-generated text. International Journal for Educational Integrity 19, 26. [Source](https://doi.org/10.1007/s40979-023-00146-z)

[10] Xinlei He, Xinyue Shen, Zeyuan Chen, Michael Backes, and Yang Zhang. 2024. MGTBench: Benchmarking Machine-Generated Text Detection. Proceedings of the ACM SIGSAC Conference on Computer and Communications Security, 2251–2265. [Source](https://arxiv.org/abs/2303.14822v3)

[11] Liam Dugan, Alyssa Hwang, Filip Trhlík, Andrew Zhu, Josh Magnus Ludan, Hainiu Xu, Daphne Ippolito, and Chris Callison-Burch. 2024. RAID: A Shared Benchmark for Robust Evaluation of Machine-Generated Text Detectors. Proceedings of ACL, 12463–12492. [Source](https://doi.org/10.18653/v1/2024.acl-long.674)

[12] Yafu Li, Qintong Li, Leyang Cui, Wei Bi, Zhilin Wang, Longyue Wang, et al. 2024. MAGE: Machine-generated Text Detection in the Wild. Proceedings of ACL, 36–53. [Source](https://doi.org/10.18653/v1/2024.acl-long.3)

[13] Dominik Macko, Robert Moro, Adaku Uchendu, Jason Lucas, Michiharu Yamashita, Matúš Pikuliak, et al. 2023. MULTITuDE: Large-Scale Multilingual Machine-Generated Text Detection Benchmark. Proceedings of EMNLP, 9960–9987. [Source](https://doi.org/10.18653/v1/2023.emnlp-main.616)

[14] Kalpesh Krishna, Yixiao Song, Marzena Karpinska, John Wieting, and Mohit Iyyer. 2023. Paraphrasing evades detectors of AI-generated text, but retrieval is an effective defense. Advances in Neural Information Processing Systems 36, 27469–27500. [Source](https://doi.org/10.52202/075280-1195)

[15] Vinu Sankar Sadasivan, Aounon Kumar, Sriram Balasubramanian, Wenxiao Wang, and Soheil Feizi. 2025. Can AI-Generated Text be Reliably Detected? Stress Testing AI Text Detectors Under Various Attacks. Transactions on Machine Learning Research. [Source](https://openreview.net/forum?id=00gsAZdF0t)

[16] Ekaterina Artemova, Jason S Lucas, Saranya Venkatraman, Jooyoung Lee, Sergei Tilga, Adaku Uchendu, and Vladislav Mikhailov. 2025. Beemo: Benchmark of Expert-edited Machine-generated Outputs. Proceedings of NAACL-HLT, 6992–7018. [Source](https://doi.org/10.18653/v1/2025.naacl-long.357)

[17] Tom Fawcett. 2006. An introduction to ROC analysis. Pattern Recognition Letters 27(8), 861–874. [Source](https://doi.org/10.1016/j.patrec.2005.10.010)

[18] Yaniv Ovadia, Emily Fertig, Jie Ren, Zachary Nado, D. Sculley, Sebastian Nowozin, et al. 2019. Can You Trust Your Model’s Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift. Advances in Neural Information Processing Systems 32. [Source](https://proceedings.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html)

[19] Lingfeng Shen, Lemao Liu, Haiyun Jiang, and Shuming Shi. 2022. On the Evaluation Metrics for Paraphrase Generation. Proceedings of EMNLP, 3178–3190. [Source](https://doi.org/10.18653/v1/2022.emnlp-main.208)

[20] Wojciech Kryscinski, Bryan McCann, Caiming Xiong, and Richard Socher. 2020. Evaluating the Factual Consistency of Abstractive Text Summarization. Proceedings of EMNLP, 9332–9346. [Source](https://doi.org/10.18653/v1/2020.emnlp-main.750)

[21] Joelle Pineau, Philippe Vincent-Lamarre, Koustuv Sinha, Vincent Larivière, Alina Beygelzimer, Florence d’Alché-Buc, Emily Fox, and Hugo Larochelle. 2021. Improving Reproducibility in Machine Learning Research (A Report from the NeurIPS 2019 Reproducibility Program). Journal of Machine Learning Research 22(164), 1–20. [Source](https://www.jmlr.org/papers/v22/20-303.html)

[22] Timnit Gebru, Jamie Morgenstern, Briana Vecchione, Jennifer Wortman Vaughan, Hanna Wallach, Hal Daumé III, and Kate Crawford. 2021. Datasheets for Datasets. Communications of the ACM 64(12), 86–92. [Source](https://doi.org/10.1145/3458723)

[23] MGT-Eval contributors. n.d. MGT-Eval. Software repository, revision 91cd8d492b7243a5855cccec37e461bfdc1e9d7e. Accessed 22 November 2026. [Source](https://github.com/Liyuuuu111/MGT-Eval/tree/91cd8d492b7243a5855cccec37e461bfdc1e9d7e)

[24] Edwin B. Wilson. 1927. Probable Inference, the Law of Succession, and Statistical Inference. Journal of the American Statistical Association 22(158), 209–212. [Source](https://doi.org/10.1080/01621459.1927.10502953)

[25] Rotem Dror, Gili Baumer, Segev Shlomov, and Roi Reichart. 2018. The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing. Proceedings of ACL, 1383–1392. [Source](https://doi.org/10.18653/v1/P18-1128)

[26] Scott A. Crossley, Perpetual Baffour, L. Burleigh, and Jules King. 2025. A large-scale corpus for assessing source-based writing quality: ASAP 2.0. Assessing Writing 65, 100954. [Source](https://doi.org/10.1016/j.asw.2025.100954)

[27] An Yang, Anfeng Li, Baosong Yang, et al. 2025. Qwen3 Technical Report. arXiv preprint arXiv:2505.09388. [Source](https://doi.org/10.48550/arXiv.2505.09388)

[28] Albert Q. Jiang, Alexandre Sablayrolles, Arthur Mensch, Chris Bamford, Devendra Singh Chaplot, Diego de las Casas, et al. 2023. Mistral 7B. arXiv preprint arXiv:2310.06825. [Source](https://doi.org/10.48550/arXiv.2310.06825)

[29] Gemma Team, Morgane Riviere, Shreya Pathak, et al. 2024. Gemma 2: Improving Open Language Models at a Practical Size. arXiv preprint arXiv:2408.00118. [Source](https://doi.org/10.48550/arXiv.2408.00118)

[30] Desklib. n.d. ai-text-detector-v1.01. Hugging Face model card and checkpoint. Revision 5fdea974cd4287c61674951ec78803aa274e2fb7. Accessed 22 November 2026. [Source](https://huggingface.co/desklib/ai-text-detector-v1.01/blob/5fdea974cd4287c61674951ec78803aa274e2fb7/README.md)

[31] Abhimanyu Dubey, Abhinav Jauhri, Abhinav Pandey, et al. 2024. The Llama 3 Herd of Models. arXiv preprint arXiv:2407.21783v2. [Source](https://arxiv.org/abs/2407.21783v2)

[32] Wenhui Wang, Furu Wei, Li Dong, Hangbo Bao, Nan Yang, and Ming Zhou. 2020. MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers. Advances in Neural Information Processing Systems 33, 5776–5788. [Source](https://proceedings.neurips.cc/paper_files/paper/2020/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html)

[33] Nils Reimers and Iryna Gurevych. 2019. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. Proceedings of EMNLP-IJCNLP, 3982–3992. [Source](https://doi.org/10.18653/v1/D19-1410)

[34] Sentence Transformers contributors. n.d. all-MiniLM-L6-v2. Hugging Face model card and checkpoint. Revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. Accessed 22 November 2026. [Source](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/blob/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/README.md)

[35] Stella Biderman, Hailey Schoelkopf, Quentin Gregory Anthony, Herbie Bradley, Kyle O’Brien, Eric Hallahan, et al. 2023. Pythia: A Suite for Analyzing Large Language Models Across Training and Scaling. Proceedings of ICML, PMLR 202, 2397–2430. [Source](https://proceedings.mlr.press/v202/biderman23a.html)

## Appendix A. Additional results and reproducibility

### A.1 Frozen thresholds and human false positives

The three operating points use full saved precision. Table A1 retains every detector and point, including FPR05 values omitted from the focused Figure 3. Human references are shared across generator comparisons, not independent replications.

**Table A1. Frozen thresholds and transported human false positives.** Human test entries show FP/60, percentage and Wilson 95% interval. Dev FP gives fitted exceedance counts, not independent validation estimates. Human abstention is 0/60 throughout. Display rounding does not change applied thresholds. Source E13.

| Detector | Point | Threshold | Dev FP | Cars FPR [95% CI] | Venus FPR [95% CI] |
| --- | --- | --- | --- | --- | --- |
| Fast | Default | 0.500000 | 4/60 | 5/60 (8.3%) [3.6, 18.1] | 3/60 (5.0%) [1.7, 13.7] |
| Fast | Strict | 0.717780 | 0/60 | 2/60 (3.3%) [0.9, 11.4] | 0/60 (0.0%) [0.0, 6.0] |
| Fast | FPR05 | 0.553274 | 3/60 | 5/60 (8.3%) [3.6, 18.1] | 2/60 (3.3%) [0.9, 11.4] |
| HC3 | Default | 0.500000 | 0/60 | 0/60 (0.0%) [0.0, 6.0] | 3/60 (5.0%) [1.7, 13.7] |
| HC3 | Strict | 0.083445 | 0/60 | 2/60 (3.3%) [0.9, 11.4] | 8/60 (13.3%) [6.9, 24.2] |
| HC3 | FPR05 | 0.026041 | 3/60 | 2/60 (3.3%) [0.9, 11.4] | 11/60 (18.3%) [10.6, 29.9] |
| RADAR | Default | 0.500000 | 17/60 | 10/60 (16.7%) [9.3, 28.0] | 18/60 (30.0%) [19.9, 42.5] |
| RADAR | Strict | 0.931907 | 0/60 | 0/60 (0.0%) [0.0, 6.0] | 7/60 (11.7%) [5.8, 22.2] |
| RADAR | FPR05 | 0.796496 | 3/60 | 1/60 (1.7%) [0.3, 8.9] | 10/60 (16.7%) [9.3, 28.0] |
| Desklib | Default | 0.500000 | 6/60 | 3/60 (5.0%) [1.7, 13.7] | 9/60 (15.0%) [8.1, 26.1] |
| Desklib | Strict | 0.956073 | 0/60 | 0/60 (0.0%) [0.0, 6.0] | 1/60 (1.7%) [0.3, 8.9] |
| Desklib | FPR05 | 0.603148 | 3/60 | 1/60 (1.7%) [0.3, 8.9] | 6/60 (10.0%) [4.7, 20.1] |

### A.2 Generator-specific rewrite outcomes

These rows expose effects hidden by pooling and are not an equal-test-FPR detector ranking. Human FPR is the matching FPR05 entry in Table A1. Clean and v2b are detection counts out of 60; Delta is the v2b-minus-clean recall change in percentage points. Abstention is 0/120 per row. Full Merge, AUROC and transition fields remain in the archived analysis.

**Table A2. Generator-specific Car-Free Cities outcomes at FPR05.** The same human references are shared across the three generator views. Source E13.

| Detector | Generator | Clean | v2b | Delta pp |
| --- | --- | --- | --- | --- |
| Fast | Qwen | 60/60 | 60/60 | +0.0 |
| Fast | Mistral | 60/60 | 51/60 | -15.0 |
| Fast | Gemma | 59/60 | 54/60 | -8.3 |
| HC3 | Qwen | 59/60 | 56/60 | -5.0 |
| HC3 | Mistral | 53/60 | 55/60 | +3.3 |
| HC3 | Gemma | 2/60 | 42/60 | +66.7 |
| RADAR | Qwen | 33/60 | 9/60 | -40.0 |
| RADAR | Mistral | 30/60 | 8/60 | -36.7 |
| RADAR | Gemma | 53/60 | 28/60 | -41.7 |
| Desklib | Qwen | 60/60 | 60/60 | +0.0 |
| Desklib | Mistral | 60/60 | 60/60 | +0.0 |
| Desklib | Gemma | 60/60 | 60/60 | +0.0 |

**Table A3. Generator-specific Exploring Venus outcomes at FPR05.** The same human references are shared across the three generator views. Source E13.

| Detector | Generator | Clean | v2b | Delta pp |
| --- | --- | --- | --- | --- |
| Fast | Qwen | 60/60 | 60/60 | +0.0 |
| Fast | Mistral | 60/60 | 57/60 | -5.0 |
| Fast | Gemma | 57/60 | 58/60 | +1.7 |
| HC3 | Qwen | 43/60 | 26/60 | -28.3 |
| HC3 | Mistral | 57/60 | 42/60 | -25.0 |
| HC3 | Gemma | 0/60 | 27/60 | +45.0 |
| RADAR | Qwen | 60/60 | 55/60 | -8.3 |
| RADAR | Mistral | 60/60 | 54/60 | -10.0 |
| RADAR | Gemma | 60/60 | 60/60 | +0.0 |
| Desklib | Qwen | 60/60 | 60/60 | +0.0 |
| Desklib | Mistral | 60/60 | 60/60 | +0.0 |
| Desklib | Gemma | 60/60 | 60/60 | +0.0 |

### A.3 Immutable configurations and generation seeds

Table A4 identifies the pinned models, and Table A5 gives the task-specific generation seeds.

**Table A4. Model identifiers and immutable checkpoint revisions.** Revisions are full repository commit identifiers. Tokenization, quantization, decoding and pooling settings remain in model-configurations.json and original sources E12–E13.

| Role | Checkpoint identifier | Immutable revision |
| --- | --- | --- |
| Generator qwen | mlx-community/Qwen3-8B-4bit | 545dc4251c05440727734bcd94334791f6ab0192 |
| Generator mistral | mlx-community/Mistral-7B-Instruct-v0.3-4bit | a4b8f870474b0eb527f466a03fbc187830d271f5 |
| Generator gemma | mlx-community/gemma-2-9b-it-4bit | ff12eb39da2cd9b3b0f4b4f9ffb274603f05bb29 |
| Rewriter v2b | mlx-community/Meta-Llama-3.1-8B-Instruct-4bit | 241a666dad6cb93c8ff213d39a7f34a36bf26db4 |
| Detector Fast | distilbert/distilgpt2 | 2290a62682d06624634c1f46a6ad5be0f47f38aa |
| Detector HC3 | Hello-SimpleAI/chatgpt-detector-roberta | d2b342c61775d5dd0221808a79983ed3b86ffd86 |
| Detector RADAR | TrustSafeAI/RADAR-Vicuna-7B | 4ff1f23a69a36aa1df47b0933be6279f1b896c9b |
| Detector Desklib | desklib/ai-text-detector-v1.01 | 5fdea974cd4287c61674951ec78803aa274e2fb7 |
| Quality semantic | sentence-transformers/all-MiniLM-L6-v2 | 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 |
| Quality fluency | EleutherAI/pythia-160m-deduped | 582159a2dfe3e712a8d47ae83dec95ae3bde8e7e |

**Table A5. Test-generation seeds.** Cars Qwen and Mistral retain historical seeds 100–129 and add 130–159. Equal seeds across models do not create semantic pairs. Source E12.

| Task | Qwen seeds | Mistral seeds | Gemma seeds |
| --- | --- | --- | --- |
| Cars | 100–129; 130–159 | 100–129; 130–159 | 1100–1159 |
| Venus | 5000–5059 | 6000–6059 | 7000–7059 |

The human development and test cohorts, task/material hashes,exact source IDs, and all text hashes are retained in their frozen manifests. The shared source corpus revision is `060ab225ca0984c0bf43ff222bf6bb2bc6195b6f`. The recorded inference stack is torch 2.14.1, transformers 5.20.2, datasets 5.1.0, mlx 0.32.4, and mlx-lm 0.32.2. Plotting and isolated-replay environments have separate version records and are not substituted for these inference versions. Statistical draws use seed 0 and 4,000 replicates. Complete precision is retained for thresholds and every archived score [E12–E14].

### A.4 Supplementary diagnostics

Figure A1 illustrates the historical ranking–decision mismatch, Figure A2 gives the expanded truncation sensitivity case, and Figure A3 compares overlapping cohort views. These are different diagnostics and do not constitute independent replications.

![Figure A1](figures/figure_A1.png)

**Figure A1.** Historical clean scores with three threshold references. Each generator view contains 30 AI essays and the same 30 human references. Dot stacking separates overlaps without changing score coordinates. Fast uses a linear axis and HC3 a symlog axis with a linear region below 0.01. Default is 0.5; Strict and FPR05 are the full-precision thresholds in Table A1, overlaid post hoc rather than fitted on these points or used in the historical experiment. The historical clean/merge parity check records identical scoring. Perfect ranking need not yield useful decisions at 0.5. Sources E4,E13,E14,E16,E18.

![Figure A2](figures/figure_A2.png)

**Figure A2.** First-chunk versus character-weighted full-document decisions on expanded Car-Free Cities Mistral texts. Each condition has 60 AI texts and the same 60 human references. Open circles use the first saved tokenizer chunk; filled squares average nonoverlapping chunk scores by character count. The threshold remains 0.5. Bars are pointwise Wilson 95% intervals; abstention is 0/120. The shaded RADAR-v2b row is the largest observed recall gap among 72 expanded cells: 32/60 versus 49/60, or +28.3 percentage points (paired bootstrap 95% interval [16.7,40.0], 4,000 draws, seed 0). Selection is post hoc and intervals are not selection-adjusted. This is not an average effect or uniform full-text superiority; aggregation does not restore cross-chunk context. Sources E13,E18.

![Figure A3](figures/figure_A3.png)

**Figure A3.** Nested Car-Free Cities cohorts with matched Qwen/Mistral composition. The top row has 30 humans and 30 AI texts per generator; the bottom row has 60 of each. Each panel compares Clean and v2b: open circles show recall at frozen FPR05 with Wilson 95% intervals, and filled squares show AUROC with archived class-stratified bootstrap 95% intervals (4,000 draws, seed 0). The smaller view uses new v2b rewrites, not the historical instruction control. Abstention is 0/90 and 0/180, respectively. Cohorts overlap and are not independent replications; similar patterns do not establish equivalence. Sources E13,E14,E18.

### A.5 Evidence identifiers and local records

Evidence identifiers E1–E18 are distinct from scholarly references [1–35]. E1–E5, E11 and E16 identify historical analyses; E6, E7, E9 and E10 identify software, recount and replay evidence; E12–E15 and E17 identify expanded protocols, scoring, ratings and configuration records. E18 records the selected figure versions and this integration. The local evidence-index.json resolves identifiers to complete repository-relative paths and SHA-256 hashes. Keeping a detailed record local does not turn it into an independent experiment or remove the stated limitations of the underlying evidence.
