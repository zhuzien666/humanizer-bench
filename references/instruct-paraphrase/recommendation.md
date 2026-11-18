# One MLX instruction-model candidate for a bounded fidelity pilot

Recommend only `mlx-community/Qwen3-8B-4bit`, model and tokenizer revision
`545dc4251c05440727734bcd94334791f6ab0192`. It is an existing MLX conversion of
the instruction-tuned hybrid `Qwen/Qwen3-8B`, with an explicit non-thinking
template path. This recommendation selects a resource-feasible candidate for
one preregistered quality pilot. It does not establish rewrite fidelity,
throughput or runtime compatibility on this machine.

The alternative below was inspected only as primary metadata. Do not run both
models, search multiple prompts or change settings in response to pilot outputs.
The root agent must freeze the single prompt, sampling, length and quality rules
before any model output. Existing failed explorations remain evidence.

## Pinned model metadata

| Property | Recommended Qwen3 | Metadata-only Qwen2.5 alternative |
| --- | --- | --- |
| Repository | `mlx-community/Qwen3-8B-4bit` | `mlx-community/Qwen2.5-7B-Instruct-4bit` |
| Revision | `545dc4251c05440727734bcd94334791f6ab0192` | `c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed` |
| Original parameter count | 8,190,735,360 | 7,615,616,512 |
| Quantized weight file | `model.safetensors`, 4,607,835,174 bytes (4.2914 GiB) | `model.safetensors`, 4,284,346,255 bytes (3.9901 GiB) |
| Weight LFS SHA256 | `f2d29621aab300336ad645567ff38c42aac755513006ef4e8a579cf7ef5256d8` | `86110f368236b53cf4c2336f991a85703b17bcc60bb75f292b4002ec0219f071` |
| Quantization | 4 bits, group size 64; current MLX-LM loader defaults absent mode to affine | 4 bits, group size 64; same default |
| Source architecture | 36 layers, 32 query heads / 8 KV heads, head width 128 | 28 layers, 28 query heads / 4 KV heads, head width 128 |
| Original license | Apache 2.0 | Apache 2.0 |
| Conversion version in publisher card | MLX-LM 0.24.0 | MLX-LM 0.18.1 |

Parameter counts above are from the corresponding original Qwen model metadata;
they are not counts of stored 4-bit integer elements. File sizes and LFS hashes
are the quantized repository API's declarations, not independently verified
downloaded weight hashes. No weight file was downloaded.

