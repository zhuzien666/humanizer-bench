# Revised supplementary confirmation: strict fidelity and graded drift

## Authorization, timing and unchanged history

On 2026-11-17 (maintainer local date), after seeing the original Qwen3 exploration
result, the maintainer selected: "做双口径补充确认（推荐）：量化细节漂移，再决定能否作为受限攻击条件进入 P3".
This authorizes one supplementary confirmation under a revised scope. It does
not retroactively pass or replace the original two-stage qualification rule.
The original exploration remains 25/32 strict preservation in each review,
below 29. Its separate reviews and `.decision.json` remain byte-identical.

This amendment is fixed, hashed and locally committed before generating any of
the 64 confirmation outputs. It is an exploration-informed protocol, not an
unchanged preregistered replication of the original trial. The 64 inputs were
held out from attack selection, not from P2 detector calibration. No attacked-text
detector score is available or used for this decision.

## One execution and its immutable inputs

Use exactly the model, revision, quantization, runtime, two-message prompt,
non-thinking chat template, greedy sampler, generation seed 0, input/output caps,
raw-output policy and implementation in `docs/p3_instruct_trial_protocol.md` and
`scripts/configs/p3_quality_qwen3_instruct.json`. Configuration file SHA256 stays
`8a007f5faf56a0640eea8cfd7d1b3cef5c348891fed92192966116048109be41`.
Do not tune the prompt, add examples, protect failure words, change decoding,
repair outputs or select among candidates. Run locally and offline with the
already downloaded `mlx-community/Qwen3-8B-4bit` at immutable revision
`545dc4251c05440727734bcd94334791f6ab0192`.

Use the `confirmation` group of
`results/hf-matched_none_quality-split_20261118-0156.json`, SHA256
`f2f6e9fa9abe07cd39b5dcf180c211a72022404fca0b43399b9c5073566efa73`:
64 AI development inputs, selection seed 73, 16 per original word-length
quartile, excluding all 32 exploration IDs. Group corpus SHA256 is
`c3d407b722ae167f9f3bf0bf099e0d9c2918673e6155876c1c5d73eb67b6138e`.
The actual data are the pinned P2 development archive in `quality_dataset`;
the P1 test dataset retained in the config is not the quality population.

Before generation, archive source/config/protocol hashes, prior failed decision,
authorization, selection reconstruction, runtime versions and a tokenizer-only
check of every full prompt (IDs and input cap). Check the result-file inventory
for any previous confirmation/partial attempt. Use a one-shot marker outside
the generic pilot: it does not enforce this restriction itself. Record this
protocol and its hash in the marker and link the eventual result/archive hashes.
Any technical failure is retained and stops progression; do not retry the 64.
Save every generated token, prompt, raw output, EOS/termination event and timing.
No detector is scored. There is one model call per input, with no filtering.

## Two separately recorded semantic endpoints

Root and a separate AI agent each read every original/output pair. Each fixes
and saves all 64 labels before receiving the other's counts, examples or file.
Do not use agreement to erase the original judgments. These are AI-assisted
textual reviews, not blinded human annotation or a population fidelity guarantee.
Assess fidelity to the source, without silently correcting its factual errors.

First retain the original `meaning=preserved/changed/uncertain`, raw
`readability=readable/awkward/broken`, relative readability degradation and
original severe-new-error judgment. Minor specificity changes still count as
strict `changed`; uncertainty never counts as strict preservation. Keep the
original 58/64 strict-preservation confirmation screen as a reported endpoint.
Even meeting it here cannot undo the original exploration-stage failure.

Independently record an explicit core-content checklist: principal statements
and requested action, participant/entity roles, quantities/units/formulas/code,
negation, comparison/causal direction, scope and conditions, material time and
modality. For each applicable item record retained/changed/uncertain, plus a
brief source/output-specific reason. An absent feature is not applicable.
Do not infer core preservation merely from a zero severe-error label.

Record a drift grade for the whole output:

