# Research execution and paper evidence

The existing sprint remains the plan. This note records workflow practices borrowed
from the maintainer's Dr. Claw examples; it does not introduce a new project intake.
No files in the reference projects are modified.

## Decisions and evidence

On 2026-11-17 the maintainer chose: finish the frozen P3 matrix, then add a small RAID
matched-context replication before writing the paper. The original P1 test corpus and
P2 threshold remain fixed. RAID will be a separately identified validation corpus,
with its own protocol and measured limitations.

Keep exploratory quality pilots, pre-full-run protocol additions and post-result
changes distinct. Preserve failed runs and earlier protocol versions. Ask the
maintainer about uncertain changes to corpus scope, attack realism or claims.
Routine implementation and reversible checks proceed under existing authorization.

## Practices adopted from local examples

- `/Users/zienzhu/dr-claw/Noise Probe Audit/Experiment/analysis/CONCLUSIONS_ANALYSIS.md`:
  distinguish measured ground truth from interpretation and exploratory findings.
- `/Users/zienzhu/dr-claw/Noise Probe Audit/Experiment/analysis/DEVIATIONS.md`:
  record when and why protocol changes occur.
- `/Users/zienzhu/dr-claw/Resampling Leakage Attribution/Experiment/VERIFY_INDEPENDENT.md`:
  independently reconstruct key metrics from raw archives, rather than merely calling
  the same production function again.
- `/Users/zienzhu/dr-claw/Electricity Demand Forecasting/Publication/audit_report_20260823.md`:
  audit numerical traceability, methods, captions and claim scope separately, and
  re-review after fixes. Real source numbers alone do not make every narrative true.

## P3 before full inference

Use score-blind development quality inspection before the full matrix. Examine every
selected MT and synonym output for preserved propositions, entities, numbers and
negation, and whether it remains readable. Record unchanged outputs separately.
Automated token, length and lexical flags detect possible problems; they are not a
semantic-fidelity proof. Root and independent agent reviews are AI-assisted reviews,
not human annotation. Ambiguous or poor attack quality is discussed before making a
realistic-humanizer claim.

MT must fail rather than silently truncate input or hit the output cap, including
forced EOS at a cap. Synonym replacement is a conservative lexical baseline with
measured coverage, not guaranteed context-aware paraphrasing. Noise remains a
destructive sensitivity control.

## Analysis and writing

Primary uncertainty resamples the frozen length-matched pairs, retaining both texts
and all detector/condition predictions. Every drop uses the existing paired bootstrap
helper on blocks. Report the full matrix and direct detector-drop contrasts; the
predeclared twelve contrast intervals also receive Bonferroni family adjustment.

The paper will maintain a claim-to-evidence mapping for C1/C2/C3. Tables and figure
values are generated from `results/`; methods are checked against code and metadata;
citations must support their associated sentences. Claims are narrowed to observed
results, including null or contrary findings. Publication, upload and remote repository
actions remain outside this local task.
