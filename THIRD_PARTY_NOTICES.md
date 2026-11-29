# Third-party notices

The existing repository LICENSE applies as stated and is not a replacement for upstream licenses. No model weights, corpus text, source-material PDFs, font files, or third-party repository snapshots are included in this release.

## Dataset and reading materials

The study uses [ASAP 2.0](https://github.com/scrosseye/ASAP_2.0), revision `060ab225ca0984c0bf43ff222bf6bb2bc6195b6f`, described by Crossley, Baffour, Burleigh, and King in *A large-scale corpus for assessing source-based writing quality: ASAP 2.0* (Assessing Writing, 2025), DOI [10.1016/j.asw.2025.100954](https://doi.org/10.1016/j.asw.2025.100954). The publisher lists CC BY 4.0 for the corpus. Obtain the corpus and source reading materials from the publisher, retain the required attribution, and check any separately credited source passages before redistribution. This release includes only selection IDs/hashes and derived numerical measurements, not essays, demographic metadata, or reading passages.

## Detector methods and models

The analytic Fast criterion follows [Fast-DetectGPT](https://github.com/baoguangsheng/fast-detect-gpt). This study uses a small self-sampling DistilGPT2 surrogate, not the original paper's evaluated model configuration. Other backends use the published HC3, RADAR, and Desklib checkpoints and their score orientation. Model IDs, immutable revisions, and parameters are listed in `experiments/flagship/models.json`. Each model's repository and model card govern access and usage.

- DistilGPT2: <https://huggingface.co/distilbert/distilgpt2>
- HC3: <https://huggingface.co/Hello-SimpleAI/chatgpt-detector-roberta>
- RADAR: <https://huggingface.co/TrustSafeAI/RADAR-Vicuna-7B>
- Desklib: <https://huggingface.co/desklib/ai-text-detector-v1.01>

## Generation and quality models

The study uses pinned MLX quantizations of Qwen3-8B, Mistral-7B-Instruct-v0.3, Gemma-2-9B-it, and Llama-3.1-8B-Instruct, plus all-MiniLM-L6-v2 and Pythia-160m-deduped for descriptive quality measures. Consult the exact model IDs and revisions in `models.json`, including upstream base-model and acceptable-use terms. No model license is replaced or extended by this repository's MIT license. Any access acceptance is the downloader's responsibility.

## Optional WordNet attack

The optional WordNet corpus is downloaded separately, not bundled. See the [Princeton WordNet license](https://wordnet.princeton.edu/license-and-commercial-use). The package checks the configured corpus ZIP's SHA256 before use.

## Figure rendering and dependencies

Matplotlib's bundled DejaVu Sans provides the portable default. Optional Arimo fonts are available from their upstream distribution under the SIL Open Font License 1.1. Font files and license copies must accompany any separate font redistribution. CairoSVG additionally requires the independently installed Cairo system library. Python and system dependencies retain their upstream licenses.
