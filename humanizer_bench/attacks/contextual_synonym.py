"""Deterministic WordNet candidates checked by POS and an independent masked LM.

These local checks are a candidate-quality filter, not a guarantee of meaning
or grammaticality. All candidate contexts are clean; edits are applied together
only after ranking, with a fixed document budget. No detector is consulted.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
import hashlib
import math
from pathlib import Path
import re

from .._deps import require
from .base import BaseAttack
from .synonym import _DEFAULT_PATH, _DEFAULT_SHA256

_WORD = re.compile(r"[a-z]+\Z")
_POS = {"NN": "n", "JJ": "a", "RB": "r", "VB": "v", "VBP": "v"}
_TAGGER_FILES = tuple(sorted(f"averaged_perceptron_tagger_eng.{kind}.json" for kind in ("weights", "tagdict", "classes")))


def _directory_sha256(path):
    digest = hashlib.sha256()
    for name in _TAGGER_FILES:
        digest.update(name.encode("utf-8") + b"\0" + (Path(path) / name).read_bytes())
    return digest.hexdigest()


class ContextualSynonymAttack(BaseAttack):
    """Constrained exact-lemma substitution with frozen clean-context criteria."""

    name = "contextual_synonym"

    def __init__(
        self, *, tagger_path: str, tagger_sha256: str,
        wordnet_path: str = _DEFAULT_PATH, wordnet_sha256: str = _DEFAULT_SHA256,
        model_name: str = "distilbert/distilroberta-base",
        revision: str = "fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b",
        max_fraction: float = 0.1, min_log_probability: float = -6.0,
        max_log_probability_loss: float = 1.0, context_words: int = 64,
        max_context_tokens: int = 512,
        require_unique_source_sense: bool = True,
    ) -> None:
        if type(require_unique_source_sense) is not bool:
            raise ValueError("require_unique_source_sense must be boolean")
        if not math.isfinite(max_fraction) or not 0 <= max_fraction <= 1:
            raise ValueError("max_fraction must be in [0, 1]")
        if not math.isfinite(min_log_probability) or min_log_probability > 0:
            raise ValueError("min_log_probability must be finite and nonpositive")
        if not math.isfinite(max_log_probability_loss) or max_log_probability_loss < 0:
            raise ValueError("max_log_probability_loss must be finite and nonnegative")
        if type(context_words) is not int or context_words < 0:
            raise ValueError("context_words must be a nonnegative integer")
        if type(max_context_tokens) is not int or not 3 <= max_context_tokens <= 512:
            raise ValueError("max_context_tokens must be an integer in [3, 512]")
        for value in (wordnet_sha256, tagger_sha256):
            if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("Resource hashes must be lowercase SHA256 digests")
        self.tagger_path, self.tagger_sha256 = str(tagger_path), tagger_sha256
        self.wordnet_path, self.wordnet_sha256 = str(wordnet_path), wordnet_sha256
        self.model_name, self.revision = model_name, revision
        self.max_fraction, self.min_log_probability = max_fraction, min_log_probability
        self.max_log_probability_loss = max_log_probability_loss
        self.context_words, self.max_context_tokens = context_words, max_context_tokens
        self.require_unique_source_sense = require_unique_source_sense
        self._torch = self._model = self._tokenizer = None
        self._wordnet = self._tagger = self._span_tokenizer = None
        self._resources_verified = False
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        wordnet = Path(self.wordnet_path).resolve()
        tagger = Path(self.tagger_path).resolve()
        if hashlib.sha256(wordnet.read_bytes()).hexdigest() != self.wordnet_sha256:
            raise ValueError("WordNet resource hash mismatch")
        if _directory_sha256(tagger) != self.tagger_sha256:
            raise ValueError("POS tagger directory hash mismatch")
        self._resources_verified = True
        nltk = require("nltk")
        self._torch = require("torch")
        transformers = require("transformers")
        # NLTK's public data roots serve both its normal corpus lookup and
        # process-local path validation. The corpus uses corpora/wordnet.zip.
        for directory in (wordnet.parent.parent, wordnet.parent, tagger.parent):
            value = str(directory)
            if value not in nltk.data.path:
                nltk.data.path.insert(0, value)
        pointer = nltk.data.ZipFilePathPointer(str(wordnet), "wordnet/")
        self._wordnet = nltk.corpus.reader.WordNetCorpusReader(pointer, omw_reader=None)
        self._tagger = nltk.tag.PerceptronTagger(load=False)
        self._tagger.load_from_json(lang="eng", loc=str(tagger))
        self._span_tokenizer = nltk.tokenize.TreebankWordTokenizer()
        self._tokenizer = transformers.AutoTokenizer.from_pretrained(self.model_name, revision=self.revision, use_fast=True)
        if not self._tokenizer.is_fast or self._tokenizer.mask_token_id is None:
            raise ValueError("Contextual rewriting requires a fast masked-LM tokenizer with offsets")
        self._model = transformers.AutoModelForMaskedLM.from_pretrained(
            self.model_name, revision=self.revision, dtype="float32",
        ).to("cpu")
        self._model.eval()

    def _tags(self, words):
        tagged = self._tagger.tag(words)
        if [word for word, _ in tagged] != words:
            raise ValueError("POS tagger changed token identity or alignment")
        return [tag for _, tag in tagged]

    def _encode(self, text):
        return self._tokenizer(text, return_offsets_mapping=True, truncation=False, add_special_tokens=True)

    @staticmethod
    def _token_position(encoded, start, end):
        offsets = encoded["offset_mapping"]
        found = [i for i, (lo, hi) in enumerate(offsets) if max(lo, start) < min(hi, end)]
        return found[0] if len(found) == 1 and tuple(offsets[found[0]]) == (start, end) else None

    def _masked_log_probs(self, encoded, position):
        ids = list(encoded["input_ids"])
        ids[position] = self._tokenizer.mask_token_id
        fields = {key: value for key, value in encoded.items() if key in ("input_ids", "attention_mask", "token_type_ids")}
        fields["input_ids"] = ids
        inputs = {key: self._torch.tensor([value], dtype=self._torch.long, device="cpu") for key, value in fields.items()}
        with self._torch.no_grad():
            logits = self._model(**inputs).logits[0, position, :]
            values = self._torch.log_softmax(logits.float(), dim=-1)
        if not self._torch.isfinite(values).all().item():
            raise ValueError("Masked-LM log probabilities must be finite")
        return values

    def _proposal(self, text, spans, words, tags, index, whitespace, starts, record):
        start, end = spans[index]
        source = words[index]
        if not _WORD.fullmatch(source):
            record["skip_reason"] = "source_not_lowercase_ascii_word"
            return None
        if tags[index] not in _POS:
            record["skip_reason"] = "source_pos_not_allowed"
            return None
        synsets = {synset.name(): synset for synset in self._wordnet.synsets(source, pos=_POS[tags[index]])
                   if any(lemma.name() == source for lemma in synset.lemmas())}
        record["source_senses"] = sorted(synsets)
        if not synsets or self.require_unique_source_sense and len(synsets) != 1:
            record["skip_reason"] = "source_polysemous_for_pos" if synsets else "source_not_exact_wordnet_lemma"
            return None
        support = {}
        for name, synset in sorted(synsets.items()):
            for lemma in synset.lemmas():
                word = lemma.name()
                if _WORD.fullmatch(word) and word != source:
                    support.setdefault(word, []).append(name)
        support = {word: sorted(set(names)) for word, names in support.items()}
        options = sorted(support)
        if not options:
            record["skip_reason"] = "no_single_word_synonyms"
            return None
        word_index = bisect_right(starts, start) - 1
        lo = whitespace[max(0, word_index - self.context_words)].start()
        hi = whitespace[min(len(whitespace) - 1, word_index + self.context_words)].end()
        window, local_start, local_end = text[lo:hi], start - lo, end - lo
        encoded = self._encode(window)
        record.update(context_start=lo, context_end=hi, context_token_count=len(encoded["input_ids"]), synset=record["source_senses"][0])
        if len(encoded["input_ids"]) > self.max_context_tokens:
            record["skip_reason"] = "context_too_long"
            return None
        position = self._token_position(encoded, local_start, local_end)
        if position is None:
            record["skip_reason"] = "source_not_single_token"
            return None
        allowed = []
        for target in options:
            measured = {"new": target, "target_pos": None, "target_log_probability": None,
                        "skip_reason": None, "synsets": support[target]}
            record["targets"].append(measured)
            substituted = words[:]
            substituted[index] = target
            measured["target_pos"] = self._tags(substituted)[index]
            if measured["target_pos"] != tags[index]:
                measured["skip_reason"] = "target_pos_mismatch"
                continue
            target_text = window[:local_start] + target + window[local_end:]
            replacement = self._encode(target_text)
            target_position = self._token_position(replacement, local_start, local_start + len(target))
            if target_position is None:
                measured["skip_reason"] = "target_not_single_token"
                continue
            old_ids, new_ids = encoded["input_ids"], replacement["input_ids"]
            if target_position != position or old_ids[:position] + old_ids[position + 1:] != new_ids[:position] + new_ids[position + 1:]:
                measured["skip_reason"] = "target_changes_context_tokenization"
                continue
            measured["token_id"] = new_ids[position]
            allowed.append(measured)
        if not allowed:
            record["skip_reason"] = "no_pos_and_token_compatible_targets"
            return None
        self.last_details["n_candidates"] += 1
        self.last_details["mlm_forward_calls"] += 1
        probabilities = self._masked_log_probs(encoded, position)
        source_probability = float(probabilities[encoded["input_ids"][position]])
        if not math.isfinite(source_probability):
            raise ValueError("Source log probability must be finite")
        record["source_log_probability"] = source_probability
        qualified = []
        for target in allowed:
            value = float(probabilities[target["token_id"]])
            if not math.isfinite(value):
                raise ValueError("Target log probability must be finite")
            target.update(target_log_probability=value, margin=value - source_probability)
            if value < self.min_log_probability:
                target["skip_reason"] = "target_probability_floor"
            elif value < source_probability - self.max_log_probability_loss:
                target["skip_reason"] = "target_probability_loss"
            else:
                qualified.append(target)
        if not qualified:
            record["skip_reason"] = "no_probability_qualified_targets"
            return None
        chosen = min(qualified, key=lambda target: (-target["target_log_probability"], target["new"]))
        record.update(skip_reason=None, status="qualified", synset=chosen["synsets"][0])
        return {"start": start, "end": end, "old": source, "new": chosen["new"],
                "source_pos": tags[index], "target_pos": chosen["target_pos"],
                "source_log_probability": source_probability, "target_log_probability": chosen["target_log_probability"],
                "margin": chosen["margin"], "synset": chosen["synsets"][0],
                "synsets": chosen["synsets"], "source_senses": record["source_senses"]}

    def transform(self, text):
        words_count = len(text.split())
        budget = max(1, math.ceil(self.max_fraction * words_count)) if words_count and self.max_fraction else 0
        self.last_details = {
            "status": "running", "input_text": text, "word_count": words_count,
            "edit_budget": budget, "n_candidates": 0, "mlm_forward_calls": 0,
            "replacement_count": 0, "replacements": [], "positions": [],
            "model": {"model_id": self.model_name, "revision": self.revision, "device": "cpu", "dtype": "float32"},
            "resources": {"wordnet_path": self.wordnet_path, "wordnet_sha256": self.wordnet_sha256,
                          "tagger_path": self.tagger_path, "tagger_sha256": self.tagger_sha256,
                          "tagger_hash_format": "sorted expected three basenames as UTF-8 basename + NUL + raw file bytes"},
            "selection": {"max_fraction": self.max_fraction, "min_log_probability": self.min_log_probability,
                          "require_unique_source_sense": self.require_unique_source_sense,
                          "max_log_probability_loss": self.max_log_probability_loss,
                          "context_words_each_side": self.context_words, "max_context_tokens": self.max_context_tokens,
                          "ranking": "margin descending, source character offset ascending, target lexicographic"},
            "scope": "Clean-context POS/MLM filters do not guarantee meaning, agreement or idiomaticity after simultaneous edits.",
        }
        try:
            if not budget:
                self.last_details.update(status="completed", output_text=text, changed_text=False, replacement_fraction=0.0)
                return text
            self._load()
            self.last_details["resources"]["hashes_verified"] = self._resources_verified
            spans = list(self._span_tokenizer.span_tokenize(text))
            words = [text[start:end] for start, end in spans]
            tags = self._tags(words)
            whitespace = list(re.finditer(r"\S+", text))
            starts = [word.start() for word in whitespace]
            proposals = []
            for index, (start, end) in enumerate(spans):
                record = {"start": start, "end": end, "old": words[index], "source_pos": tags[index],
                          "status": "skipped", "skip_reason": None, "targets": [], "source_senses": []}
                self.last_details["positions"].append(record)
                proposal = self._proposal(text, spans, words, tags, index, whitespace, starts, record)
                if proposal is not None:
                    proposals.append((proposal, record))
            proposals.sort(key=lambda pair: (-pair[0]["margin"], pair[0]["start"], pair[0]["new"]))
            for _, record in proposals[budget:]:
                record.update(status="skipped", skip_reason="document_edit_budget")
            selected = sorted(proposals[:budget], key=lambda pair: pair[0]["start"])
            pieces, previous = [], 0
            for replacement, record in selected:
                record["status"] = "selected"
                pieces.extend((text[previous:replacement["start"]], replacement["new"]))
                previous = replacement["end"]
            pieces.append(text[previous:])
            output = "".join(pieces)
            self.last_details.update(
                status="completed", output_text=output, replacements=[pair[0] for pair in selected],
                replacement_count=len(selected), changed_text=output != text,
                replacement_fraction=len(selected) / words_count,
                skip_counts=dict(Counter(record["skip_reason"] for record in self.last_details["positions"] if record["skip_reason"])),
                target_skip_counts=dict(Counter(target["skip_reason"] for record in self.last_details["positions"] for target in record["targets"] if target["skip_reason"])),
            )
            return output
        except BaseException as error:
            self.last_details.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
            raise
