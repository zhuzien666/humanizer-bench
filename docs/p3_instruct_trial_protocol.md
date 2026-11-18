# One stronger local instruction-model trial

After the dedicated T5 candidate failed quality qualification, the maintainer
authorized one stronger local instruction-model trial. This is a separate
candidate with one fixed prompt, not a continuation of prompt search on a
confirmation set. Earlier failures remain unchanged. The main P3 matrix, P1
corpus and P2 cutoff are not modified by this trial.

## Resources and fixed model

`results/local_none_resource-probe_20261118-0314.json` records the actual M5,
16-GiB machine and successful tiny MLX GPU arithmetic. Accelerator availability
was false in restricted execution and true with approved expanded local access;
the earlier CPU-only premise was therefore incomplete. GPU work uses that
necessary execution access without persistent global configuration changes.

The sole candidate is `mlx-community/Qwen3-8B-4bit`, revision
`545dc4251c05440727734bcd94334791f6ab0192`, with its tokenizer from the same
snapshot. The 4,607,835,174-byte weight file has SHA256
`f2d29621aab300336ad645567ff38c42aac755513006ef4e8a579cf7ef5256d8`.
Use the saved 4-bit, group-size-64 quantization configuration, not a silently
substituted full-precision or differently quantized checkpoint. Primary cards,
the base Apache-2.0 license and runtime-source evidence are archived in
`references/instruct-paraphrase/`. Runtime is MLX 0.32.4 / MLX-LM 0.32.2 on the
local GPU. Existing torch/transformers/datasets versions remain unchanged.

## Exact fixed input and decoding

Use this literal system message:

```text
You are a careful English copy editor. Paraphrase the passage supplied by the user without changing its meaning. Retain every substantive statement, relationship, qualification, named entity, number, unit, mathematical expression, code fragment, and list item. Do not add information, omit details, correct factual claims, or answer questions in the passage. Rephrase wording and sentence structure where safe; preserve a phrase exactly when changing it could change its meaning. Return only the rewritten passage, with no preface, commentary, quotation wrapper, or reasoning.
```

The user message is the literal prefix `Paraphrase this passage:\n\n` (two actual
newline characters), followed by the complete original text. There is no suffix,
sentence splitting, chunking, source-specific exception list or conversation
history. Serialize these two messages with the pinned tokenizer's chat template,
`add_generation_prompt=True` and `enable_thinking=False`. The latter inserts the
template's empty thinking block into the prompt; it does not authorize removing
generated reasoning later. Save both messages, the complete serialized prompt
and actual token IDs. Encode the serialized prompt with `add_special_tokens=False`
and pass those IDs directly to the generation API, avoiding another inferred BOS.

Use one `stream_generate` call per text, `make_sampler(temp=0.0)` (argmax), seed 0,
maximum 4,096 input tokens including the entire chat template, and maximum 512 new
tokens including terminal EOS. Use no draft model, custom logits processor,
repetition penalty, shared prompt cache, previous-text history, sampling search
or multiple returned candidates. Model/tokenizer loading disallows remote code.
Explicitly record actual configuration, model dtype/quantization, device,
template hash and runtime versions.

Concatenate all emitted text segments exactly. Save every generated token ID,
including the terminal token, finish reason and raw decoded output. The final
text is that raw string. Do not strip a preface, quotation wrapper, reasoning
block or whitespace; do not repair or retry it. Input over the fixed cap fails
before generation. A length finish, token count at the cap even with EOS, blank
output or invalid stream termination fails with the partial record retained.
EOS must explain a natural stop. Technical failures are not silently converted
to identity outputs. Save load/generation/total times and peak GPU memory.

## Quality sequence and interpretation

First use only the original 32 exploration IDs in the hash-frozen quality split
`results/hf-matched_none_quality-split_20261118-0156.json`. No detector is scored.
Keep one model/template/configuration throughout; do not tune it after the first
outputs. Root and a separate agent inspect every pair, retain separate labels
and record any review-order limitations. This repeatedly used development sample
and AI-assisted review do not establish population fidelity or human consensus.

The existing MT-style screen is unchanged: at least 29/32 meanings preserved,
31/32 with readability not degraded, 11/32 effective lexical changes, and zero
severe new meaning errors, globally broken outputs or technical failures.
Uncertain meaning does not count as preserved. Report raw readability,
meaning/no-degradation intersection and changed-output-only counts as well.

Only after this fixed candidate passes the recorded exploration decision may
the existing 64-row confirmation group be generated once with exactly the same
configuration. Its minimum counts remain 58 meaning-preserved, 61 not-degraded
and 22 effectively changed, with zero severe/broken/technical failures. Failure
does not reopen that group for tuning. Do not inspect attacked-text detector
outcomes to select or qualify the rewriting model.

This single paraphrase candidate does not automatically supply a qualified
synonym-substitution attack. Any eventual main-matrix attack choice and claim
scope must retain that outstanding distinction. Cost projections from the pilot
are explicitly conditional; the full P3/RAID runs are not implied by a pilot.

## Pre-inference verifier correction

The first token preflight,
`results/hf-matched_none_instruct-token-preflight_20261118-0322.json`, is retained
as failed. Its new verifier compared a Python ID list directly with Transformers
5's default `BatchEncoding` return object. A read-only diagnostic confirmed that
the contained `input_ids` were identical and that `return_dict=False` returns
the same list, as the MLX tokenizer wrapper explicitly requests.

The corrected preflight separately checks both the default object's IDs and the
explicit-list API against encoding the full serialized prompt. It passes all
32 exploration and 2,000 fixed test-AI inputs, with maxima 231 and 294 tokens;
the artifact is
`results/hf-matched_none_instruct-token-preflight-corrected_20261118-0324.json`.
This corrects the verifier's return-type handling, not a token, prompt, model,
cap or numerical tolerance. No language-model output was generated before these
checks reconciled, and the original failure is not overwritten.
