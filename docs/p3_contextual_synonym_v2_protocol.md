# Second contextual lexical exploration, before confirmation

The first contextual candidate is preserved in
`results/hf-matched_none_quality-pilot-contextual-synonym_20261118-0229.json`.
It changed only 1/32 texts and 1/1,308 word positions. Its saved diagnostics show
337 positions rejected as polysemous within their POS, only 24 masked-LM forwards,
and 23 of those positions rejected by the probability criteria. The one observed
edit is meaning-preserving; this coverage cannot qualify a useful attack.

The next candidate is still restricted to the same 32 exploration rows. It keeps
the same POS, token alignment, model, resources, simultaneous-edit budget and
deterministic ranking, with these changes fixed before its outputs:

- Permit candidate lemmas from every matching-POS WordNet synset containing the
  exact source lemma, instead of requiring one such synset. Save all supporting
  sense IDs for each target and the selected edit. This is candidate expansion,
  not a validated word-sense disambiguator.
- Set maximum target log-probability loss to 3 and the minimum target
  log-probability to -8. A synonym can be substantially less frequent than the
  original without being ungrammatical. These values are a new exploratory
  configuration, not a change to the quality screens.

An archive-only threshold grid for the first candidate is recorded separately;
it does not evaluate newly admitted senses, and its derived rewrites are not
new model runs. No detector score is used for either analysis or selection.

All original quality requirements remain fixed. In particular, expanded senses
can introduce meaning errors even with high context probability; inspection of
every exploration output and a successful untouched confirmation are required
before calling this a qualified readable attack. Preserve failures, unchanged
texts and per-layer rejection counts. The 64-row confirmation selection remains
sealed, and P1 data/P2 thresholds remain frozen.
