# Prospective main generation for the text-only software example

2026-11-19 local date. This protocol covers generation only, not a detector matrix.
It follows the completed eight-output development pilot. The pilot's retained
single AI-assisted review finds readable letters in8/8, clear material misreadings
in2/8, less explicit positions in2/8 and template placeholders in8/8. These rates
are descriptive development observations, not held-out quality estimates.

Keep the genuine output distribution: do not tune prompts, reject factual errors,
clean formatting or resample to obtain better answers. Inputs share the writing
task and source passages; arguments, factual quality and length are not matched.
The AI label denotes the actual generator, not correctness. A software example
can report quality limitations alongside detection, without claiming a pure
style effect. No detector outcome has selected a model, prompt or text.

Use held-out task23349, Car-Free Cities. The task/material archive and its hash
remain the pilot's frozen source. The30 selected human test essays remain fixed.
Each model generates30 responses with seeds100–129, disjoint from development.
Model revisions, temperature0.7, top_p0.9, input limit8192 and output ceiling1536
remain unchanged from the pilot. Use the exact same generation callback/template,
with only the writing task and independent seeds changing. Run models sequentially
on local GPU. No inference API or new weight/model is introduced.

The generalized driver is verified to honor the registered task/split/seed count;
the original pilot source remains recoverable at7c26275. A new source commit,
code/config/data hashes and tokenizer-only preflight must be saved before main
outputs. Summaries have unique timestamps; generation archives are exclusive and
resume verified successes only. Any recorded failure blocks automatic retry.

Both complete test prompts must fit8192 tokens. Every actual output must have
consistent counts and natural EOS below1536. A technical failure stops progression
and is retained, without automatically adjusting settings or dropping examples.
Report duplicate outputs and exact human-text matches; do not replace them.
Every partial/completed request retains raw input, token IDs, output and timing.

Review seeds100,103,106,109,112,115,118,121,124,127 for each generator before
detector scoring:20 prespecified outputs in total. Record genre, task adherence,
source support, readable prose and formatting; do not filter or repair outputs.
This is AI-assisted review, not human annotation. Remaining40 outputs are not
semantically certified. The one-task demonstration cannot establish broad model
rankings or demographic/causal claims. Source passages may be in model training.

Subsequent scoring, uncertainty, attacks and a quality-limited rewrite pilot require
a separate prospective protocol. Historical Qwen fidelity failures remain failed;
successful fresh generation does not qualify the humanizer. Existing experiments
and their frozen settings remain unchanged. All work stays local.
