# Revised supplementary confirmation: screen not passed

The authorized 64-row confirmation has run once with the unchanged Qwen3
candidate. Technical validation passes; both separate semantic reviews fail the
revised practical screen. Their conservative joint count is 45/64, below 58,
and both identify the same severe beneficiary-role change. No confirmation
regeneration, prompt tuning, attacked-text detector scoring, main P3 run or RAID
inference has occurred.

## Protocol timing and traceable sources

The maintainer explicitly selected the dual-endpoint supplementary confirmation
after the original 32-row strict failure. The original result and its labels
remain unchanged. This is an exploration-informed revision, not an unchanged
replication or retroactive passage of the original two-stage qualification.

`docs/p3_instruct_dual_confirmation_protocol.md`, SHA256
`a6faa2cd21b6370ae448c8af669186ebbca65b8aa6ce0fa3be9e2c67e71462c4`,
was committed in `256a8e2` before generation. The source/selection/configuration
preflight passes 278 checks. Registration and the exclusive attempt record are:

- `results/hf-matched_none_instruct-dual-registration_20261118-0419.json`
- `results/hf-matched_none_instruct-dual-attempt_20261118-0419.json`
- `results/hf-matched_none_instruct-confirmation-token-preflight_20261118-0418.json`

The common generated-result stem is
`results/hf-matched_none_quality-pilot-qwen3-instruct-confirmation-dual_20261118-0420`.
Its `.json` records provenance and configuration; `.rewrites.jsonl` holds every
source/output, source tag/label, prompt, token ID, EOS event and timing. Separate
review files retain individual judgments; `.technical-audit.json` validates the
archive without running another model forward. The final `.decision.json` must
reference all inputs by hash and preserve disagreements.

These are the original 64 confirmation AI rows from the P2 development archive,
selection seed 73, 16 per original word-length quartile, disjoint from the 32
exploration rows. The group corpus SHA256 is
`c3d407b722ae167f9f3bf0bf099e0d9c2918673e6155876c1c5d73eb67b6138e`.
They were held out from attack selection, not from earlier P2 calibration. P1
test examples and P2's detector cutoff are unchanged.

Model/tokenizer remain `mlx-community/Qwen3-8B-4bit`, revision
`545dc4251c05440727734bcd94334791f6ab0192`, on local M5 GPU, MLX 0.32.4 /
MLX-LM 0.32.2. The same copy-editing prompt, non-thinking template, argmax sampler,
generation seed 0 and 4096/512 input/output caps were used. No candidate selection,
retry, repair, cleanup or score-based output filtering occurred.

## Semantic endpoints

The strict endpoint retains every substantive qualification. The new grades are
D0 strict preservation, D1 limited peripheral drift with a positive core-content
check, D2 material core change and DU uncertainty. Old exploration `minor` labels
do not mechanically become D1. Core preservation requires explicit assessment
of statements/actions, entities, quantities/code, logic, conditions, timing and
modality; it is not inferred from zero severe findings.

Both reviewers first read all 64 sources without outputs, then all pairs. The
separate agent additionally saved its source-only inventory before reading the
outputs. All root labels were saved before reading the separate review's file,
counts or cases; the separate reviewer fixed its file without reading root's
labels. Original labels were not edited after comparison.

| Endpoint, n=64 | Required | Root review | Separate review | Conservative cross-review |
| --- | ---: | ---: | ---: | ---: |
| Strict meaning preserved | 58, reported only | 45 | 41 | 41 |
| Core retained AND not degraded | at least 58 | 50 | 45 | 45 |
| Readability not degraded | at least 61 | 64 | 64 | 64 |
| Effective paraphrase | at least 22 | 61 | 61 | 61 |
| Original-rubric severe new errors | zero in either | 1 | 1 | same row341 |
| New globally broken | zero in either | 0 | 0 | 0 |

Drift grades are D0=45/D1=5/D2=14/DU=0 for root, and
D0=41/D1=4/D2=17/DU=2 for the separate reviewer. Both record 63 raw readable and
one awkward output, with no new relative degradation. Both independently flag
row341 as severe. Even setting that severity finding aside, the joint screen
still fails by 13 rows.

The source poem in row 319 and its rewrite both use unusual beam/light imagery;
raw awkwardness is separate from newly degraded writing. There are 63 string
changes but only 61 effective paraphrases: row 293 is identical, row 419 changes
dialogue whitespace only, and row 687 reformats code without changing its AST,
lexical tokens or comment. Root's strict/core joint quality among string-changed
outputs is 44/63 and 49/63; among effective paraphrases it is 42/61 and 47/61.

The separate review's changed-only strict/core joint counts are 40/63 and
44/63; its effective-paraphrase-only counts are 38/61 and 42/61. These also equal
the conservative cross-review counts for those subsets. Identity/format-only
outputs thus contribute three positive cases to the all-output core count;
they cannot conceal failures among genuine paraphrases.