Primary sources: [Qwen3 conversion card](https://huggingface.co/mlx-community/Qwen3-8B-4bit/blob/545dc4251c05440727734bcd94334791f6ab0192/README.md),
[Qwen3 quantized config](https://huggingface.co/mlx-community/Qwen3-8B-4bit/blob/545dc4251c05440727734bcd94334791f6ab0192/config.json),
[Qwen2.5 conversion card](https://huggingface.co/mlx-community/Qwen2.5-7B-Instruct-4bit/blob/c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed/README.md).
The Qwen2.5 card's `base_model` metadata points to the non-Instruct name, while
its prose explicitly identifies the Instruct conversion; that discrepancy is
preserved rather than silently corrected.

The original Qwen3 materials are pinned to
`b968826d9c46dd6066d109eabc6255188de91218`, and Qwen2.5-Instruct materials to
`a09a35458c702b33eeacc393d103063234e8bc28`. Their actual `LICENSE` files are
archived here. Both identify Apache 2.0, resolving the generic-license ambiguity
encountered with the earlier Humarin candidate. The conversions' model cards
also declare Apache 2.0. MLX and MLX-LM source licenses are separately MIT.

## Non-thinking behavior and the exact template

The pinned Qwen3 conversion's `tokenizer_config.json` contains the
`enable_thinking is defined and enable_thinking is false` branch. A metadata-only
render with the existing Transformers 5.20.2 template compiler confirmed that:

1. `enable_thinking=False` preserves the complete supplied user message and
   ends the generation prompt with an empty, already closed thinking block.
2. `enable_thinking=True` leaves the assistant generation prefix open for its
   ordinary hybrid-mode behavior.

The rendered prompt examples, exact template SHA256 and method are saved in
`metadata_compatibility_audit.json`. No tokenizer vocabulary, model, MLX runtime
or inference was loaded for this check. For the later pilot, pass
`add_generation_prompt=True`, `enable_thinking=False` and the exact frozen chat
messages explicitly. A textual `/no_think` request alone is weaker evidence
than this template switch. The empty `<think>` block belongs to the prompt;
it is not generated reasoning and must be distinguished in provenance. Save
raw generated tokens/text and record unexpected thinking or wrapper output
rather than silently remove content.

The original [Qwen3 instructions](https://huggingface.co/Qwen/Qwen3-8B/blob/b968826d9c46dd6066d109eabc6255188de91218/README.md)
describe this hard switch and recommend non-thinking sampling at temperature
0.7, top-p 0.8, top-k 20, min-p 0. These are publisher defaults for consideration
before freezing the one pilot, not paraphrase-quality measurements. The scout
does not choose a prompt or compare sampling outputs. Qwen2.5-Instruct is
inherently non-thinking and has no corresponding switch in its saved template.

Qwen3's tokenizer declares 131,072 tokens, while its config has 40,960 positions;
the original card describes 32,768 native context and a separate YaRN extension.
Do not interpret the tokenizer number as a safe memory budget on this machine.
This short-text pilot does not require long-context extensions.

## Current runtime compatibility evidence

The existing environment has Python 3.12, Transformers 5.20.2, Tokenizers 0.23.3,
NumPy 2.5.4 and Hugging Face Hub 2.2.0. At this scout's initial check, MLX,
MLX-Metal and MLX-LM were absent. Root subsequently installed MLX 0.32.4,
MLX-Metal 0.32.4 and MLX-LM 0.32.2 and recorded a successful native runtime/GPU
smoke check in `results/local_none_resource-probe_20261118-0314.json`.
Transformers 5.20.2 and PyTorch 2.14.1 remained unchanged. This scout read and
hash-linked that record; it did not install packages or run the GPU check.

The current published MLX-LM release is **0.32.2**, requiring Python >=3.11,
Transformers >=5.7.0 and MLX >=0.32.2 on Darwin. Thus the existing Python and
Transformers satisfy its declared constraints; a Transformers downgrade is not
indicated. The inspected release source is pinned to
`93e6d4a6447b3080861985947f0820e76fcb957d`. It includes:

- `load(..., revision=..., trust_remote_code=False)` for immutable model loading;
- a built-in Qwen3 implementation that handles the Transformers 5
  `rope_parameters` representation;
- a tokenizer wrapper that forwards `enable_thinking` to the chat template;
- streaming generation with token IDs, finish reason and peak-memory fields.

The current MLX release is **0.32.4**, source commit
`36969c094354086e15d2a327a9c50feb20b9cf11`. PyPI lists a native Python 3.12,
ARM64, macOS 26 wheel and its matching MLX-Metal 0.32.4 dependency. The latter's
macOS 26 ARM64 wheel is 78,106,861 bytes. The official installation guide
requires native Apple Silicon Python and macOS >=14. These metadata and root's
recorded smoke check support use of that pinned runtime. The smoke check did
not load a language model and therefore does not establish checkpoint load or
generation compatibility. No global-setting change is part of this proposal.

Primary runtime sources: [MLX-LM release requirements](https://github.com/ml-explore/mlx-lm/blob/93e6d4a6447b3080861985947f0820e76fcb957d/pyproject.toml),
[MLX-LM loader](https://github.com/ml-explore/mlx-lm/blob/93e6d4a6447b3080861985947f0820e76fcb957d/mlx_lm/utils.py),
[official MLX installation guide](https://github.com/ml-explore/mlx/blob/36969c094354086e15d2a327a9c50feb20b9cf11/docs/src/install.rst).

## Resource judgment and next checkpoint

The archived root resource probe identifies an Apple M5 with 16 GiB unified
memory and 10 CPU cores. Expanded local execution exposes MPS and MLX's GPU;
the earlier restricted MPS result was false. The MLX device is `Device(gpu, 0)`,
its three-element arithmetic returned the expected 14, and its reported
recommended working-set limit is 12,713,115,648 bytes. The Hugging Face cache
had 52,953,419,776 bytes free. This scout did not repeat the probe. Subsequent
model execution needs the same GPU-capable execution permissions. The tiny
arithmetic check is evidence of device access, not language-model performance.

Qwen3's weights occupy about 4.29 GiB on disk. With a two-byte KV-cache element,
its ordinary cache estimate is `2 * 36 layers * 8 KV heads * 128 * 2 bytes`, or
144 KiB per cached token; 4,096 total cached tokens need approximately 0.5625
GiB. This is a transparent architectural estimate, not peak-memory measurement:
prefill workspaces, activations, allocator/cache overhead, model loading and
other applications add memory. Keep a bounded total prompt-plus-output budget,
one request at a time and a fresh cache per original text. Do not infer that
the advertised full context fits in 16 GiB, or enable an eviction policy that
silently changes the input context.

The roughly 0.30 GiB weight premium over Qwen2.5 is modest at a short bounded
context. Combined with the verified hard non-thinking path and current built-in
runtime support, it supports selecting the user's preferred Qwen3 candidate.
No comparative fidelity claim is made. Root's native import and Metal resource
checkpoint has passed. Next, root can download this one weight file and record
actual weight hashes, load time and memory before a single fixed 32-row
quality/speed pilot. A failed load or fidelity checkpoint stays failed.

For a later authorized model download, use this same immutable revision for
`config.json`, `model.safetensors`, `model.safetensors.index.json`,
`tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`,
`added_tokens.json`, `vocab.json` and `merges.txt`; retain the card and original
license. Do not download the 16.38 GB original BF16 model or the alternative
candidate. Every downloaded weight/tokenizer byte must then be hashed locally.

This scout saved small primary metadata/source/license files and performed only
template rendering and arithmetic. No package installation, large model weight,
GPU computation, model inference, corpus inspection, detector score, project
code/config edit or confirmation output access occurred.
