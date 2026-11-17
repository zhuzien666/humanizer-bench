# P3 protocol: fixed matrix, attack quality and direct contrasts

This protocol is recorded before the score-blind quality pilot and before any P3
detector scores. The maintainer selected completion of this matrix followed by a small
RAID matched-context replication. The latter receives a separate fixed protocol before
its inference; it does not replace the P1 population retrospectively.

## Fixed experiment

`scripts/configs/p3.json` selects the hash-verified P1 test archive: 2,000 human and
2,000 AI texts in 2,000 saved length-matched pairs. No rows are dropped based on attack
success. Human text is unchanged. Detectors are the heuristic, pinned distilgpt2
perplexity, and the pinned analytical Fast-DetectGPT surrogate. The latter retains
P2's development cutoff `-0.3237347833091946` and same-forward precision diagnostics.
Two methods share one pretrained model family; these are not three independent
language-model architectures. There is no attack-condition recalibration.

Attacks are sentence merge (rate 1), character noise (rate 0.05), sentence-wise
English/French/English MarianMT back-translation (maximum 512 tokens), and conservative
WordNet substitution (rate 0.1). Seeds and both translation checkpoints are explicit
in the configuration. Substitution only uses exact lowercase single-word lemmas whose
source and target each have one synset across parts of speech. It does not infer a
word's contextual sense or inflection, and can have low coverage.

## Score-blind quality pilot

`scripts/pilot_attack_quality.py` draws eight AI development rows from each word-length
quartile, seed 29, using the existing disjoint P2 development archive. It saves all 32
inputs and every attack output, including unchanged outputs, metadata and failures.
No detector is scored. Record token limits, output lengths, EOS events and substitutions.
Strict MT rejects any input truncation, any output-cap hit (including forced EOS),
and blank output for a nonblank input.

Root and a separate agent inspect every MT and synonym output for key propositions,
entities, numbers, negation and readability. Labels are preserved/changed/uncertain
meaning and readable/awkward/broken writing; report unchanged cases separately.
These are AI-assisted qualitative checks, not human annotations or a semantic guarantee.
Automated length/entity/negation flags are diagnostic only. Consult the maintainer if
substantial or ambiguous quality failures affect whether an attack can support the
readable-humanizer claim. Any parameter change is logged before full detector scoring.

## Full matrix and uncertainty

After qualification, generate each attack's 2,000 AI outputs once, archive them as they
complete, and share them across detectors. Save all 60,000 detector/condition/example
scores and 8,000 complete rewrites. A complete archive may be reused under explicit
hash/configuration/identity checks; incomplete rewrites cannot be mistaken for a cache.

The Python API produces raw point results with its optional row CIs disabled. The
archive-only P3 analyzer reconstructs all metrics and supplies primary matched-pair
block intervals. Each bootstrap draw retains both members and every paired condition.
Every clean-minus-attacked drop uses `bootstrap_ci_diff` with the block-flattening
accuracy metric. Use 1,000 resamples, seed 0, for cell intervals. Abstention accompanies
accuracy and FPR in both conditions; clean and attacked AUC are reported descriptively.

Predeclare all three detector-pair drop contrasts for each of four attacks: 12 contrasts.
Use `bootstrap_ci_diff` on pair-level losses, 4,000 resamples, seed 0, reporting both
pointwise 95% and Bonferroni familywise 95% intervals. A significant cell and a
nonsignificant cell do not by themselves establish different detector effects.

The original prediction is that character noise disproportionately affects LM scoring,
while sentence restructuring affects the heuristic. Noise remains a destructive control.
Evidence about readable humanizers must depend on the qualified MT/synonym conditions.
Report contrary/null effects, low coverage and quality failures. Direct contrasts support
only the observed attack/algorithm/population combination; genre/topic limitations remain.

The analyzer also reports per-class state transitions, changed fractions, lexical flags
and fixed-cutoff precision counterfactuals from saved rows. It never regenerates attacks,
fits a new cutoff or silently omits failed/unchanged examples. A single provenance-complete
analyzed JSON holds the matrix and contrasts for the paper's main table.
