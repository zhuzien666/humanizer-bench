# One dedicated local paraphraser trial

The maintainer authorized one additional dedicated local rewriting-model trial
after the failed MT/contextual lexical explorations. This is a paraphrase attack
candidate, not a reproduction of back-translation and not a second synonym
attack. No earlier result is replaced. The unresolved lexical-attack qualification
gap remains visible. P1 rows and the P2 cutoff remain frozen.

## Single candidate, fixed before its first output

Use `humarin/chatgpt_paraphraser_on_T5_base`, model and tokenizer revision
`d3ab1136f6c3d3d2f8031d07551d2054a5372a50`. The pinned primary card/config and
the alternative-candidate rationale are archived in `references/paraphrase-pilot/`.
The model is a locally executed T5-base paraphrase fine-tune. Its publisher's
quality claims are not evidence that it works on this corpus. The card identifies
the license only as generic `openrail`; do not invent a more specific license.

Pass the literal prefix `paraphrase: ` followed by the complete original text,
including its original lists, punctuation and newlines. One input yields one
generation call and one returned sequence. Do not split sentences, chunk inputs,
fall back to identity, select among multiple candidates, repair text manually,
or retry based on quality. Preserve unchanged outputs in every denominator.

The explicit inference configuration is:

```json
{
  "device": "cpu",
  "dtype": "float32",
  "torch_num_threads": 4,
  "seed": 0,
  "max_input_tokens": 512,
  "max_new_tokens": 512,
  "min_new_tokens": 0,
  "num_beams": 5,
  "early_stopping": true,
  "do_sample": false,
  "num_return_sequences": 1,
  "repetition_penalty": 1.0,
  "no_repeat_ngram_size": 0
}
```

The model config supplies a normal paraphrase beam setting of five and the
prefix above. Its README's diverse-group/multiple-output recipe is not reproduced:
that search is not an ordinary built-in T5 generation path in this installed
Transformers version. No remote custom-generation code is used. Repetition
penalties are disabled in advance because repeated terms, names and numbers may
be necessary content. The output cap is larger than the card's 128-token example
to expose natural termination without cutting off longer corpus passages. These
are declared implementation choices, not changes selected after seeing outputs.

Count all prompt and special tokens toward the 512-token input cap. Encode with
`truncation=False`; an over-cap input fails before generation. The decoder begins
with one start token; `max_new_tokens` counts subsequent tokens, including EOS.
Treat reaching the cap as failure even with EOS, because a forced EOS can hide
an output limit. A nonblank input producing blank decoded text also fails.
Save all diagnostics and the raw output before reporting a failure. There is no
automatic cap increase or retry. Decode with special tokens removed and
`clean_up_tokenization_spaces=False`; the final output is exactly that decoded
string, with no extra cleanup or factual correction.

## Exploration, cost and untouched confirmation

Use the existing hash-frozen exploration group in
`results/hf-matched_none_quality-split_20261118-0156.json`: the original 32 AI
development rows, seed 29. No detector is scored. Save every output as it
completes, actual corpus identity, model/prompt/configuration, versions, UTC time,
code commit, resource hashes, load-inclusive time and per-generation time.
Report measured throughput and a conditional 2,000-text cost projection,
distinguishing the projection from an executed full run.

Inspect every original/output pair for preserved propositions, entities, numbers,
negation, comparisons, mathematical statements, lists, code, new explanations,
omissions and attempted source corrections. Root and a separate agent save their
judgments before any reconciliation. These are AI-assisted checks, not human
annotation or a population fidelity guarantee. The original 32 have already been
used for attack exploration; this trial is not an independent test result.

Apply the existing MT-style project screen without changing it: in 32 outputs,
meaning preserved at least 29, readability not degraded at least 31, effective
lexical changes at least 11, zero severe new core-meaning errors and zero new
globally broken outputs. Uncertain meaning is not preserved. Report raw
readability, no-degradation, meaning/no-degradation intersection and
changed-output-only quality separately. The synonym-specific 1% word requirement
does not become a new paraphraser rule.

Only after a recorded successful exploration decision, lock this same single
configuration and generate the untouched 64-row confirmation group once. Its
minimum counts are 58 meaning-preserved, 61 not-degraded and 22 effectively
changed, with zero severe/broken/technical failures. No output-dependent prompt,
model, beam, postprocessing or retry changes are permitted on those 64. A failed
trial or confirmation is preserved and reported rather than tuned until green.

Whether this candidate replaces MT in the main P3 matrix is decided from these
quality and cost records before inspecting attacked-text detector outcomes.
The main matrix and the separately agreed RAID validation remain later work.
