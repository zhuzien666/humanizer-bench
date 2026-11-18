# RAID source readiness: local-only inventory

Checked at `2026-11-18T04:31:12Z`, repository base commit
`256a8e2ceea3aeee85726f2362b93af701d8aae2`. This note uses existing local
materials only. It adds no model run, corpus download, detector measurement,
configuration change or decision about the current P3 attack route.

The small RAID study has been approved for after current P3. Its existing
cohort draft is `docs/raid_protocol_draft.md`. At this check, sources are
documented but the 500-pair cohort is **not data-ready**: no complete usable
RAID source file or eligible-pool census is locally available. No RAID corpus
has been frozen or scored.

## What is actually local

| Item | Verified local state |
| --- | --- |
| Primary reference package | `references/raid/`: 21 manifest-listed source/derived files, 1,174,386 bytes. Every listed byte count and SHA256 matches. Manifest SHA256: `8fca735d51f8b3cc9a0f0e2ac333381465b5fd71b3d55dbf9e0192cd804ed6d8`. |
| Code snapshot | Author repository commit `84c2ea413752a39def012394a0ce905c8a692b05`; archived initialization, sampling, generation, loader, README and license sources. |
| Dataset metadata | `liamdugan/raid` revision `865cac74188466cb0c3b7574a10204007b57a459`; card, tree, viewer schema and four preview rows. |
| Converted-Parquet metadata | Revision `5008b2d167f74bfd4ceff6b3b0512b7097d7cbb1`; listed train files are explicitly `partial-train`. No Parquet payload is cached. |
| Repository corpus cache | `.cache/corpora/` contains only WordNet and POS-tagger resources, five files including extracted tagger JSON. No RAID corpus. |
| Hugging Face cache | A hidden-file-inclusive, ignore-independent path inventory of `/Users/zienzhu/.cache/huggingface` found no `raid`, `liamdugan` or `train_none` entry. |
| Temporary reference copy | `/private/tmp/humanizer-raid-reference/` includes duplicate metadata and a 262,144-byte `train_none_prefix.csv`. The prefix is an incomplete transport probe, not a usable or representative cohort. |

The four saved viewer rows all belong to `abstracts`: one human, one clean MPT
generation, and two attacked generations. They establish observed field values
and schema, not availability of the requested GPT3/news/reviews condition.
The viewer reports a partial train export; its advertised row total is not an
eligible-pair count. No full-pool or selected-cohort count has been measured.

## Field meanings and the correct join

The archived dataset card (`references/raid/hf_README.md:44`) exposes `id`,
`adv_source_id`, `source_id`, `model`, `decoding`, `repetition_penalty`, `attack`,
`domain`, `title`, `prompt` and `generation`. The text to score is `generation`
for both classes; `prompt` and `title` are provenance/context, not substitutes
for the document text. Preserve the original text bytes and whitespace.

| Field/condition | Interpretation and required handling |
| --- | --- |
| `human.id` | Original human-source UUID; this is the parent lookup key. |
| `AI.source_id` | Join to `human.id`, never to row position or title. |
| Human self-link | Author sampling code sets `human.source_id == human.id == human.adv_source_id`, `model == "human"`, `attack == "none"`. Verify this on the acquired release. |
| Clean AI self-link | Author initialization sets AI `adv_source_id == AI.id`; its `source_id` points to the human row. |
| `adv_source_id` on attacks | Links an attacked generation to its original AI generation. It is not the human parent key. The planned extraction uses clean rows only. |
| Human decoding/penalty | Empty strings in author CSV construction and nulls in saved viewer JSON. Apply `sampling`/`no` conditions to AI rows only, or all human controls would be discarded. |
| `model == "gpt3"` | The frozen dataset condition tag. Exact backend naming has a local-source discrepancy described below. |
| `domain` | Literal `news` or `reviews`; both members must agree. |
| `attack == "none"` | Clean source condition. The card's illustrated attack list omits this sentinel, but author code and saved rows explicitly contain it. |

`author_generation_sample.py:59` constructs human self-links;
`author_generation_initialize.py:49` copies the human title/domain and sets
the AI parent UUID. Its `apply_template()` substitutes the title into a
domain-specific generation prompt. The AI is therefore linked by source title
and genre, **not a semantic rewrite of the human passage or an identical-prefix
continuation**. A shared title does not establish equivalent propositions or
equal length. Distinct human reviews may also concern the same movie; title
counts and source-ID counts must remain distinguishable.

Before accepting a pair, require one nonblank human row and exactly one
nonblank AI row in the chosen condition, valid/unique IDs, an existing human
parent, matching title/domain and the expected source/self links. Missing or
duplicate parents/condition rows are logged eligibility failures, not reasons
to choose an arbitrary first row. Parse quoted multiline CSV with a CSV reader,
not line splitting or byte-range slicing.

## Cohort and reproducible grouping already planned

The existing draft specifies 500 unique source pairs: 250 `news` and 250
`reviews`, for 1,000 texts total and 500 per class. AI rows use exactly:

```json
{"model":"gpt3","decoding":"sampling","repetition_penalty":"no","attack":"none"}
```

