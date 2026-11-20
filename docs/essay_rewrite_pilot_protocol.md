# Prospective development rewrite pilot (v1)

Before any new rewrite or study detector score, apply two fixed interventions to
all eight development generations (four per generator, task23337). Keep exact
archived text; no human response is given to either generator or humanizer.
No detector runs in this pilot. It checks technical completion, coverage,
readability and obvious drift, not a new fidelity qualification.

Sentence merge uses rate1/seed0. Qwen instruction rewriting keeps the pinned
model, revision, greedy decoder and complete prompts in the historical
`p3_four_controls.json`. Input limit remains4096. Prospectively increase the
output safety ceiling from1024 to2048 for the new full-essay study: source
generations now have a1536-token ceiling. This change occurs before any rewrite,
does not alter historical settings or repair their failed quality screens.
Natural EOS, complete counts, nonblank output and no cap hits remain mandatory.
Log any technical failure with partial output and stop; no automatic repair,
rejection, resampling or cap change. Review all eight rewrites against their
input before the held-out matrix; retain unchanged and inaccurate outputs.

Qwen previously failed strict and dual-endpoint meaning checks. These new
conditions remain quality-limited controls regardless of readable pilot output;
do not claim practical meaning-preserving evasion. Same-task generation itself
has content-quality variation. This small single-review pilot cannot certify
semantic equivalence or factual accuracy. Any scope change requires discussion.

Register code, complete parameters and input archive hashes before inference.
Run one local GPU worker only after main generation exits. Archive all raw text,
token IDs, prompt, finish checks, model/runtime details and source request IDs.
No detector feedback selects the parameters or which outputs are retained.
