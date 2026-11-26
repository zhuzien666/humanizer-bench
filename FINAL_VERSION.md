# Current final version

Confirmed locally on 2026-11-25. Publication metadata is still pending. No upload,
DOI reservation, remote CI run, Git push, or public release has been performed.

## Manuscript

- [Final PDF](paper/zenodo/release_format/humanizer_bench_preprint.pdf)
- [Overleaf source ZIP](paper/zenodo/release_format/humanizer_bench_overleaf_source.zip)
- [Editable LaTeX source](paper/zenodo/release_format/overleaf_source/main.tex)
- [Compilation and release instructions](paper/zenodo/release_format/overleaf_source/README.md)
- [Pending author and publication fields](paper/zenodo/release_format/overleaf_source/metadata.tex)

These are the confirmed manuscript files. Earlier manuscript drafts and deposit
packages have been removed. The current source ZIP is an exact copy of the
user-approved package supplied on 2026-11-25. The editable source matches that ZIP,
and the PDF has been rebuilt from it. See the
[replacement verification](results/maintenance/final_replacement_20261125.json).
Edit the retained LaTeX source directly for any later authorized changes.
The former scripts that assembled new drafts from older drafts are no longer needed.

## Software and research evidence

- Current implementation, including explicit input validation, remains in
  `humanizer_bench/`. Tests, experiment scripts, configuration, and software
  documentation have not been changed by the cleanup.
- [Input validation guide](docs/input_validation.md)
- [Paper evidence index, E1–E18](paper/zenodo/release_format/overleaf_source/provenance/evidence-index.json)
- Main expanded-study scores, thresholds, statistics, and their verification
  remain at their original paths under `results/v3_expansion/batch4/`.
- Earlier accepted study archives, interrupted/failed runs, human ratings,
  preregistrations, trial records, source corpora, model files, and replay packages
  are retained. Historical experiment versions are evidence, not obsolete drafts.
- Figure source code, editable artwork, and inputs are retained because later
  figure generators import earlier ones. Old-looking figure directory names
  therefore do not necessarily indicate disposable files.

Some small files remain in old manuscript directories because the immutable paper
evidence index cites them, or because they support the retained figure audit.
Historical provenance may also name deleted editorial outputs. The cleanup
inventory records those removals without rewriting archived provenance.

## Cleanup record

[Cleanup records](results/maintenance/cleanup_20261125/) include the deletion
inventory, the pre-cleanup hashes of retained files, model-fragment comparisons,
post-cleanup integrity verification, and the new test report. Only redundant
download fragments were removed from model directories, after full byte comparison
with the retained complete models. The `.git`, `.venv`, and `.cache` trees were
left untouched.

Local closeout commits record the software, research archives, and confirmed
manuscript without rewriting the original repository's existing history. No Git
push, reset, or automatic source reversion is part of this closeout.
