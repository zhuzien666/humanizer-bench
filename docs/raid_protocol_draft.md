# Draft: small RAID transfer replication after P3

This fixes the intended replication scope before inspecting P3 attack results.
Complete the current P3 study first. This document does not report RAID detector
measurements, and no RAID cohort has yet been frozen or scored. The final P3 attack
configuration and its hash must be inserted before replication begins.

## Sources and their limits

The primary paper is [Dugan et al., ACL 2024](https://aclanthology.org/2024.acl-long.674/).
The local paper, dataset card, author code and retrieval evidence are in
`references/raid/`; `references/raid/manifest.json` records URLs, UTC timestamps,
file hashes and unsuccessful access attempts.

- Author code: `liamdugan/raid`, commit
  `84c2ea413752a39def012394a0ce905c8a692b05`.
- Hugging Face dataset: `liamdugan/raid`, revision
  `865cac74188466cb0c3b7574a10204007b57a459`.
- Observed converted-Parquet revision:
  `5008b2d167f74bfd4ceff6b3b0512b7097d7cbb1`; its train export is partial.

The [dataset card](https://huggingface.co/datasets/liamdugan/raid) defines
`source_id` as the human-source identifier. The author's archived
`generation/initialize.py` constructs each AI prompt from that human document's
title and domain. These are title/domain-linked source pairs, not semantic rewrites
or identical-prefix continuations. The paper explicitly avoids fixing generation
length. Context linkage therefore does not remove length differences.

## Fixed cohort

Use the public labeled **train** partition, with **500 unique source pairs**:
250 news pairs and 250 reviews pairs. Each pair contains one human document and
one clean AI generation. Fix the AI condition to:

```json
{
  "model": "gpt3",
  "decoding": "sampling",
  "repetition_penalty": "no",
  "attack": "none",
  "domains": ["news", "reviews"],
  "pairs_per_domain": 250,
  "selection_seed": 0
}
```

Join `AI.source_id == human.id`, with `human.model == "human"` and
`human.attack == "none"`. Verify that the human's `source_id` equals its own ID,
both members have the same domain and title, and each selected condition has
exactly one nonblank AI generation and one nonblank human source. Do not join by
row position or use `adv_source_id` as the human-source key.

Before selecting, exclude pairs whose text hashes overlap the P1 test corpus,
the P2 development corpus, or numerical probes. Enumerate the complete eligible
source IDs in each domain. Sort by the hexadecimal SHA256 of the UTF-8 string
`"0\0" + domain + "\0" + source_id` and select the first 250. Preserve complete
pairs and use no replacement. Candidate counts and all exclusions must be recorded.
If either domain lacks 250 valid pairs, stop and report the shortage; do not change
the generator, decoding rule or domains after seeing detector results.

Save the fixed texts and their original UUIDs, `source_id`, AI generation ID,
domain, model, decoding, repetition penalty, title, prompt, label, pair ID,
sequential row ID and text hashes to a local corpus archive. Record exact-text
duplicates within/across labels and prevent repeated text from being represented
as independent supporting evidence. The corpus manifest must include its complete
SHA256, the publisher-file SHA256, actual cohort counts and selection rule.

The author metadata establishes that the specified model/decoding conditions are
part of RAID. This scout has not counted the full eligible news/reviews pool;
500-pair availability remains a validation condition, not an assumed result.

## Data retrieval without the attacked 11.8 GB release

The author's [download instructions](https://github.com/liamdugan/raid/blob/84c2ea413752a39def012394a0ce905c8a692b05/README.md)
provide `https://dataset.raid-bench.xyz/train_none.csv`. A local HEAD probe observed
**801,662,741 bytes**, ETag `"a3b0661bddab1f7e63499e8f309c5eb4-8"` and Last-Modified
`Tue, 04 Jun 2024 20:20:08 GMT`. This is a separate publisher-hosted snapshot;
its bytes must not be represented as pinned by the Hugging Face revision above.

The Hugging Face row-preview and Parquet-list endpoints worked during scouting.
The filter endpoint returned HTTP 500 with an authentication-check timeout message.
The train Parquet export is explicitly partial, so its contents cannot establish
the complete eligible pool for both chosen domains. A publisher byte-range probe
returned HTTP 200 despite advertising range support; it was closed after reading
a small prefix. Do not rely on arbitrary byte slicing to reconstruct quoted,
multiline CSV rows or keep retrying the same failed filter requests.

After current P3 finishes, one bounded attempt at the filtered route is reasonable.
If complete, version-identifiable filtered access remains unavailable, download
the **no-adversarial 802 MB CSV once** into the authorized local corpus cache,
not into the Git repository. Stream the transfer to a temporary file while
computing SHA256, verify its byte count and completion, then retain it under its
observed hash. Preserve headers and UTC retrieval metadata. Parse with a proper
multiline CSV reader, retain the chosen domains/condition, and join the source
UUIDs after the full pass. No `raid-bench` package installation, external detector
service, leaderboard submission or 11.8 GB attacked dataset is needed.

## Frozen detectors and attacks

Use all three P3 detectors and the same four finalized attacks: sentence merging,
noise, back-translation and synonym substitution. Apply attacks only to AI rows,
once per condition; share byte-identical rewrites across detectors. Use the
quality-validated P3 model revisions, dictionaries, rates, seeds and generation
limits unchanged. Do not select attacks for RAID according to their P3 effects.
The dataset's own attacked rows are outside this replication.

Keep the existing heuristic and perplexity decision thresholds at 0.5, and use
the already frozen Fast-DetectGPT raw cutoff **-0.3237347833091946** from
`results/hf-matched_fast_detect_gpt_clean_20261117-2155.calibration.json`.
There is no RAID threshold fitting. Preserve the same short-input guards,
512-token scoring caps, pinned distilgpt2 checkpoint, production float64
statistics and accompanying author-float32 diagnostics. This measures transfer
of the existing system; weaker results must remain visible.

Before inference, archive a replication configuration containing the actual
corpus and P3 protocol hashes. Preserve clean text, every rewrite, per-row scores,
neutral-state flags, quality diagnostics and actual detector input-length flags.
Use the same strict MT truncation/length-limit checks and explicit quality
limitations as in the finalized P3 study.

## Length audit and reporting

Report the two classes' word and Unicode-character Q1, median and Q3, exact and
fixed-bin overlap, KS distance, and the existing stump/histogram length probes.
Use five folds that keep each source pair together; report pooled and per-domain
results. Record detector-token length distributions and the fraction exceeding
the fixed 512-token scoring cap. Do not silently crop, repair or re-pair the
cohort to improve its length audit. If length still separates the classes,
quantify it and limit the replication claim accordingly.

The primary replication contains the same twelve detector/attack cells as P3.
Report clean and attacked accuracy, FPR, AUROC, abstention, and clean-minus-attacked
drop. Use 1,000 shared bootstrap draws, seed 0: resample source-pair IDs within
each domain, keeping its 250-pair allocation, both labels, and every condition
together. Compute differences from paired draws, including detector contrasts;
do not subtract marginal intervals. Clearly distinguish these natural source
blocks from P1's length-matching blocks.

Present pooled and domain-specific estimates with their uncertainty. Do not
retune because transferred accuracy or AUROC is poor. Noise remains a destructive
control. This study concerns one generator and two English domains; it does not
establish performance over all RAID models, domains, decoding strategies or
adversarial attacks, and its fixed P1-derived cutoff is not an official RAID
leaderboard calibration.
