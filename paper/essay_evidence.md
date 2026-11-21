# Evidence index for the JOSS essay demonstration

All measurements are local. The accepted example concerns one held-out task,
two generators, two explicitly adapted detectors and three conditions. It has
90 unique original texts,720 accepted scores and120 shared transformations.
The interrupted v1 worker remains incomplete; its186 partial scores are separate
replay evidence, not additional independent samples.

## Adopted records

| Alias | Record | Role |
| --- | --- | --- |
| COHORT | `results/datasets/asap2_text_main_cases_v1/manifest.json` | Exact source IDs, frozen cases and generation archive hashes |
| GEN-Q | `results/asap2-text_qwen_generation-main_20261120-002730-484448.json` |30 complete Qwen outputs and termination/timing |
| GEN-M | `results/asap2-text_mistral_generation-main_20261120-005132-250726.json` |30 complete Mistral outputs and termination/timing |
| REG | `results/registrations/essay_matrix_offline_v2.json` | Prospective source/config hashes, offline execution and unchanged analysis plan |
| SOURCE-QA | `results/asap2-text_two-generators_main-quality-review_20261120.json` |20 prespecified source/format reviews, single AI-assisted |
| REWRITE-QA | `results/asap2-text_two-generators_main-rewrite-quality_20261120.json` |8 prespecified input/output reviews, before effect inspection |
| ACCEPT | `results/asap2-text_two-generators_acceptance_20261120-065815.json` | Links accepted validation, replay and isolated execution |
| ANALYSIS | `results/asap2-text_two-generators_two-detectors_analyzed_20261120-065606-193867.json` |12 cells,8 paired differences,2 independent generator recall contrasts |
| VALIDATE | `results/asap2-text_two-generators_matrix-validation_20261120-065609-783648.json` | Source/label/rewrite identity, complete chunks, independent counts and pairwise AUROC |
| ISOLATE | `results/asap2-text_two-generators_analysis-isolation_20261120-065606.json` | Actual analysis using built core with site packages disabled and no model imports |
| OPERATING | `results/asap2-text_two-generators_operating-point_20261120-070000.json` | Frozen clean-score distributions at unchanged0.5 threshold; no new calibration |
| EDITS | `results/asap2-text_two-generators_rewrite-change-profile_20261120-065815.json` | All retained rewrite edit profiles; explicitly post hoc and nonsemantic |
| LENGTH | `results/asap2-text_two-generators_clean-lengths_20261120-061330.json` | Quartiles,ranges,binned overlap and clean chunk counts |
| EXPORTS | `results/essay-demo-exports/20261120-065815/manifest.json` | Six condition scoreJSONLs,120 rows each; exact decoded-row equivalence |
| FIGURES | `results/asap2-text_two-generators_figures_20261120-065858-563404.json` | PNG/SVG/PDF hashes and exact sources |
| FIG-QA | `results/asap2-text_two-generators_figure-qa_20261120-070424.json` | Both PNGs actually viewed; SVG/PDF are same-figure exports |
| TEST | `results/software_full-suite_20261120-063048.json` |409 passed in60.80s, with tested Python source fingerprints |
| SOURCE-CHECK | `results/software_final-source-audit_20261120-070424.json` | Current tested sources unchanged; README/CLI/registry and earlier paper preserved |
| WHEEL | `results/software_wheel-isolation_20261120-060233.json` | Built-wheel API/replay/chunk checks without site packages or optional model imports |
| RELATED | `results/joss_mgteval_common-workflow_20261120-060149.json` | Fixed-source inspection and synthetic basic-metrics component comparison, not a full platform evaluation |

## Claims and limits

| Statement | Evidence | Required limitation |
| --- | --- | --- |
| Later analysis can reuse these text/score archives without inference | ISOLATE,EXPORTS,VALIDATE | This execution used registered local paths; cross-machine relocation is not yet verified |
| Interrupted expensive transformations can be reused | REPLAY below,source recovered manifest | Qwen replay loaded no humanizer; this does not imply arbitrary failed requests are automatically retried |
| Ranking and fixed-threshold classification can disagree | ANALYSIS,OPERATING | HC3×Qwen AUROC1 with1/30 recall; unchanged operating point and fulltext adaptation; no test-label threshold selection |
| Generator recall differences depend on detector/configuration | ANALYSIS | One fixed task,30 per model; no universal model ranking or independent task sampling |
| Transformation effects need actual edits and denominators | EDITS,ANALYSIS,REWRITE-QA | Qwen20/30 format-only under declared rule; Mistral4/30 unchanged; historical fidelity failures remain failed |
| A low observed FPR can coexist with missed AI and finite uncertainty | ANALYSIS | HC3 0/30 human false positives has Wilson95% upper0.1135; corpus labels/population scope remain explicit |

