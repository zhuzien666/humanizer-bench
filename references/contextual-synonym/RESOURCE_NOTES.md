# Contextual lexical-filter resources

This retrieval contains reference metadata, license texts and a small POS tagger
archive. It contains no masked-language-model weights and performs no inference.
Manifest paths are relative to the repository root.

## Independent masked language model

- Model/tokenizer: `distilbert/distilroberta-base`.
- Fixed revision: `fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b`.
- Model card license: Apache 2.0. The card is retained as `README.md`; the repository
  has no standalone LICENSE file, so `MODEL_LICENSE_APACHE_2_0.txt` preserves the
  official Apache license text separately.
- `config.json` declares `RobertaForMaskedLM`, six encoder layers, 768 hidden
  dimensions, twelve attention heads and vocabulary size 50,265. The safetensors
  metadata reports 82,760,793 float32 parameters.
- The model card explicitly supports masked-language modeling. Using it to filter
  lexical candidates does not validate meaning preservation or constitute a
  detector score. No detection outputs should enter lexical candidate selection.

For the later pinned local load, download one weight representation and its
tokenizer/config files from this same revision:

```text
config.json
model.safetensors
tokenizer.json
tokenizer_config.json
vocab.json
merges.txt
```

The vocab/merges files retain slow-tokenizer/fallback compatibility alongside the
fast tokenizer JSON. The Fairseq dictionary and duplicate PyTorch-bin, Flax,
TensorFlow and Rust weights are unnecessary for this Hugging Face pipeline.
This task downloaded only the model card, model/config metadata and license text;
the pipeline owner handles the actual MLM/tokenizer snapshot.

## English POS tagger

The existing `nltk/nltk_data` revision
`550b6625bcef1f2abff2ff770a5a0d272c9c6b2a` contains
`packages/taggers/averaged_perceptron_tagger_eng.zip`.

- Local archive: `.cache/corpora/averaged_perceptron_tagger_eng.zip`.
- Size: 1,539,115 bytes.
- SHA256: `6025f530624335c67d6547d44757b357b4e79bae030a0383e9887a92c1718f0b`.
- ZIP CRC verification passed. It contains three JSON files for weights, classes
  and the tag dictionary, under `averaged_perceptron_tagger_eng/`.
- The pinned NLTK package XML declares MIT License and links the original
  `sloria/textblob-aptagger` project. Its MIT text is retained as
  `TAGGER_LICENSE_MIT.txt`, from author commit
  `fb98bbd16a83650cab4819c4b89f0973e60fb3fe`.

For NLTK's data loader, extraction must produce
`<nltk_data_root>/taggers/averaged_perceptron_tagger_eng/` containing the three
JSON members. The archive has only been downloaded and inspected here; it has
not been installed or used to tag text by this retrieval task.

## Existing WordNet reuse

Reuse the verified WordNet 3.0 archive `.cache/corpora/wordnet.zip` and the existing
notice at `references/wordnet/LICENSE`. Its SHA256 is
`7731175a77952e259390b496fab905e57118b8d19ad3a8383c67eee724ff443f`, and the file was
verified byte-for-byte against `wordnet/LICENSE` inside the original archive.
`references/wordnet/manifest.json` retains the WordNet source, revision and archive
hash. Preserve this notice when reusing the corpus.

The old WordNet manifest's `lookup_policy` documents the previous conservative
attack. A contextual method must record its own selection policy separately;
resource reuse does not make the two attack definitions identical.
