# RAID cohort preparation and tokenizer-only readiness

This report records data preparation only. No RAID detector, attack or model
forward has run. The current P3 attack route is not changed here. The measured
sources are the result artifacts below; the earlier `raid_source_readiness.md`
is a historical local-inventory report, not the current download status.

## Source and frozen cohort

The publisher's complete clean labeled train file was downloaded once from
`https://dataset.raid-bench.xyz/train_none.csv`: **801,662,741 bytes**, SHA256
`c5467bca6fc7f5c728c676450c7f84ce401df6c6ccc6d82c47e3b5f3c6d6fce4`.
The cache is `.cache/corpora/raid/train_none-<SHA256>.csv`. HTTP status, length,
ETag, Last-Modified, request conditions, EOF completion, wall time and complete
producer source are saved in
`results/raid_none_source-download_20261118-0538.json`
(SHA256 `e218a72c0688fca21c75869e1498215da37f1bb4518d655fe0b76df625737b01`).
These identify an actual publisher snapshot; it is not represented as the
separately pinned Hugging Face dataset commit.

`results/raid_source-paired_none_20261118-0549.json`
(SHA256 `5073b3fd003701de9f7a34b39c9a0f4c811caa09f22162a3547b1fce1be44b92`)
records a complete CSV census of 467,985 rows. The fixed
`gpt3 / sampling / no / none` condition has 1,780 eligible news source pairs
and 943 eligible reviews source pairs. No target-condition ambiguity, exact
duplicate row or prior-study overlap was found. The selection uses the
predeclared global source hash order, exact-text uniqueness across both labels
and domains, and the fixed quota of 250 pairs per domain. All 2,723 eligible
source pairs and 2,223 quota exclusions are recorded.

The frozen corpus is
`results/raid_source-paired_none_20261118-0549.corpus.jsonl`, SHA256
`849a1e566a7355773d2aeb4e8116c5f299ec540f51cde62298ecf23877fd8071`.
It contains 500 source pairs and 1,000 texts, with 1,000 unique text hashes and
original UUIDs. Both members share the source UUID and fold. Five folds each
contain 50 news pairs and 50 reviews pairs. All source fields, title, prompt,
parent/generation UUIDs, labels, selection hashes and original texts are saved.
No length filter, cropping or semantic matching was applied.

Exact-text exclusions use 4,815 unique hashes from the following frozen sources:

| Exclusion source | File SHA256 |
| --- | --- |
| P1 test corpus, 4,000 texts | `fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f` |
| P2 development corpus, 800 texts | `0c6d3eaffc2121b8bdd27b1f6983b5129c2e7a60a4ed50dff26f988cfa35e969` |
| Numerical diagnosis, 15 inputs | `847b80ee6ed1cbdde6d461bc8e99c3f2f08643202bae765910d0cfed6bea92c9` |
| Author validation, the same 15 inputs | `c431c1c6628d512f86104ea77acc1d81bf839b1b16f97ab5db33f27a5c530a42` |

The exact paths and every exclusion text hash are in the preparation JSON.
There are 499 distinct `(domain, title)` values: two news source pairs share
one title. Source linkage and exact-text uniqueness do not establish independent
topics or semantic equivalence. The dataset's `gpt3` and `news` tags are retained;
the README/paper backend and news-source discrepancies remain unresolved.

## Preserved failure and JSONL boundary correction

The first preparation, `results/raid_source-paired_none_20261118-0543.json`,
failed at `SavedCorpusDataset` replay. Its already-written corpus was valid
physical-LF JSONL, but five human texts contain 15 U+0085 characters. Python's
`str.splitlines()` incorrectly split those characters into extra records.

The original failed JSON and corpus remain unchanged. A standard-library-only
`humanizer_bench._jsonl.iter_jsonl` now separates records only at physical LF;
the affected corpus/cache/analysis readers use it. Writers and original text
were not changed. The successful later corpus has **the same complete byte
hash** as the failed attempt's corpus, demonstrating that the correction did
not rewrite, strip or escape away source content. New regression properties
cover Unicode NEL/line/paragraph separators, CRLF/no final LF, invalid blank
records and a raw-text matrix/cache/analysis round trip.

## Tokenizer-only measurements

`results/raid_source-paired_tokenizers_none_20261118-0551.json`
(SHA256 `bf14fdbd9130d0003077599eaad81ec552462e4d28a9b6751a34cadb8116754e`)
uses local-only tokenizers from the existing P3 model revisions. It saves all
1,000 row identities/counts, the 500 AI whole-prompt counts, source/config/cache
hashes, method and producer source. No MLX or model forward is invoked.

| Measurement | n | Q1 | Median | Q3 | Maximum | >450 | >512 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT2 human source tokens | 500 | 271 | 390.5 | 589.25 | 2,030 | 211 | 168 |
| GPT2 AI source tokens | 500 | 120 | 181.5 | 261.25 | 512 | 23 | 0 |
| Qwen AI source tokens | 500 | 120 | 174.5 | 249.25 | 525 | 18 | 1 |
| Qwen complete AI chat prompt | 500 | 251 | 305.5 | 380.25 | 656 | 61 | 33 |

All complete Qwen prompts are below the existing 4,096-token input cap; direct
chat-template tokenization exactly matches encoding the entire serialized
prompt for all 500 AI texts. Source and prompt counts must not be conflated.
The one AI source above 512 Qwen tokens is row 129. Ten AI texts are exactly
512 GPT2 tokens. These are measurements, not proof of the publisher's generation
limit or the paraphraser's eventual termination behavior.

The fixed GPT2 scoring cap means 168/500 human texts (33.6%) would be scored
from a prefix, versus none of the AI texts strictly above 512. Their markedly
different clean token-length distributions remain a transfer-study limitation;
this cohort was source-paired, not length-matched. A length-only discrimination
analysis and actual detector-cap reporting remain later work.

Qwen source lengths above 450/512 identify possible risk for the unchanged
512-new-token strict output cap. They do not measure actual generated output
length: a rewrite can shorten or expand its source. No generation was attempted
to resolve that risk, and no long row was filtered, cropped, re-paired or given
a different cap. A RAID execution/cap decision must be recorded in its own
protocol before any attack run; this data/tokenizer audit does not make that
decision or imply that the full replication has executed.
