# P3 contextual synonym exploration amendment

This addition is recorded before any contextual-synonym outputs. The original
`docs/p3_attack_upgrade_protocol.md` remains byte-identical to the protocol hash
in the frozen quality split; its quality screens and confirmation rules remain
in force. This amendment does not reopen confirmation or alter its row IDs.


Before opening confirmation outputs, rate-one exploration was archived in
`results/hf-matched_none_quality-pilot-synonym-rate1_20261118-0158.json`.
It changed 15/32 texts but produced clear errors such as ways -> slipway and
a nutritious -> a alimental. It is not selected for confirmation. Increasing
sampling alone therefore did not qualify the original lexical method.

The next lexical candidate adds context while retaining a WordNet constraint.
Use a separately pinned DistilRoBERTa masked-language model and the pinned NLTK
English POS tagger; neither is a benchmark detector and no detector score enters
candidate selection. All inference remains local. Source/target words must be
lowercase single ASCII words and have matching fine POS from NN/JJ/RB/VB/VBP;
proper, plural and inflected verb tags are excluded. The exact source must have
one WordNet synset for its context POS; candidate targets come from that synset.
Targets may have other senses, making contextual screening necessary.

Require both words to be single masked-LM vocabulary tokens. Evaluate a mask at
each candidate's original position, using up to 64 whitespace words on each side.
If the context still exceeds 512 model tokens, skip and record it rather than
truncating the output text. A target must have context log-probability at least
source-minus-1 and at least -6. Choose the best target per position, retain the
original fine POS after replacement, then rank positions by their log-probability
margin with deterministic offset/lexical ties. Apply at most ceiling(0.1 times
the full source whitespace-word count) positions, with a minimum budget of one.
All candidate contexts are the clean text; substitutions are applied together.

Save offsets, POS, synset IDs, source/target context scores, skip reasons,
resource hashes, model revisions and actual coverage. Distinguish these language
plausibility scores from detector results. They are not semantic verification.
This candidate is evaluated first on the same 32 exploration rows; the previously
fixed quality screens and untouched 64-row confirmation selection remain unchanged.
No failure-specific replacement whitelist or blacklist is introduced.
