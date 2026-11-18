# P3 archive analysis review and main-run acceptance checklist

Reviewed at `2026-11-18T02:41:25Z`, working-tree base commit
`61525ed800d966ed3a1289f68f05e8f3b5a131a0`. This was a read-only source and
test review. No models, attacks, experiments or tests were run for this review;
no existing code or result was changed. The main P3 matrix has not run, and the
upgraded readable attacks have not received a final selection decision.

No substantive error was found in the inspected attack-name handling, paired
bootstrap calculations, effect directions or archive invariance checks. The
analyzer is intentionally reusable for smaller fixtures and later populations.
Its `status: completed` means that analysis of the supplied, internally
consistent configuration completed. It is **not Gate P3 acceptance**.

## Reviewed source snapshot

Line locations below refer to this snapshot; SHA256 values identify the reviewed
bytes even if later edits move the lines.

| File | SHA256 |
| --- | --- |
| `scripts/analyze_p3.py` | `07550c006145b70da32e68a9734d077f06f04dfde7383636b81a1f7e64fd81db` |
| `scripts/analyze_p1.py` | `0e8e3e0e4c243ac2469ee8937ab0f86f6eeec7bc105dafb6a1ba2bb67aca4be5` |
| `tests/test_p3_analysis.py` | `ac5c9823e444734cce60d1dd12340d22ff9a32c920e3cffc60c7dd88b83561b3` |
| `docs/p3_protocol.md` | `07000ad95ad474dfd6f5a74cb953a13d0eb30c12140eecc557156811ca3f4e87` |
| `scripts/configs/p3.json` | `798011e7902c83d15d9c1ef214449eec2ad3041a39dea5363ce2ea0192be7a10` |

The last configuration hash is a review snapshot, not a frozen upgraded-run
authorization: it still selects the original `synonym` and original MT settings.
The attack-upgrade amendments supersede those choices through their recorded
qualification and final-freeze procedure.

## Confirmed behavior

| Check | Source location and finding |
| --- | --- |
| Attack names | `scripts/analyze_p3.py:95`, `:138`, `:184`, `:252`, `:272`: attack indices, names and grids come from the supplied configuration. Neither `contextual_synonym` nor a future `paraphrase` name requires an analyzer change merely to enter the matrix. This does not establish that a new attack implementation meets its quality protocol. |
| Score archive | `scripts/analyze_p1.py:63`: checks completion/schema, file SHA256, expected row count, unique row identities and the full detector/condition/example grid; reconstructs corpus identities and published point metrics. |
| Corpus and pair identity | `scripts/analyze_p3.py:72`, `humanizer_bench/datasets/saved.py:31`: checks the declared corpus SHA256, sequential row IDs, per-text hashes, corpus metadata, and score/corpus identity. Every saved `pair_id` must contain exactly one human and one AI row. Pair order is retained and each block is ordered human then AI. |
| Rewrites and human invariance | `scripts/analyze_p3.py:63`, `:91`, `:95`: checks rewrite SHA256, counts, unique full configuration-declared attack/AI grid, clean/output hashes, source/label identity and equality to the actually scored text. Human scores must be exactly unchanged; `scripts/analyze_p1.py:109` also checks unchanged human text and the same attacked text across detectors. |
| Cell intervals | `scripts/analyze_p3.py:36`, `:242`: bootstrap observations are complete saved pair blocks. Both members are flattened inside the accuracy metric. Drop is clean accuracy minus attacked accuracy; per-pair correctness loss divides by two and its mean is explicitly checked against the pooled drop. `bootstrap_ci_diff` uses aligned clean/attacked blocks. |
| Direct contrasts | `scripts/analyze_p3.py:52`, `:269`: contrast is `drop(detector_a) - drop(detector_b)`; positive means A loses more accuracy. Paired resampling retains corresponding pair-level losses from both detectors. The family is computed as detector pairs times attacks: `choose(3, 2) * 4 = 12`. Pointwise 95% and Bonferroni familywise 95% intervals are both reported. |
| Fixed numerical counterfactuals | `scripts/analyze_p3.py:164`: checks the passed P2 reference, production cutoff and model settings; uses the saved same-forward float32 statistics and frozen development cutoffs for every condition, without fitting to P3 scores. |
| Existing test properties | `tests/test_p3_analysis.py:15`, `:75`, `:93`, `:103`, `:116`: cover cancellation of identical paired losses, block flattening, an unchanged small matrix, tampered rewrite hashes, exact human-score invariance and fixed development-cutoff counterfactuals. These tests were inspected, not executed in this review. |

## Remaining acceptance responsibilities

