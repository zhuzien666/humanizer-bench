# Sprint plan: from working code to a paper with real content

**Goal.** About a week. Produce a paper backed by measurements you actually ran, written
into the repository. Archiving it (Zenodo, a DOI) is a later decision by the maintainer
and is not your task; you are not pushing anything.

**Read first:** `AGENTS.md`, then this file. `docs/decisions.md` for why conventions are
what they are.

The existing CLI, README and registry were built for a teaching exercise. They are not
requirements. Run experiments through the Python API.

---

## What the paper claims

Three claims, in descending order of how secure they already are.

**C3 — a tie-break convention can manufacture a finding.** On JFLEG, a `>=` decision rule
turned a detector that abstained on 99.3% of inputs into a reported false-positive rate of
1.000; the strict rule turns the same data into 0.003, which is equally empty and reads as
reassuring. Reporting abstention alongside every rate metric is the fix.
**Already measured**, written up in `examples/nonnative_fpr.md`. It does not depend on
anything in this sprint, which is why the week is not all-or-nothing.

**C2 — matched pairs reverse the expected non-native result.** Across 294 JFLEG pairs the
learner FPR is 0.003 against 0.024 for the corpus's own native rewrites; a learner
sentence scores more machine-like than its rewrite in 12.2% of pairs (paired bootstrap 95%
CI [0.088, 0.163]). **Already measured**, sentence level, one detector. Extending it is
P4, not a prerequisite.

**C1 — robustness is attack × detector specific.** An attack degrades only the detectors
that depend on the signal it destroys. **This is what the week is for.** It needs real
corpora, at least two detector families, at least three attacks, and a corpus whose
classes are not separable by length alone.

---

## Scope arithmetic

A detector pass is about 31 ms per text; back-translation about 1.1 s per text, applied
once per corpus and shared across detectors.

| Corpus size | Detector pass (each) | Back-translation (once) |
|---|---:|---:|
| 1,000 | ~31 s | ~18 min |
| 5,000 | ~2.6 min | ~1.5 h |
| 10,000 | ~5 min | ~3 h |

**Compute is not the constraint.** 2,000 to 5,000 texts per condition is comfortable;
10,000 is an overnight run. The constraints are provenance and corpus design. Do not spend
the week chasing scale.

---

## P0 — One experiment runner

Write `scripts/run_experiment.py`. It takes a configuration, calls the Python API, and
writes one provenance-complete JSON file into `results/` (create it, tracked, with a
`.gitkeep`). Provenance requirements are in `AGENTS.md`.

Do not modify `registry.py`, the CLI, or the README to make this work. Go around them.

**Gate P0.** One command runs a mixed corpus at 1,000 per class and writes a
`results/*.json` from which the entire configuration can be reconstructed. Paste that file
in your report. If you cannot produce one, stop and say so rather than continuing.

---

## P1 — Check whether the benchmark corpus is honest

The loader's defaults pair `tatsu-lab/alpaca` (instruction responses) against `ag_news`
(news articles). Those differ in genre, topic and length at once. This is the confound that
forced the JFLEG study to be redesigned, where **sentence length alone separated two
corpora at 0.92 accuracy**.

Measure it: fit a classifier on text length alone and report how well it separates the two
classes. Report the distributions too, not only the accuracy.

Then **use your judgment and say what you decided and why.** If length alone carries most
of the separation, a detector accuracy measured on top of it is not about detection, and
you should fix the corpus before P2 — by length-matching through binning and subsampling,
by replacing the human class with a corpus of the same genre, or by moving to RAID, which
ships matched human and machine text by construction. If the confound is mild, record the
number as a limitation and continue.

Either way the number goes in `results/` and in the paper. "The corpus is confounded and
here is by how much" is a publishable result. A headline accuracy sitting on an unexamined
confound is not. If it is a close call, say so in your report and ask rather than deciding
silently.

---

## P2 — A second detector family

One detector makes C1 a statement about `PerplexityDetector`, not about detectors.

Prefer **Fast-DetectGPT** first: one scoring model, same hardware class as the existing
detector. Binoculars needs an observer and a performer model and is the heavier lift;
attempt it only if Fast-DetectGPT lands with days to spare.

**Gate P2.** The new detector must beat chance on the P1 corpus. If it does not, do not
quietly tune it until it does. Report the number, check the implementation against the
paper's definition, and if it still does not work, say so. A detector that fails to
reproduce is itself a finding for a robustness benchmark.

---

## P3 — Third attack, then the full matrix

Add **synonym substitution**. With sentence-merge, noise, back-translation and synonym
substitution against at least three detectors, C1 becomes a pattern rather than a pair.

Run the full matrix on the P1 corpus at 2,000 or more per class, with confidence
intervals. Use `bootstrap_ci_diff` for every `drop`: those are paired measurements and
subtracting marginal intervals is wrong (`docs/decisions.md` §4).

**Gate P3.** One `results/*.json` holds the complete matrix with intervals. This file is
the paper's main table. The prediction worth stating in advance: character-level noise
should hurt perplexity-based detectors and barely touch the sentence-rhythm heuristic,
with structural attacks doing the reverse. **If the matrix does not show that, report what
it does show.** The benchmark's job is to measure the claim, not confirm it.

---

## P4 — Extend the non-native result, only if P3 is done

JFLEG is sentence-segmented, so discourse-scale signals are untestable on it. A
document-level learner corpus with a native control (W&I+LOCNESS, FCE) would let the
matched-pair design run at the length real coursework has.

The most interesting open question and the most likely to overrun. **If P3 is not
finished, skip P4 and write the paper.** C2 stands on its own at sentence level with its
scope stated.

---

## P5 — Write the paper

`paper/paper.md`, about 3,000 to 4,000 words:

1. What detectors are used for and what going wrong costs, in both directions.
2. The tool: four contracts, the matrix loop, why robustness is attack × detector specific.
3. **Methods, including the P1 corpus measurement.** Do not bury it.
4. Results: the P3 matrix, then C2, then C3.
5. Limitations, plainly: which detectors, which corpora, which lengths, and what none of
   it establishes.

Not negotiable:

- **Every number comes from a file in `results/` or from `examples/nonnative_fpr.md`.**
  Nothing from memory or from a session summary. Cite the filename beside each table.
- Carry over the scope limits in `examples/nonnative_fpr.md` in substance: one detector,
  one corpus, sentence level, fluency corrections rather than independently authored
  native text, and that a low FPR on human-only data says nothing about detection
  accuracy.
- Report what the measurements showed, including anything contradicting the framing here.
  This document is a plan, not a finding.

---

## If you are running out of week

Finish in this order and stop wherever you are: **P0, P1, P3 at whatever scale is already
running, P5.** One working new detector beats two half-working ones, and P4 is expendable.
A short honest paper with C3, C2 and a two-detector C1 is worth archiving. A long one
resting on unverified numbers is not.
