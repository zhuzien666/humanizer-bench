# P3 five-condition attempt: technical stop before detector scoring

The first registered five-condition main attempt stopped on its strict
back-translation output-limit check. No detector score was produced. This is
an actual failed implementation condition, not a completed matrix, a detector
accuracy result or an estimate of corpus-wide MT failure prevalence.

## Frozen attempt and evidence

The pre-output registration is
`results/hf-matched_none_limited-registration_20261118-0557.json`, committed in
`5864598`. The raw result is
`results/hf-matched_heuristic+perplexity+fast_detect_gpt_sentence_merge+noise+back_translation+synonym+instruct_paraphrase_20261118-0557.json`.
Its same-stem `.rewrites.jsonl` retains completed transformations and its empty
`.scores.jsonl` proves that scoring had not started. The complete attempt marker
is `results/hf-matched_none_limited-attempt_20261118-0557.json`.

`results/hf-matched_none_mt-limit-diagnosis_20261118-0601.json` references these
artifacts by SHA256 and records the exact input, failing forward leg, character
counts, model configuration and boundary flags. No model or detector inference
was performed for diagnosis.

## Observed failure

Main AI position15, saved corpus row29, is a Markdown table listing chocolate,
bananas and cupcakes with prices and quantities. The pinned original Marian
English-to-French model received69 tokens, used all69, and did not truncate its
input. It returned a complete decoder sequence of512 tokens, with EOS possibly
forced at the limit. Decoded text contains exactly one comma and508 hyphens.
No complete round trip or backward translation was available for this row.

The strict wrapper raised `ValueError: Back translation forward: output reached
512 tokens with EOS (possibly forced)`. The complete failed attempt measured
12.567220333992736 seconds. Archive counts are:

| Condition | Complete AI rewrites |
| --- | ---: |
| sentence_merge | 2,000 |
| noise | 2,000 |
| back_translation | 14 |
| synonym | 0, not reached |
| instruct_paraphrase | 0, not reached |

Detector score rows are zero. Qwen was not loaded or called. The failed row's
partial decoder output remains in the summary diagnostics; it is not inserted
as a completed rewrite or silently replaced with the original text.

The failure demonstrates decoder degeneration on this structured input, not an
input-length, permissions, download or memory failure. It provides no evidence
that increasing the cap would recover a meaningful translation. Do not retry
the same setting, disable the strict check or repair selected rows silently.

## Direction checkpoint

The recommended route is to retain this MT implementation as a documented
technical failure and register the remaining merge/noise/synonym/Qwen controls
as a four-condition main matrix. No detector outcome has been inspected, so
such a revision would not select arms by their measured detector effects.
It would need a new pre-output registration and an explicitly reduced contrast
family; it would not pass or erase the failed five-condition attempt.

The alternative is a newly specified structured-text handling design before
another MT attempt, with its own validation and registration. No such new design
has been executed. The maintainer subsequently chose the recommended four-control
route explicitly. `docs/p3_four_control_protocol.md` records the new dimensions
and registration requirements; the five-condition attempt remains failed.

Whichever route is chosen, retain original semantic qualification failures and
the narrowed quality-limited scope. One table failure is not a population rate
or a general claim that Marian cannot translate prose. The selected Alpaca
population includes structured responses; length matching does not itself make
every text suitable for a prose-oriented transformation.
