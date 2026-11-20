# Prospective held-out essay demonstration (v1)

Scope: a software workflow example, not a universal detector/model ranking.
The maintainer selected text-only tasks and full-document chunk adaptation.
The frozen main-generation cohort contains task23349,30 human essays and30
independent outputs per generator (Qwen3-8B and Mistral7B),90 source instances.
Two balanced60-text views share the same30 human controls. No text is filtered
by length, quality or detector score. Models saw the same original assignment
and source passages; there is no human–AI semantic or author pairing.

## Components and decisions fixed before study scoring

Both detectors use nonoverlapping full-text chunks of at most512 tokens under
their own tokenizer, including its special tokens. Every character is covered.
The document score is the character-weighted mean of bounded chunk scores,
including neutral chunks. Report chunk counts and neutral character fraction.
These are explicitly named `fulltext_charmean` adaptations; the native published
document detector and a calibrated probability are not claimed.

- Fast-DetectGPT analytical, self-scoring distilgpt2 variant:
  `distilbert/distilgpt2` revision2290a62682d06624634c1f46a6ad5be0f47f38aa,
  production float64 reduction, fixed historical criterion cutoff
  -0.3237347833091946, precision audit enabled. This is transported from the
  earlier study, not calibrated to new essays. Raw float32 diagnostics are
  archived; no precision-invariance claim is made.
- HC3 RoBERTa: `Hello-SimpleAI/chatgpt-detector-roberta`
  revisiond2b342c61775d5dd0221808a79983ed3b86ffd86. Read the named ChatGPT
  class from its model label map. Fixed classifier cutoff0.5.
- All final decisions use strict score>0.5; exact0.5 is operational abstention.
  Different native score transformations do not share a probability scale.
  No detector training, new calibration or testing-label-based threshold change.

Conditions: clean; sentence_merge(rate1,seed0); pinned Qwen instruction rewrite
with the exact prompts/revision/greedy settings and4096/2048 bounds from the
separate rewrite-pilot protocol. All attacks start from clean AI text, are
performed once per text and reused across detectors. Human controls remain
byte-identical. Keep unchanged outputs and quality problems in denominators.
These are structural/quality-limited controls; historical fidelity failures
remain failed. The score-blind development rewrite pilot must first complete
and be reviewed. A technical failure stops the corresponding run with its
partial evidence, without retries, repaired outputs or silent truncation.

The matrix has2 generators×2 adapted detectors×3 conditions=12 cells.
Each case archives360 scores and60 rewrites,720 scores/120 rewrites overall.
Pre-register source/config/corpus hashes after source preparation and tests,
before either case executes. Use separate output directories to avoid naming
collisions. One GPU worker at a time; separate processes release model memory.
Prespecified20 source-output reviews remain a single AI-assisted sample,
not human annotation or a certificate for the remaining40 outputs.
Additionally review the held-out instruction rewrites for generation seeds
100,109,118,127 in each model (eight pairs), against their clean input. Freeze
this sample before main rewrites, remain blind to detector scores until the
review notes are saved, and do not filter or repair outputs. This is descriptive
single AI-assisted quality evidence, not a new fidelity pass/fail qualification.

## Archive-only analysis

Report accuracy,FPR,TPR,precision,F1,AUROC,abstention,actual class counts,
word/character median,Q1,Q3,range,fixed100-word-bin overlap and chunk coverage.
Rates have Wilson95% intervals (zero observed errors do not imply no risk).
Accuracy/AUROC use4000 label-stratified bootstrap draws,seed0. The8
clean-minus-attack accuracy differences use the same row draws for both
conditions. Conditional attack success excludes humans and clean-missed AI;
split eligible detected-AI transitions into neutral and judged-human.
The2 clean generator-recall contrasts independently resample each generator's
AI outputs, not arbitrary seed/index content pairs. Shared human controls are
checked by source identity and counted once. Report pointwise intervals as
descriptive; no simultaneous significance/primary confirmatory family claim.

This is one fixed task, with text-row exchangeability assumed within class.
Unknown author reuse and possible source pretraining limit inference. These
intervals do not estimate task-population generalization. Length is measured,
not experimentally equated; differences cannot establish a pure authorship
or style effect. General non-native effects and broad model rankings are future
studies. Report weak/zero/reversed results without tuning toward significance.

Independently verify score hashes/counts,source/label alignment,complete character
coverage,token ceilings and native scored-token counts. Reconstruct each
character mean within abs+rel1e-12, with exact decision/abstention matching;
neutral fractions match exactly. The numerical tolerance addresses one-ULP
roundoff of equivalent bounded arithmetic, not a change to prior RAID/P2 gates.
Validate12 cells/8 paired differences/2 generator contrasts and90 unique source
instances. Save validation failures and do not interpret an invalid archive.
All subsequent analysis uses saved archives without model inference.
