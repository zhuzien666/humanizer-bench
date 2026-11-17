"""Conservative exact-lemma substitution using a small WordNet-format fixture."""

from collections import defaultdict
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from humanizer_bench.attacks.synonym import WordNetSynonymAttack


@pytest.fixture
def wordnet(tmp_path):
    records = {
        "noun": [
            ("00000001", ["calmness", "serenity", "tranquilness"]),
            ("00000002", ["bank", "depository"]),
            ("00000003", ["bank", "banking_company"]),
            ("00000004", ["repair", "mending"]),
            ("00000005", ["zen", "chi"]),
            ("00000006", ["Cambridge", "Cantabrigia"]),
        ],
        "verb": [("00000001", ["repair", "mend"]), ("00000002", ["ease_up", "relax"])],
        "adj": [("00000001", ["asleep(p)", "dormant"])],
        "adv": [],
    }
    path = tmp_path / "wordnet.zip"
    with ZipFile(path, "w") as archive:
        for part, synsets in records.items():
            pos = {"noun": "n", "verb": "v", "adj": "a", "adv": "r"}[part]
            index = defaultdict(list)
            data = ["  1 Fixture header, not a synset.\n"]
            for offset, words in synsets:
                for word in words:
                    index[word.split("(")[0].lower()].append(offset)
                data.append(f"{offset} 00 {pos} {len(words):02x} " + " ".join(word + " 0" for word in words) + " 000 | fixture gloss\n")
            entries = ["  1 Fixture header, not a lemma.\n"]
            for lemma, offsets in sorted(index.items()):
                entries.append(f"{lemma} {pos} {len(offsets)} 0 {len(offsets)} 0 " + " ".join(offsets) + "\n")
            archive.writestr(f"wordnet/index.{part}", "".join(entries))
            archive.writestr(f"wordnet/data.{part}", "".join(data))
    return {"wordnet_path": str(path), "wordnet_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def test_substitution_uses_unique_sense_and_preserves_offsets(wordnet):
    text = "The calmness brought serenity."
    attack = WordNetSynonymAttack(rate=1.0, seed=5, **wordnet)
    transformed = attack(text)
    details = attack.last_details
    assert transformed != text
    assert details["n_candidates"] == details["replacement_count"] == 2
    assert details["wordnet_sha256"] == wordnet["wordnet_sha256"]
    assert details["wordnet_verified"]
    assert details["word_count"] == len(text.split())
    reconstructed, previous = [], 0
    for replacement in details["replacements"]:
        start, end = replacement["start"], replacement["end"]
        assert text[start:end] == replacement["old"]
        assert replacement["new"] in {"calmness", "serenity", "tranquilness"} - {replacement["old"]}
        assert replacement["synset"] == "n:00000001"
        reconstructed.extend((text[previous:start], replacement["new"]))
        previous = end
    reconstructed.append(text[previous:])
    assert "".join(reconstructed) == transformed


def test_ambiguous_inflected_proper_and_compound_forms_are_untouched(wordnet):
    # bank has two noun senses; repair spans noun/verb; depository's only
    # alternative is ambiguous. No stemming, case folding, or compound edits.
    text = "bank repair depository Serenity calmnesses calmness-like calmness2 calmness_name calmness's zen cambridge asleep relax"
    attack = WordNetSynonymAttack(rate=1.0, **wordnet)
    assert attack(text) == text
    assert attack.last_details["n_candidates"] == 0
    assert attack.last_details["replacements"] == []


def test_seeded_randomness_repeats_and_zero_rate_is_identity(wordnet):
    text = "calmness and serenity. " * 15
    first = WordNetSynonymAttack(rate=0.4, seed=19, **wordnet)(text)
    second = WordNetSynonymAttack(rate=0.4, seed=19, **wordnet)(text)
    assert first == second
    assert WordNetSynonymAttack(rate=0.0, **wordnet)(text) == text


def test_archive_hash_is_verified_before_dictionary_use(wordnet):
    params = {**wordnet, "wordnet_sha256": "0" * 64}
    with pytest.raises(ValueError, match="hash"):
        WordNetSynonymAttack(rate=1.0, **params)("A feeling of calmness.")


@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan")])
def test_invalid_rate_fails_early(rate):
    with pytest.raises(ValueError):
        WordNetSynonymAttack(rate=rate)


def test_pinned_corpus_and_license_metadata_match_download_when_present():
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "references/wordnet/manifest.json").read_text())
    path = root / manifest["local_archive_path"]
    if not path.exists():
        pytest.skip("optional WordNet corpus is not downloaded")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["sha256"]
    assert hashlib.sha256((root / manifest["license"]["path"]).read_bytes()).hexdigest() == manifest["license"]["sha256"]
    assert manifest["revision"] in manifest["source_url"]
