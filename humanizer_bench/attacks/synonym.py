"""Conservative WordNet synonym substitution, with no runtime NLP dependency.

This uses exact lower-case dictionary lemmas rather than guessing inflections
or a context's sense. A shared unique synset reduces ambiguity but does not
guarantee preserved grammar, meaning, or idiomatic usage; audit output quality.
WordNet is distributed separately under the Princeton WordNet license.
The optional corpus ZIP is loaded lazily and hash-checked; see THIRD_PARTY_NOTICES.md.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib
from io import BytesIO
from pathlib import Path
import random
import re
from zipfile import ZipFile

from .base import BaseAttack

_DEFAULT_PATH = str(Path(__file__).resolve().parents[2] / ".cache/corpora/wordnet.zip")
_DEFAULT_SHA256 = "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59"
_LEMMA = re.compile(r"[a-z]{4,}\Z")
# Do not change pieces of names, inflections, hyphenated words or possessives.
_TOKEN = re.compile(r"(?<![\w'-])[a-z]{4,}(?![\w'-])")
_PARTS = {"noun": "n", "verb": "v", "adj": "a", "adv": "r"}


class WordNetSynonymAttack(BaseAttack):
    """Replace a seeded fraction of unambiguous exact single-word lemmas.

    Source and replacement must each have exactly one WordNet synset across
    all parts of speech, and share that synset. Capitalization, collocations,
    short words and adjective syntactic markers are left untouched.
    """

    name = "synonym"

    def __init__(
        self, rate: float = 0.1, seed: int | None = 0,
        wordnet_path: str = _DEFAULT_PATH, wordnet_sha256: str = _DEFAULT_SHA256,
    ) -> None:
        if not 0 <= rate <= 1:
            raise ValueError("rate must be in [0, 1]")
        if not isinstance(wordnet_sha256, str) or len(wordnet_sha256) != 64 or any(
            c not in "0123456789abcdef" for c in wordnet_sha256
        ):
            raise ValueError("wordnet_sha256 must be a lowercase SHA256 digest")
        self.rate = rate
        self.seed = seed
        self.wordnet_path = str(wordnet_path)
        self.wordnet_sha256 = wordnet_sha256
        self._rng = random.Random(seed)
        self._candidates = None
        self.last_details = None

    def _load(self):
        if self._candidates is not None:
            return
        raw = Path(self.wordnet_path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.wordnet_sha256:
            raise ValueError("WordNet archive hash mismatch")
        senses = defaultdict(set)
        with ZipFile(BytesIO(raw)) as archive:
            for part, pos in _PARTS.items():
                for line in archive.read(f"wordnet/index.{part}").decode("utf-8").splitlines():
                    if not line or line[0].isspace():
                        continue
                    fields = line.split()
                    count = int(fields[2])
                    if count < 1 or len(fields) < 6 + count or fields[1] != pos:
                        raise ValueError(f"Malformed WordNet index.{part} entry")
                    if _LEMMA.fullmatch(fields[0]):
                        senses[fields[0]].update((pos, offset) for offset in fields[-count:])
            unique = {lemma: next(iter(ids)) for lemma, ids in senses.items() if len(ids) == 1}
            needed = set(unique.values())
            candidates = {}
            for part, pos in _PARTS.items():
                for line in archive.read(f"wordnet/data.{part}").decode("utf-8").splitlines():
                    if not line or line[0].isspace():
                        continue
                    fields = line.split()
                    key = pos, fields[0]
                    if key not in needed:
                        continue
                    count = int(fields[3], 16)
                    # data.adj uses both a and s, sharing offsets in index.adj.
                    words = {word for word in fields[4:4 + 2 * count:2]
                             if _LEMMA.fullmatch(word) and unique.get(word) == key}
                    if len(words) > 1:
                        for word in words:
                            candidates[word] = (f"{pos}:{key[1]}", tuple(sorted(words - {word})))
        self._candidates = candidates

    def transform(self, text: str) -> str:
        matches = list(_TOKEN.finditer(text))
        details = {
            "wordnet_path": self.wordnet_path, "wordnet_sha256": self.wordnet_sha256,
            "wordnet_verified": self._candidates is not None,
            "word_count": len(text.split()), "eligible_word_count": len(matches),
            "n_candidates": 0 if not matches else None,
            "replacement_count": 0, "replacements": [],
            "offsets": "zero-based character offsets in the original input",
            "input_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
        self.last_details = details
        if not matches or self.rate == 0:
            details["output_sha256"] = details["input_sha256"]
            return text
        self._load()
        details["wordnet_verified"] = True
        details["n_candidates"] = 0
        output, previous = [], 0
        for match in matches:
            source = match.group()
            candidate = self._candidates.get(source)
            if candidate is None:
                continue
            details["n_candidates"] += 1
            if self._rng.random() >= self.rate:
                continue
            synset, alternatives = candidate
            replacement = self._rng.choice(alternatives)
            output.extend((text[previous:match.start()], replacement))
            previous = match.end()
            details["replacements"].append({
                "start": match.start(), "end": match.end(), "old": source,
                "new": replacement, "synset": synset,
            })
        output.append(text[previous:])
        transformed = "".join(output)
        details["replacement_count"] = len(details["replacements"])
        details["output_sha256"] = hashlib.sha256(transformed.encode("utf-8")).hexdigest()
        return transformed
