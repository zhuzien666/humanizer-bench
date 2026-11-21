# Sources and scope of this local trial bundle

The humanizer-bench software is MIT licensed; see `LICENSE`. The installed wheel's
metadata retains the project authors and original package description. This local
bundle is an additional research example; it does not change the teaching CLI or
README. No release, public upload, external user adoption or journal submission is
implied by creating this file.

The human essays derive from ASAP 2.0 (Crossley and collaborators), original
repository https://github.com/scrosseye/ASAP_2.0 and paper
https://zenodo.org/records/14781349 . The locally retained source README declares
CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); it is included verbatim
as `reference/asap2_README.md`. Retain that attribution and underlying source-text
boundaries. Texts are a sampled, normalized JSONL adaptation for task23349
(Car-Free Cities), with original source IDs preserved. Original collection dates
and author reuse are not independently verified. The project MIT license does
not replace dataset/source-text terms. This bundle is prepared locally for a
maintainer-controlled trial; it is not a licensing audit for a public release.

Qwen3-8B and Mistral-7B-Instruct-v0.3 outputs were generated locally from the same
assignment and textual source materials. Pinned generator IDs, revisions and
settings are in `reference/corpus_preparation.json` and the original input rows.
The two detector adaptations use distilgpt2/Fast-DetectGPT-style scoring and
HC3 RoBERTa with full-document character-weighted chunk means. Original summary
JSONs preserve detector/attack models, versions, thresholds, seeds, timings and
producer commits. No model weights are included or needed here.

Each input/summary/score/rewrite file is copied byte-for-byte. Physical filenames
are shortened and paths relocated using `bundle.json`; original content/labels
are not relabeled. The reference analysis, acceptance and validation are unchanged
historical evidence. Analysis code contains only the new path-location support
and Git-optional provenance behavior; the statistical computations are unchanged.
Recomputed receipts record the actual new script hash and environment. The
historical source Gate is not presented as a Gate on today's modified code.
The revised summary adds metric explanations and measured-count examples in
response to the first external Codex-assisted trial. Its counts are reconstructed
from archived scores; statistical methods and original numerical evidence are
unchanged. The original trial package and returned outputs remain preserved.

Humanizer fidelity failures and weak/unchanged transformations limit the example.
See `reference/report.md`, `reference/rewrite_quality.json` and
`reference/rewrite_profile.json`. The saved quality notes are single AI-assisted
assessments, not independent human annotations. This software demonstration does
not establish non-native-writer bias, a universal model ranking, semantic
equivalence of attacks or detector internal mechanisms.

The software and trial materials were prepared with OpenAI Codex assistance;
the maintainer made research-scope choices. Human tester feedback is blank until
an actual person conducts the trial and discloses assistance. The program performs
local file I/O only; nothing is sent to the authors or elsewhere.
