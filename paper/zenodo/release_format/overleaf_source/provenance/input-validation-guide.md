# Explicit input validation

For new English-text evaluations, wrap a detector in `ValidatedDetector` or call
its `score_checked(text)` method. An input that cannot be scored raises
`UnscorableInputError`, a `ValueError` with a machine-readable `reason`.
It receives neither a replacement score nor a human/AI decision.

```python
from humanizer_bench.detectors import (
    FastDetectGPTDetector, ValidatedDetector, UnscorableInputError,
)

detector = ValidatedDetector(FastDetectGPTDetector())
try:
    score = detector.score("Too short.")
    response = {"status": "scored", "score": score}
except UnscorableInputError as error:
    response = {"status": "unable_to_judge", "score": None, "reason": error.reason}
```

This input is rejected before loading a model. The default policy requires a
nonblank string with at least five English word tokens, counted with
`[A-Za-z']+`. It is a technical admissibility rule, not an empirical minimum for
reliable detection. A detector subclass can override `min_input_words` and
extend `validate_input` for its own requirements.

The heuristic baseline also requires two word-bearing sentences. Fast and
perplexity adapters expose token insufficiency after tokenization. Fast reports
an undefined discrepancy through its explicit diagnostic reason. These
conditions raise an input error in checked calls. Non-finite or out-of-range
model scores raise `ValueError`. Loading and execution errors propagate as
failures rather than being relabeled as input uncertainty.

## Scores and decisions

A successful checked call can return exactly `0.5`. Its value alone does not
define an unavailable result. `predict` on a `ValidatedDetector` uses the strict
comparison `score > threshold`, so equality with the decision threshold is a
negative boundary tie, not an input-validation error.

```python
from humanizer_bench.detectors import HeuristicDetector, ValidatedDetector
from humanizer_bench.attacks.sentence_merge import SentenceMergeAttack
from humanizer_bench.runner import run_matrix

results = run_matrix(
    detectors=[ValidatedDetector(HeuristicDetector())],
    attacks=[SentenceMergeAttack()],
    threshold=0.5,
)
```

Any unscorable clean or transformed input stops the matrix evaluation with an
explicit error. It is never silently removed from a denominator. For a completed
validated matrix, `abstention_clean` is zero because every call returned a valid
score. Valid midpoint scores are not counted as abstentions. The standalone
legacy `abstention_rate(scores)` function still uses its historical numeric
convention. Do not use it to infer input status from checked scores.

## Full-document adapters

`ValidatedDetector(fulltext_detector)` uses `FullTextDetector.score_checked`.
Every chunk must satisfy the underlying detector's checked interface. An
unscorable tail raises `UnscorableInputError` and leaves its character span in
`last_details['active_chunk']`. No chunk is dropped, assigned a fallback, merged
after failure, or regenerated. Successful calls retain every character and use
the character-weighted mean. An aggregate of exactly `0.5` remains an ordinary
score without a floating-point nudge. `neutral_character_fraction` is `None`
for this interface because input status is not inferred from scores.

## Frozen experiments and compatibility

This interface was added after the manuscript experiments and tested with
technical fixtures. The study was not rerun, filtered, or rescored. Original
`score`, `predict`, CLI, archived companion scripts, and portable bundles retain
their existing numerical behavior. Frozen full-document archives retain their
recorded short-chunk fallbacks and weights. The historical implementation is
not a general uncertainty model.

Use the validated wrapper for new core-API calls. Existing companion archive
writers and replay scripts remain historical workflows with their own frozen
schemas. Do not replace their scoring components or reinterpret saved numeric
fields as the new error interface. Preserve partial records and error details
when a run fails instead of deleting the failing input or turning it into a score.
