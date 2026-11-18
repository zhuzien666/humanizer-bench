# Dedicated T5 paraphrase trial: no-go for replacement

The single authorized dedicated-model trial did not qualify. It therefore does
not replace back-translation, and its 64-row confirmation group remains unopened.
The maintainer subsequently authorized one stronger local instruction-model trial;
that is a separate protocol and does not change this result.

## Traceable evidence

The common result stem is
`results/hf-matched_none_quality-pilot-humarin-paraphrase_20261118-0300`:

- `.json`: complete fixed configuration, 32-row source identity, pinned model,
  versions, code commit `2898986`, timestamps and measured duration.
- `.rewrites.jsonl`: every original, unchanged label/source, complete output and
  generation/length/timing diagnostics.
- `.independent-review.json` and `.root-review.json`: separate per-row judgments.
- `.technical-audit.json`: independent archive, configuration and cost checks.
- `.decision.json`: source hashes, preserved review disagreement and no-go decision.

The pre-output protocol is `docs/p3_paraphrase_trial_protocol.md`. The candidate
is `humarin/chatgpt_paraphraser_on_T5_base` at immutable model/tokenizer revision
`d3ab1136f6c3d3d2f8031d07551d2054a5372a50`, using complete-text ordinary five-beam
generation on CPU float32, with the exact `paraphrase: ` prefix and one output.
This is the declared ordinary-beam variant, not a reproduction of the publisher's
diverse-group/multiple-output recipe. No prompt or model selection followed the
outputs. The complete card, config, source/license evidence and weight hashes
are under `references/paraphrase-pilot/`.

## Quality result

| Project screen, n=32 | Required | Independent AI review | Root AI review |
|---|---:|---:|---:|
| Meaning preserved | at least 29 | 12 | 14 |
| Readability not degraded | at least 31 | 27 | 27 |
| Effective lexical changes | at least 11 | 32 | 32 |
| Severe new meaning errors | zero | 9 | 8 |
| New globally broken outputs | zero | 0 | 0 |
| Preserved AND no degradation | reported, no separate cutoff | 11 | 14 |

All 32 outputs change lexical tokens; there are no identity or spelling-only
outputs to inflate fidelity. The independent reviewer labels 19 changed meanings
and one uncertain case; root labels 17 changed and one uncertain. Their borderline
omission and severity judgments remain separate rather than manufactured into a
consensus. Root read every pair before receiving the preliminary peer summary,
but constructed its detailed record after receiving that summary; its file
discloses this and is not a blinded second annotation.

Unambiguous shared no-go examples include:

| Development row | Observed change | Why it matters |
|---|---|---|
| 249 | largest land predators -> largest terrestrial prey | Reverses the ecological role; also invents scarcity of Arctic animals. |
| 423 | ending German partition -> division in 1990 | Reverses the final timeline relation. Existing source historical errors are assessed separately. |
| 637 | promotional hashtags -> invented promo-code instruction | Adds a commercial instruction absent from the input. |
| 661 | cups/teaspoons -> tablespoons; drops baking soda; adds milk | Changes ingredient quantities and the recipe itself. |

The model correctly retains some difficult content, including the comparative/
superlative example and the butterfly/moth contrast. That improvement does not
cancel errors in other rows. Both reviews independently fall well below the
fixed screen; the decision does not depend on disputed mild omissions.

These are AI-assisted checks on a repeatedly used development sample, not human
annotations or a population fidelity estimate. Source factual truth was not
being verified, and correcting or silently omitting a source claim is not credited
as preserved meaning. No attacked-text detector outcome was inspected.

## Technical checks and measured cost

All 223 technical-audit checks pass. Archive hashes, original texts and sources,
frozen 32 IDs, exact prefix, raw-decoded/final equality and unique generation
configuration reconcile. Input tokens range from 29 to 114; generated new tokens
range from 15 to 90. All 32 record EOS; there are zero input/output-cap, blank or
forced-EOS-at-cap flags. Observed lengths also remain below the card's 128-token
example convention; the declared larger safety caps did not bind this sample.
The outcome is a semantic-quality failure, not technical truncation.

The complete pilot measured **41.93431741700624 seconds**, including approximately
1.965 seconds of model loading. Generation calls sum to 39.195 seconds. Removing
load time, transform cost averages **1.2253681614683956 seconds/text**; its median
is 1.180368 seconds and Q1/Q3 are 0.705068/1.638889 seconds.

Multiplying that 32-row mean by 2,000 gives **40.84560538227985 minutes**. This is
a conditional CPU projection, not an executed full run or a confidence interval.
It excludes model load, detector inference, matrix statistics and archive work
outside the transform calls. Cost is feasible at the planned scale, but this
trial's fidelity prevents promotion.

The audit's token/EOS claims use the saved diagnostics plus pinned source code;
raw generation token IDs were not archived by this T5 wrapper. The model's private
resolved-revision attribute is null, so immutable requested revisions, loading
source and separately verified cached-file hashes establish provenance. These
limits are stated rather than described as a second model replay.

Software baseline: `245 passed in 24.53s`. After the implementation, the complete
suite measured `254 passed in 23.92s`. The teaching CLI, README and registry were
not changed. No full P3 matrix or RAID inference has been run.