After a complete eligibility census and the planned cross-study text-hash
exclusions, rank source IDs within each domain by SHA256 of the UTF-8 string
`"0\0" + domain + "\0" + source_id`; take the first 250 eligible complete
pairs per domain. The seed is 0, with no replacement and no score-based
selection. Require an explicit deterministic tie-break if hashes tie. Record
the complete candidate lists, rejection reasons, duplicate handling, selected
IDs and final corpus SHA256. A shortage in either domain is a validation
failure; it does not authorize changing the generator or domains.

Exclude exact text overlap with the frozen P1 test, P2 development and numerical
probe inputs before selecting. Preserve the original human UUID, AI UUID,
`source_id`, `adv_source_id`, title, prompt, condition fields, label, pair ID,
sequential row ID and both text hashes in the saved corpus. Record within-class
and cross-class exact duplicates. The existing draft requires preventing
duplicate text from being treated as independent supporting evidence, but its
deterministic duplicate-resolution rule still needs freezing before extraction.

This is a transfer evaluation with the existing detector cutoffs, not a new
detector training/calibration study. The public partition called `train` is used
because it has labels; that name does not authorize fitting thresholds on it.
The Fast-DetectGPT raw cutoff remains `-0.3237347833091946`.

The planned length-only probes use five folds that retain both members of a
source pair. Exact fold assignment is not yet frozen. One reproducible
implementation of the existing five-fold requirement is to retain the selected
hash order within each domain and assign `rank % 5`; this gives 50 source pairs
per domain in each fold. This is an implementation proposal, not an executed
split or a modification of the cohort. Duplicate-source/text grouping must be
settled before finalizing folds. No detector cutoff may be learned from them.

For uncertainty, the existing draft requires resampling source-pair IDs within
domain, preserving 250 pairs/domain and retaining both labels and all compared
conditions in each draw. This is a natural source block, distinct from P1's
length-matching block. Repeated titles and residual dependence must be reported;
do not imply that source-ID blocking establishes topic independence.

## License and source identity

The pinned HF dataset card declares `license: mit`; the author repository's
`author_LICENSE` is the MIT license with Liam Dugan's copyright notice. These
files and their notices are archived. They establish the publishers' top-level
declarations. Original news/review source licenses are not individually archived
in this local package, so the note does not assert unrestricted redistribution
of every underlying human text. Keep source IDs, attribution and release/license
evidence with any acquired/frozen local corpus.

Two discrepancies exist between the locally pinned README and original paper:

- `author_README.md:87` calls GPT3 `text-davinci-003`; the paper's Table 9
  (`2024.acl-long.674.txt:1134`) calls it `text-davinci-002`.
- `author_README.md:88` calls the news source NYT; the paper describes BBC news
  and its source table uses Greene and Cunningham (2006).

The archived generation backend/model mapping and original source ingestion
implementation are insufficient to resolve which description applies to the
specific downloadable release. Until that is verified, report the literal
dataset tags `gpt3` and `news`, cite the exact release bytes, and preserve both
descriptions as conflicting metadata. Do not silently select one checkpoint or
publisher identity, or describe the selected data as sharing Alpaca's exact
generator based only on the generic GPT3 name.

## Available size versus acquisition still required

The saved card lists labeled RAID-train as about 802 MB without attacks versus
11.8 GB with attacks. A **historical** publisher HEAD response saved on
2026-11-17 recorded `train_none.csv` at 801,662,741 bytes, ETag
`"a3b0661bddab1f7e63499e8f309c5eb4-8"`, Last-Modified
`Tue, 04 Jun 2024 20:20:08 GMT`. None of those headers was revalidated in this
local-only task. The publisher file is not pinned by the separate HF revision
and still needs its own full local SHA256 after any future download.

The saved HF partial train Parquet inventory comprises ten files totaling
2,385,984,751 bytes. It does not prove the complete target-domain pool. Previous
filtered-viewer requests failed with HTTP 500/authentication-check timeouts;
the saved byte-range probe received HTTP 200 and retained only its prefix.
Neither route currently supplies a locally complete sampling frame.

The existing draft's future fallback is one complete no-adversarial CSV download
into an authorized corpus cache, streamed and hashed with completion/byte-count
checks, followed by a proper full eligibility pass. This note performs no such
download and does not advance the P3/RAID execution order. Published overall
source counts or a few previews cannot stand in for the actual eligible counts.

## Remaining readiness checks

Before a RAID cohort or detector run, the following remain unresolved:

1. Obtain and identify a complete labeled clean release; preserve its own
   source/retrieval metadata and SHA256, without confusing a publisher file
   with the HF commit or a partial preview.
2. Enumerate target-condition candidates and verify at least 250 valid unique
   source pairs in each domain after all overlap, blank, ID and duplicate checks.
3. Freeze deterministic duplicate handling, selected IDs, grouped fold assignment
   and the complete corpus manifest before looking at RAID detector outcomes.
4. Resolve or explicitly retain the backend/news-source metadata discrepancies;
   retain the top-level and underlying-source attribution/license boundaries.
5. After current P3 is finalized, insert its actual configuration/protocol hashes
   into the separate RAID protocol, with its measured quality and claim limits.
   The historical attack names in the draft are not a new decision here.
6. Preserve the planned length/token-cap audit, frozen detector thresholds and
   source-pair/domain-respecting uncertainty. No RAID performance or external
   validity conclusion exists until an actual result is archived.
