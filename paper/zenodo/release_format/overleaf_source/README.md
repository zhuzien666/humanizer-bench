# humanizer-bench manuscript source

## Compile

Import this ZIP as a new Overleaf project. Select `main.tex` as the main file and
**pdfLaTeX** as the compiler. References are managed with BibTeX. No Python,
network access, shell escape, or nonstandard system fonts are required.

Local build:

```sh
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

`sections/` contains the manuscript, `tables/` contains editable tables named
after their printed numbers, and `figures/` contains the approved figure assets.
`references.bib` contains the bibliography. The unmodified xurl package is
bundled for portable line breaking; see `THIRD_PARTY_NOTICES.md`.

## Before public release

- Fill confirmed author names, affiliations, contact information, and ORCIDs in
  `metadata.tex`.
- Fill the reserved manuscript DOI, intended public repository URL, and approved
  manuscript license in the same file. Blank fields are intentionally omitted
  from the PDF. The software license does not determine the manuscript license.
- Verify remote CI against the exact release commit before updating its status
  in Section 6.
- Recompile after filling these fields and check the resulting PDF before upload.

## Research records

`provenance/evidence-index.json` maps E1-E18 to archived paths and hashes.
`model-configurations.json` records the frozen configurations. The historical
input-handling note distinguishes the reported experiment from the later
checked-input interface. These records retain their original research identifiers
and paths. This source ZIP does not replace the complete software and data archive.
