# P2 protocol: analytical Fast-DetectGPT with a small surrogate

This protocol is fixed before new development or test scores are collected.
`scripts/configs/p2_protocol.json` is its executable configuration. Its final input
hashes and successful author-conformance result must be committed before the gate run.

## Method and reference scope

The primary definitions are Fast-DetectGPT section 2.3 and appendix B,
arXiv `2310.05130v3`, and the authors' analytical implementation. Immutable downloads,
licenses, URLs, commits and hashes are under `references/fast_detect_gpt/`.
The paper-era and current analytical functions have identical abstract syntax trees.

For each next-token position, compute scoring log probabilities, their conditional
mean and variance under the reference distribution, and the observed log probability.
The statistic is the sum of observed-minus-conditional-mean log probabilities divided
by the square root of summed conditional variances. Alternative tokens retain the
original prefix. Input token zero is context: labels start at token one, and logits
end one position before the last input token.

Sampling and scoring both use `distilbert/distilgpt2`, revision
`2290a62682d06624634c1f46a6ad5be0f47f38aa`, with model inference on CPU in float32
and four threads. Analytical moments use float64 with centered log probabilities.
One model forward supplies both distributions. Inputs are truncated to 512 tokens.
At least five English regex words and at least one next-token position are required.
An undefined zero-variance statistic yields operational abstention; nonfinite model
calculations fail the experiment. Numerical handling is recorded in the implementation
and verified against the pinned reference functions before experimental inference.

This is a small-model black-box surrogate variant. The surrogate is not Alpaca's
actual source generator, and the paper did not study this checkpoint. A successful gate
will establish utility on this corpus under this protocol; it will not reproduce the
paper's larger-model settings or headline performance.

## Separate development and test data

The P1 test corpus remains frozen at 2,000 examples per class, identified by the P1
manifest and its `.corpus.jsonl` SHA256. Test labels do not select the model, statistic,
direction or threshold.

Create 400 new joint-length matched pairs for development from the remaining seeded
candidate-pair sequence. Verify the complete candidate pool against P1's recorded
hashes. Exclude all test candidate IDs and exact-text hashes. Reject duplicate
development text, preserve complete human/AI pairs, and save selected IDs, texts,
pair IDs, lengths and hashes before collecting their scores. No replacement is allowed.

## One decision-threshold calibration

Collect development raw discrepancies once, retaining every score and computation
detail. Higher discrepancy is fixed as more AI-like. Candidate cutoffs are midpoints
between distinct valid development statistics plus exterior endpoints. Select the
cutoff that maximizes balanced accuracy over all development examples, counting
abstentions as human predictions and retaining them in denominators. Ties choose
the highest cutoff. Freeze the selected cutoff before any test inference.

The API score is a stable sigmoid of `raw_discrepancy - cutoff`. It is an uncalibrated
monotone ranking score, not an authorship probability. Genuine missing evidence returns
exactly 0.5. Valid boundary ties predict human and use the adjacent representable score
below 0.5; other valid values rounded to 0.5 are displaced toward their decision side.
The global decision rule remains strictly `score > 0.5`.

This fits a scalar decision threshold using development labels. The underlying
language-model statistic remains zero-shot; the thresholded classifier is explicitly
development-calibrated. Author demo probability parameters from other models are unused.

## Acceptance gate and stopping rule

Evaluate the unchanged P1 test corpus once at the frozen development cutoff. Both
operational metrics must pass:

1. AUROC's 95% bootstrap lower bound is strictly greater than 0.5.
2. Accuracy's 95% bootstrap lower bound is strictly greater than 0.5.

Use 1,000 percentile-bootstrap resamples, seed 0, sampling matched pair IDs and retaining
both members. The intervals condition on the frozen cutoff. Keep abstentions in
operational metrics and report their rate beside accuracy and FPR. Also report raw
discrepancy AUROC on judged rows, with the actual number and coverage, to expose
missing-signal or score-saturation effects.

If either criterion fails, retain the result and stop at Gate P2. Do not reverse score
direction, change the model, adjust the cutoff, or recalibrate on test data to obtain a
pass. Ranking and classification failures must be distinguished in the report.

P1's genre, topic, tokenization and common-support limitations continue to apply.