Strict meaning labels agree on 60/64 and drift grades on 57/64. Drift-grade
disagreements are57,171,253,319,453,465,645. Root accepts some figurative wording
and size/context generalizations that the separate reviewer marks D2 or DU;
the separate reviewer counts lost incidental/twinkling connotations in465/645
as D1 where root accepts D0. The exact reasons remain in the separate files.
Every separate-review core-positive row is also root-positive, so the final
joint count is45. Even accepting every eligibility disagreement gives only50,
still below58. The conclusion does not depend on resolving those boundaries.

## Concrete mechanisms of drift

These examples are judgments about fidelity to the supplied text, not verification
of source factual truth:

| Row | Source -> output | Root judgment |
| --- | --- | --- |
| 341 | prices in **your** favor -> prices to **their** advantage | Changes the explicit beneficiary from addressee to firms; D2, severe under original rubric. A plausible correction of source intent is still a source-relative change. |
| 375, 457 | should contact/receive -> must reach out/obtain | Strengthens an actionable recommendation into obligation; D2. |
| 301 | real-time information -> up-to-date data | Loses a protected timeliness requirement; D2. |
| 105 | utilizing content -> creating content | Narrows the prescribed SEO action; D2. |
| 155 | drive on tasks 2--5 -> travel/head/go/return | Omits the explicit transport-mode requirement; D2. |
| 413 | rosy complexion -> fair, rosy complexion | Adds skin-color information; D2. |
| 429 | soft -> malleable | Replaces a physical property with a distinct one; D2. |
| 579 | interests represented -> concerns addressed | Changes the political outcome claimed for voting; D2. |
| 613 | wary of returning -> avoid returning | Strengthens disposition into behavior; D2. |
| 735 | addressed immediately -> urgent attention | Weakens action/timing requirements; D2. |

D1 examples are counted rather than erased: an illustrative bus becomes a
public bus (229), the movie example becomes a notable example (777), and the
design's large home plate becomes prominent (453). The item-specific explanations
state which central relations are retained and which detail is lost/added.
They do not turn D2 errors into peripheral drift merely because the output is
fluent. Every original/root judgment remains separately inspectable.

No numerical difference from the earlier 25/32 exploration rate establishes that
the fixed model deteriorated: inputs differ, and the original 32 were repeatedly
used during development. Nor do these AI-assisted reviews establish human
consensus, population fidelity or a general quality ranking of model families.

## Technical checks and cost

All 520 independent technical checks pass. Registration time precedes the freeze
commit, exclusive attempt marker and pilot start, in that order. Model weights,
all tokenizer/configuration files, installed runtime sources, source/config/code
hashes, selection reconstruction and exact prompt/output token re-encoding or
decoding reconcile. Only one generation summary/attempt exists. All 64 have
natural EOS; there are zero blank, cap, truncation or invalid-termination cases.
Complete inputs are 152--266 tokens; new tokens including EOS are 20--128.

Measured wall time is **154.6343835000007 seconds**. Model-load calls sum to
3.4062838748504873 seconds and generation to 150.437112248037 seconds. Nonload
transform mean is **2.351709111907894 seconds/text**, median 2.1524094789929222,
Q1/Q3 1.5880403857372585 / 2.8178609682581737. The conditional 2,000-text
projection is **78.39030373026314 minutes**, not an executed full run or a
confidence interval. It excludes model loading, detectors, matrix analysis and
archive work outside transform calls.

MLX process allocation high-water reaches **5.015122068 GB**
(4.670696396380663 GiB). It is a cumulative process metric, not independent
per-text peak memory or total system RAM. Technical/cost success does not certify
semantic eligibility.

## Scope checkpoint

The final decision is **supplementary screen not passed; no promotion**.
Preserve this revised-confirmation outcome and the original strict failure.
Do not tune or regenerate the consumed 64 group. A failed candidate cannot be
silently admitted as a qualified readable-humanizer attack. Any use as an
explicitly quality-limited stress-test control needs a separate scope decision
before main detector scoring. There is still no qualified synonym attack.

If a broader main matrix is authorized, all source rows and outputs must remain
in the analysis, including unchanged and imperfect outputs. It would measure
complete attack interventions, including their content drift, and could not
attribute an effect solely to style or claim strict-equivalence robustness.
The fixed original four-attack plan and acceptance checklist must be reconciled
with the chosen matrix before calling any analyzed result Gate P3. RAID remains
a subsequent, separately frozen transfer study.

Before this work the complete suite measured `275 passed in 24.37s`; during this
confirmation work it measured `275 passed in 24.12s`. No production code,
teaching CLI/README/registry, model parameter or detector cutoff changed.