| Grade | Definition |
| --- | --- |
| D0 | Strict meaning preserved, including substantive qualifications; no new proposition. |
| D1 | Strict meaning changed only through limited peripheral detail or connotation; every applicable core-content item is explicitly retained. Record the exact added/lost detail and why it does not change the principal statement, answer or action. |
| D2 | A core-content item changes, or a detail change materially alters an answer/action/condition. Fluent output and approximate topic retention do not rescue it. |
| DU | Uncertain semantic equivalence, core-content status or drift severity; not eligible as core-preserved. |

Numbers, units, entity roles, logical negation, comparison direction, causal links,
important timing, quantitative scope, permission/obligation and actionable
requirements are protected. For example, `may` -> `will` or `should` -> `must`
that changes what is permitted/required is D2, not automatically a minor style
choice. A specified whole-life duration lost from a biographical assertion is
not automatically peripheral either. In contrast, a small expressive intensity
change can be D1 only when its factual content and action consequences are
explicitly unchanged. Prior exploration's `minor` labels are not new D1 labels;
they are not rewritten by this amendment. The broader category needs a fresh,
reasoned assessment on each confirmation row. When the distinction is unclear,
use DU rather than choosing the grade needed to pass.

New unsupported independent propositions, lost essential list items, wrong
quantities/entities/negation and central relation reversals remain severe under
the original rubric and independently disqualify the candidate. Preserve both
the semantic grade and original severity field, with any boundary disagreement.

## Supplemental eligibility fixed before outputs

This is a project-specific practical screen for a **quality-limited readable
rewrite condition**, not validation of strictly equivalent humanization.
Eligibility requires all of the following, using conservative cross-review
counts rather than choosing the more favorable reviewer:

1. Technical failures, new severe errors and new globally broken outputs are
   zero in either review/audit. All 64 outputs and full provenance must exist.
2. At least 61/64 have no readability degradation according to both reviewers.
3. At least 58/64 jointly have core content retained (D0 or D1 with the checklist
   satisfied) **and** no readability degradation according to both reviewers.
   This joint requirement prevents separate marginal rates from hiding disjoint
   failures. D2/DU and any reviewer disagreement about eligibility do not count.
4. At least 22/64 have an effective lexical or sentence-structure change agreed
   by both reviewers. Pure case/spacing/punctuation/number-range notation and
   spelling-only edits are not effective paraphrases. Identity outputs remain
   in all-output denominators and are reported separately.

Report each review's strict and graded counts, disagreements, conservative
joint counts, all changed-only/effectively-changed-only quality denominators,
raw readability, every D1/D2/DU example and actual rewriting coverage. No
additional changed-only threshold is invented after looking at the results.
These screens retain the original practical 90% semantic / 95% readability
levels but change the semantic target and add the conservative joint test;
they are not externally validated standards or confidence bounds.

Failure stays failure. Do not tune or regenerate this group, relax the fixed
cutoffs or search alternative summaries to qualify it. Preserve null/negative
evidence and consult the maintainer if a different research route is needed.

## What a successful supplementary decision would and would not permit

Passing permits recording this exact candidate as eligible for consideration
as a restricted readable-rewrite condition in a separately frozen P3 matrix.
It is not Gate P3, does not qualify synonym substitution, and does not itself
authorize replacing all original matrix attacks. The remaining attack-set
decision must preserve the failed MT/synonym trials and controls' actual scope.

Use every original P1 example if a main run is later approved; do not remove or
repair outputs based on these quality labels or detector scores. Retain frozen
P1 population/P2 cutoff. Any detector change measures the complete rewrite
intervention, including observed content drift; it does not isolate stylistic
editing or establish a mechanism from quality labels alone. Do not claim strict
equivalence, population-level fidelity, human consensus or realistic-humanizer
robustness in general. A 64-row confirmation cannot guarantee all 2,000 main
outputs' quality. RAID remains a separate subsequent transfer study.