The generic analyzer validates completeness **relative to its input config**. It
does not require the P3 population, matrix size, a particular frozen config hash,
or a successful attack-qualification decision. Its small-matrix test deliberately
accepts two detectors and one attack (`tests/test_p3_analysis.py:75`). Those are
caller responsibilities rather than reasons to hardcode P3 dimensions into the
analyzer.

The numerical audit sets `precision_audit.review_required` for incomplete or
material counterfactual changes (`scripts/analyze_p3.py:206`), but analysis still
sets `status: completed` (`:281`, `:286`). The final Gate decision must inspect
and resolve that flag. Per-condition numerical point estimates also do not, by
themselves, establish numerical invariance of every drop contrast or its interval.

## Required before the main P3 run

These items are pending until recorded explicitly. Do not treat this review or
the current configuration snapshot as their completion.

1. Record the final attack-route decision before main detector scoring. Either
   link the score-blind exploration, untouched-confirmation outputs, independent
   reviews and successful qualification decision required by the upgrade
   protocols, or record the maintainer's explicit authorization to include a
   quality-limited attack as a control. The latter route must state its actual
   quality and coverage failures and restrict the resulting claims. It must not
   relabel a failed readable-attack qualification as passed.
2. Freeze the final configuration bytes and SHA256, code commit/source hashes,
   all model/tokenizer revisions, generation settings, lexical resources and
   resource hashes. Reconcile the initial P3 protocol with its amendments and
   the selected attack names. Record the exact P2 result path/hash and preserve
   the P2 production cutoff `-0.3237347833091946`; no attack-specific calibration
   or detector-score-based output selection is allowed.
3. Verify the P1 corpus is exactly
   `results/hf-matched_length_none_20261117-2100.corpus.jsonl`, SHA256
   `fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f`.
   Require 4,000 rows, 2,000 per class, and 2,000 unique saved pairs. Verify
   row IDs, labels, source tags, saved candidate/source identities and pair
   membership against that frozen archive and its preparation manifest. Require
   all 2,000 pairs to retain the declared equal word and character lengths.
   These are length-matched cross-corpus pairs; their pairing does not establish
   shared topic, source prompt or semantic equivalence.
4. Require exactly the three approved detectors and four approved attacks.
   Freeze seed 0, operational threshold 0.5, pair-block cell intervals with
   1,000 resamples, and direct-contrast intervals with 4,000 resamples. Fix the
   family to all three detector pairs across all four attacks: 12 contrasts,
   with both pointwise 95% and Bonferroni familywise 95% intervals. Retain every
   original row, including unchanged attack outputs; do not filter on attack
   success or quality after seeing main scores.
5. Record the preflight acceptance decision and its configuration/corpus
   hashes in `results/`. Validation failures stop the run. Judgment decisions
   follow the maintainer's policy: record the evidence, rationale and claim
   boundary before proceeding; request a direction when a new quality-limited
   route lacks authorization.

## Required after the main P3 run, before a Gate or paper claim

1. Match the executed config and corpus hashes to the frozen preflight record;
   verify actual model/resource provenance and unchanged P2 threshold. Match
   all summary, scores, rewrites and analysis artifacts by recorded SHA256.
   A cached rewrite archive requires the same configuration and row identities;
   a merely complete archive from another attack setting is insufficient.
2. Require 60,000 score rows: `4,000 * 3 * (1 clean + 4 attacks)`. Require
   8,000 rewrite rows: `2,000 AI * 4 attacks`. Verify complete unique grids,
   all 12 detector/attack matrix cells, all 12 direct contrasts, all 2,000
   original pair blocks, identical shared rewrites across detectors and exact
   human text/score invariance. Counts alone cannot substitute for identities.
3. Rebuild results from the archived rows. Verify each drop and direct-contrast
   direction, pair-block unit, seed, draw counts and 12-member contrast family.
   Keep abstention beside accuracy and FPR; label AUC as descriptive unless a
   separately declared interval analysis is added. The intervals condition on
   the observed frozen data, models, attacks and development calibration.
4. Inspect `precision_audit.complete`, every condition's invalid rows and
   `review_required`. Record any required numerical sensitivity interpretation
   before accepting the Gate; an analyzer `completed` flag does not resolve it.
5. Carry the recorded attack-quality decision into the report. Automated
   rewrite flags do not certify meaning or readability. Report all-output and
   changed-output quality/coverage with their actual denominators. Character
   noise remains a destructive control. A quality-limited or low-coverage
   attack supports only the corresponding measured control claim, not a broad
   claim about readable humanizers. Even qualified attacks support only the
   observed implementation/population combination; the Alpaca/news genre and
   topic confound and shared distilgpt2 model family remain limitations.
6. Save a separate provenance-complete Gate P3 decision under `results/` that
   records the above checks, unresolved limitations and claim scope. Cite that
   decision and the analyzed measured JSON in reporting. Do not substitute
   `analyze_p3` completion for this acceptance record.
