# Companion materials for the prepared humanizer-bench preprint

This is a locally prepared archival candidate, not a published Zenodo record.
Author information and manuscript license remain pending. Read DEPOSIT_NOTES.md
before any upload; no DOI or public-release approval is implied by this package.

## Read or reproduce the example

1. Read humanizer_bench_preprint.pdf or edit manuscript.md.
2. Extract humanizer-essay-demo.zip into a fresh directory.
3. Follow its START_HERE.md to install the bundled wheel locally and run trial.py.
   Python3.10+ and pip are required; this reuses archived scores without model
   downloads, a GPU, access token or author-specific filesystem paths.
4. Read the new summary and analysis/receipt in its outputs directory.

evidence-index.json maps E1-E11 to original repository paths, hashes and included
artifacts. Byte-identical copies are distinguished from derived technical summaries.
The publication's clean and paired-contrast tables come from E1, with actual count
cross-checks against the immutable score archives. The figure comes from E8.

The external trial's public summary omits participant feedback text, conversations,
raw returned ZIP and personal execution logs. It reports bounded technical evidence;
it is not a fully released participant record or proof of host identity/isolation.

## Sources and rights

The core wheel's software license is MIT. The demo carries separate ASAP2 and
third-party-source notices; manuscript licensing and final redistribution approval
remain human decisions. Original experiment JSONs retain historical provenance
paths. They must not be silently edited to make the archive appear newly produced.

## Optional manuscript re-typesetting

The editable Markdown and figures are the source. render_preprint.py requires
Pandoc plus reportlab, Pillow and pypdf, which are typesetting dependencies separate
from the standard-library evaluation core. With those tools already installed,
run the script from the extracted candidate to rebuild the PDF. It can use an
explicit --output path; --deps can point to an existing dependency directory.
No typesetting dependencies are needed to read the PDF or replay the demo.

The private Chinese walkthrough is kept in the research repository rather than
being presented as another scientific result. No new generator/detector experiment
was run to prepare this manuscript.
