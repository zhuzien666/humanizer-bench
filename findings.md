# Research findings

## P1 corpus judgment

**Verdict: the raw Alpaca/AG News sample has substantial length confounding.**
The fixed word-histogram probe has held-out accuracy 0.794 versus perplexity's 0.716;
the paired accuracy difference CI is [0.053, 0.108]. It will be replaced by a fixed
joint word/character-length matched corpus before P2. Perplexity AUC remains 0.9101 on
the original sample's exact-word-count matched subset, so the evidence does not support
calling all its separation a length artifact. Genre, topic and common-support selection
remain limitations.

Evidence: `results/hf-mixed_length+mechanisms_clean+attacks_20261117-2053.json`;
decision: `results/hf-mixed_length+mechanisms_decision_20261117-2055.json`.

## P0 mechanism judgment

**Verdict: the proposed distinction is partly supported.**
Heuristic sentence merging produces 65 correct-to-abstention losses, 69 losses among
judged texts, and 75 corrections. Its 84 new abstentions also include 19 already
incorrect rows; all 84 trigger the sentence-count guard. Perplexity keeps the same
138 abstaining row IDs and suffers only new judged false negatives (39 after merging,
492 after noise). This is operational accounting, with limited causal interpretation.

The same result and decision files contain full transition tables and row IDs.
`docs/p1_report.md` is the report. Noise remains a destructive control; readable
attacks must support practical C1 claims. No claim about realistic humanizer robustness
is confirmed by this checkpoint.
