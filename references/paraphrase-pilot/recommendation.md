# One local paraphraser candidate for the next quality pilot

Recommendation: try only `humarin/chatgpt_paraphraser_on_T5_base`, pinned to
`d3ab1136f6c3d3d2f8031d07551d2054a5372a50`, on CPU float32. This is a candidate
selection based on architecture, file size and documented input support. It is
not evidence that its rewrites preserve meaning or that its speed is acceptable.
The maintainer-authorized sequence remains the original 32-row development
quality/speed pilot, followed by the untouched 64-row confirmation only if the
first stage qualifies. Do not run a second model or search prompts after seeing
these outputs without a new decision.

## Fixed primary-source comparison

| Property | Humarin T5 paraphraser | tuner007 Pegasus paraphraser |
| --- | --- | --- |
| Revision, model and tokenizer | `d3ab1136f6c3d3d2f8031d07551d2054a5372a50` | `0159e2949ca73657a2f1329898f51b7bb53b9ab2` |
| Built-in architecture | `T5ForConditionalGeneration`; encoder/decoder 12 layers each, width 768 | `PegasusForConditionalGeneration`; encoder/decoder 16 layers each, width 1024 |
| Parameter count | 222,903,552; HF safetensors metadata | 568,822,784 total, of which 568,699,904 trainable; config-only meta-device count, no weights or inference |
| Available weight file | `model.safetensors`, 891,644,880 bytes, F32 | `pytorch_model.bin`, 2,275,437,102 bytes; no safetensors in author repository |
| Tokenizer-declared input maximum | 512 tokens; T5 uses relative positions, so this is the saved tokenizer/config convention rather than a learned absolute-position-table boundary | 60 tokens; both tokenizer and `max_position_embeddings` specify 60 |
| Author demonstration/training length | Demonstration caps input/output at 128; training metadata also lists 128 | Demonstration caps input/output at 60 |
| Saved decoding details | `config.task_specific_params.paraphrase`: prefix, ordinary 5-beam decoding, early stopping, maximum 128 | Model config: 8 beams, length penalty 0.8, maximum 60; README example instead requests 10 beams and 10 outputs |
| Card-declared license | Generic `openrail` family; exact variant/text is not specified | `apache-2.0` |

Primary model materials: [Humarin model card](https://huggingface.co/humarin/chatgpt_paraphraser_on_T5_base/blob/d3ab1136f6c3d3d2f8031d07551d2054a5372a50/README.md),
[Humarin config](https://huggingface.co/humarin/chatgpt_paraphraser_on_T5_base/blob/d3ab1136f6c3d3d2f8031d07551d2054a5372a50/config.json),
[Pegasus card](https://huggingface.co/tuner007/pegasus_paraphrase/blob/0159e2949ca73657a2f1329898f51b7bb53b9ab2/README.md),
[Pegasus config](https://huggingface.co/tuner007/pegasus_paraphrase/blob/0159e2949ca73657a2f1329898f51b7bb53b9ab2/config.json).
All downloaded bytes and the API file-size metadata are archived in this directory
with SHA256, source/resolved URL and UTC time in `manifest.json`.

Pegasus is 2.55 times the parameter count and its 60-token support is restrictive
for this corpus. Humarin therefore offers the more practical single CPU pilot.
No runtime, peak-memory or quality measurement has been made in this scout.
Its weight memory alone is approximately 0.89 GB before activations, caches,
beam state and framework overhead; this is not an estimate of peak process RAM.

## Transformers 5 compatibility and a single proposed decoding variant

The actual installed versions are Transformers 5.20.2, PyTorch 2.14.1,
Tokenizers 0.23.3 and SentencePiece 0.2.2. Both architectures remain in the
built-in `AutoModelForSeq2SeqLM` mapping. Use that direct API with a tokenizer;
neither a causal-LM loader nor the removed `text2text-generation` pipeline is
appropriate. The Humarin card's top-level `text-generation` tag is misleading
for its encoder-decoder architecture.

Humarin's README uses five diverse beam groups, five returned candidates,
repetition penalty 10, diversity penalty 3 and no-repeat bigrams. In this
installed Transformers version, grouped beams select an external custom
generation repository and require trusted remote code. The current
[official migration implementation](https://huggingface.co/transformers-community/group-beam-search/blob/2feaa48c7b74a921ee82201feebea7d5d5e72391/README.md)
declares decoder-only compatibility, so it is not a verified drop-in solution
for T5. No such custom code was downloaded or executed here.

For the one pilot, propose the ordinary beam settings already provided in the
pinned model's paraphrase task config: fixed `paraphrase: ` prefix,
`num_beams=5`, `early_stopping=True`, `max_length=128`. Explicitly freeze
`do_sample=False`, `num_return_sequences=1`, `repetition_penalty=1.0`,
`no_repeat_ngram_size=0`, `length_penalty=1.0`; omit temperature, diversity and
grouped-beam arguments. Use CPU float32, `eval()` and inference mode. This is a
predeclared ordinary-beam variant, not a reproduction of the README's diverse
candidate set. Config task parameters are evidence for the choice; direct
`generate()` should receive the explicit settings rather than assume the task
section applies automatically.

Use the fixed sentence segmentation policy, retain every sentence and preserve
order. For this conservative pilot, count complete prefixed input tokens before
truncation and require at most 128, including special tokens. Do not silently
truncate, expand limits, retry a different prompt or choose an alternate beam
after seeing an output. Record any over-limit sentence as a pilot failure for
the frozen setting. Reject blank output for nonblank input and any output-cap
hit, including EOS at the cap. Save the input/output text, sentence alignment,
token counts, EOS events, generation configuration, requested/resolved revision
and wall time. A 512-token tokenizer convention does not establish successful
paraphrasing at lengths beyond the documented 128-token training setting.

The author's own examples include altered dates, changed participant roles and
an incomplete output. A dedicated paraphrasing objective therefore supplies no
semantic guarantee. Preserve the existing score-blind proposition/entity/number/
negation/readability review, and report unchanged outputs separately. This
candidate is selected before new outputs; detector scores must not enter the
selection or quality decision.

## License evidence and later download allowlist

Neither author repository contains a standalone license file. The official
[Hub license table](https://huggingface.co/docs/hub/repositories-licenses) defines
`openrail` as a license family, not a particular OpenRAIL-M variant. The Humarin
card and generic-family evidence are preserved without inventing exact terms or
substituting the T5 base model's license. This uncertainty must remain explicit
in provenance; these files do not establish redistribution rights for weights.
Pegasus's Apache 2.0 declaration and the official Apache 2.0 text are archived.

For Humarin only, a later authorized model download needs `config.json`,
`generation_config.json`, `model.safetensors`, `tokenizer.json`,
`tokenizer_config.json`, `special_tokens_map.json`, and `spiece.model` for the
slow/fallback tokenizer. Retain the card for attribution. Do not also download
the duplicate `pytorch_model.bin`. The safetensors LFS SHA256 recorded by the
primary API is `0c4a0d30c593e107ff30cfb9ff8aad73cccfd5dc33243e3c3a8ebc45ebd3c185`.
All files must use the same pinned model revision.

Only small primary metadata, license evidence and local library-source excerpts
were saved here. No large weight file, model inference, detector score, test,
quality pilot, code/config modification or external service execution occurred.