All12 cells have full-document abstention0. Mistral merge includes a tiny neutral
chunk fraction; whole-document and chunk neutrality are separate fields. ASR
conditions on clean-detected AI. In HC3×Mistral rewriting, four losses and two
recoveries produce a smaller net drop. HC3×Qwen merging has ASR1 from only1/1.
Perfect empirical bootstrap boundaries do not prove population certainty.

## Preserved failures and recovery

- Original locality interruption:
  `results/essay-demo_qwen_matrix-interruption_20261120-062451.json`.
- Public model conversion metadata audit:
  `results/essay-demo_hc3_conversion-audit_20261120-062152.json`.
  Only the2023 existing bot PR was observed; this is not a full network log.
- Failed import-location preflight:
  `results/essay-demo_hc3_offline-preflight_20261120-062612.json`.
- Corrected actual cached-weight/socket-guard proof:
  `results/essay-demo_hc3_offline-preflight_20261120-062919.json`.
- REPLAY:
  `results/essay-demo_qwen_offline-replay-validation_20261120-063655.json`.
  All186 overlaps have maximum difference0 and zero decision/abstention changes;
  all60 rewrite records match and the humanizer was not loaded.
- Original v1 registration and source-list preflight failure remain in `results/`.
  Historical strict/dual humanizer failures and the completed first-stage empirical
  audit remain unchanged. No new fidelity qualification is claimed here.

The detailed Chinese interpretation is `docs/essay_matrix_report.md`; Python
usage is `docs/python_workflow.md`. `paper/joss_draft.md` is the software manuscript.
Author review,public-development eligibility and external usability remain open;
no submission or remote project update was performed.

## Portable example checkpoint

- BUNDLE_BUILD: `results/software_portable-bundle-build_20261120-092456-755617.json`.
- PORTABLE_REPLAY: `results/software_portable-relocation_20261120-092504-086854.json`.
  Actual offline wheel install, unrelated cwd, Unicode/spaces path, no source-root
  access/site packages/models/network. All630 checked numbers and interval endpoints
  exactly reproduce the unchanged archived analysis. Deliberate corruption rejected.
- FULL_SUITE: `results/software_full-suite_20261120-092450.json`,420 passed in35.87s.
- GUIDE: `docs/portable_essay_demo.md`; ready local zip and SHA sidecar under
  `results/portable/20261120-092456-755617/`.

At that checkpoint this was author-side macOS automation, with independent-user
feedback and another environment pending. The returned assisted trial is recorded
below; blank templates alone are not evidence of actual use.

## Returned Codex-assisted trial and feedback revision

- EXTERNAL_RETURN_REVIEW: `results/usability/external-codex-20261121/review.json`.
  Original ZIP, agent logs/new outputs and separately relayed human feedback are
  saved alongside it. First recorded install/replay exit0 on Linux/Python3.12.14;
 630 values checked,615 exact and15 Wilson endpoints within unchanged1e-12 tolerance
 (max1.1102230246251565e-16). Host OS, strict isolation and identity not verified.
- HUMAN_FEEDBACK: `results/usability/external-codex-20261121/human_feedback.json`.
  Requested metric explanations and observed-count examples; quotation consent
  unspecified. Do not conflate agent interpretation with human comprehension.
- REVISED_BUNDLE: `results/software_portable-bundle-build_20261121-200424-844356.json`.
- REVISED_REPLAY: `results/software_portable-relocation_20261121-200458-551900.json`.
  All630 metrics/interval endpoints match exactly on the author's macOS check.
  Counts reconstructed from saved rows accompany rates; glossary/examples added.
- FULL_SUITE: `results/software_full-suite_20261121-200459.json`,423 passed in63.40s.
- REPORT: `docs/external_codex_trial_report.md`.

The external trial used the previous immutable package. New summary formatting is
author-verified, not yet reviewed by that user. No new detector/generator inference,
unassisted-use claim, general adoption or permission to quote is inferred.
