"""Contextual lexical rewriting must preserve alignment and frozen selection rules."""

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

import pytest

from humanizer_bench.attacks.contextual_synonym import ContextualSynonymAttack


class Synset:
    def __init__(self, name, words):
        self._name, self.words = name, words

    def name(self):
        return self._name

    def lemmas(self):
        return [SimpleNamespace(name=lambda word=word: word) for word in self.words]


class Tokenizer:
    mask_token_id = 2
    is_fast = True

    def __init__(self):
        self.vocab = {"<bos>": 0, "<eos>": 1, "<mask>": 2}
        self.split_words = set()
        self.calls = []

    def token_id(self, word):
        return self.vocab.setdefault(word, len(self.vocab))

    def __call__(self, text, **kwargs):
        self.calls.append((text, kwargs))
        ids, offsets = [0], [(0, 0)]
        for match in re.finditer(r"[A-Za-z]+|[^\w\s]", text):
            word, start, end = match.group(), match.start(), match.end()
            if word in self.split_words:
                middle = start + max(1, len(word) // 2)
                pieces = [(word[:middle-start], start, middle), (word[middle-start:], middle, end)]
            else:
                pieces = [(word, start, end)]
            for piece, lo, hi in pieces:
                ids.append(self.token_id(piece))
                offsets.append((lo, hi))
        return {"input_ids": ids + [1], "attention_mask": [1] * (len(ids) + 1), "offset_mapping": offsets + [(0, 0)]}


@pytest.fixture
def attack(monkeypatch):
    result = ContextualSynonymAttack(tagger_path="unused", tagger_sha256="a" * 64)
    tokenizer = Tokenizer()
    tags = {"calm": "JJ", "quiet": "JJ", "breeze": "NN", "wind": "NN", "steadily": "RB", "smoothly": "RB",
            "ways": "NNS", "walking": "VBG", "done": "VBN", "Paris": "NNP", "ambiguous": "JJ", "walk": "VB"}
    tag_calls = []

    def tag(words):
        tag_calls.append(list(words))
        return [(word, tags.get(word, "DT")) for word in words]

    lexicon = {
        ("calm", "a"): [Synset("calm.a.01", ["calm", "quiet"])],
        ("quiet", "a"): [Synset("quiet.a.01", ["quiet"]), Synset("quiet.a.02", ["quiet"])],
        ("breeze", "n"): [Synset("breeze.n.01", ["breeze", "wind"])],
        ("steadily", "r"): [Synset("steadily.r.01", ["steadily", "smoothly"])],
        ("ambiguous", "a"): [Synset("ambiguous.a.01", ["ambiguous", "quiet"]), Synset("ambiguous.a.02", ["ambiguous", "calm"])],
        ("walk", "v"): [Synset("walking.v.01", ["walking", "strolling"])],
    }
    result._tokenizer = tokenizer
    result._tagger = SimpleNamespace(tag=tag)
    result._span_tokenizer = SimpleNamespace(span_tokenize=lambda text: [(m.start(), m.end()) for m in re.finditer(r"[A-Za-z]+|[^\w\s]", text)])
    result._wordnet = SimpleNamespace(synsets=lambda word, pos: lexicon.get((word, pos), []))
    result._model = SimpleNamespace()
    monkeypatch.setattr(result, "_load", lambda: None)
    calls = []

    def probabilities(encoded, position):
        calls.append((list(encoded["input_ids"]), position))
        values = defaultdict(lambda: -9.0)
        for word, probability in {"calm": -3.0, "quiet": -2.0, "breeze": -3.0, "wind": -2.5, "steadily": -3.0, "smoothly": -2.0}.items():
            values[tokenizer.token_id(word)] = probability
        return values

    monkeypatch.setattr(result, "_masked_log_probs", probabilities)
    result.fixture = SimpleNamespace(tokenizer=tokenizer, tags=tags, tag_calls=tag_calls, model_calls=calls)
    return result


def test_offsets_budget_and_simultaneous_clean_contexts(attack):
    text = "π calm calm calm calm calm filler filler filler filler filler filler."
    changed = attack(text)
    details = attack.last_details
    assert details["replacement_count"] == details["edit_budget"] == 2
    assert changed.startswith("π quiet quiet calm")
    assert changed.endswith("filler filler filler.")
    assert details["mlm_forward_calls"] == 5
    source_id = attack.fixture.tokenizer.token_id("calm")
    target_id = attack.fixture.tokenizer.token_id("quiet")
    for ids, position in attack.fixture.model_calls:
        assert ids[position] == source_id
        assert target_id not in ids  # previous selections never enter later contexts
    previous, pieces = 0, []
    for replacement in details["replacements"]:
        start, end = replacement["start"], replacement["end"]
        assert text[start:end] == replacement["old"]
        assert replacement["source_pos"] == replacement["target_pos"] == "JJ"
        pieces.extend((text[previous:start], replacement["new"]))
        previous = end
    assert "".join(pieces) + text[previous:] == changed


def test_source_exact_sense_fine_pos_and_target_context_pos_are_enforced(attack):
    attack.fixture.tags["quiet"] = "NN"
    text = "ways walking done Paris ambiguous walk calm"
    assert attack(text) == text
    reasons = {row["skip_reason"] for row in attack.last_details["positions"]}
    assert "source_pos_not_allowed" in reasons
    assert "source_polysemous_for_pos" in reasons
    assert "source_not_exact_wordnet_lemma" in reasons
    calm = next(row for row in attack.last_details["positions"] if row["old"] == "calm")
    assert calm["targets"][0]["skip_reason"] == "target_pos_mismatch"
    assert any("quiet" in words and "calm" not in words for words in attack.fixture.tag_calls)


def test_target_polysemy_is_allowed_and_single_bpe_is_required(attack):
    assert attack("calm") == "quiet"
    attack.fixture.tokenizer.split_words.add("quiet")
    assert attack("calm") == "calm"
    assert attack.last_details["positions"][0]["targets"][0]["skip_reason"] == "target_not_single_token"
    attack.fixture.tokenizer.split_words = {"calm"}
    assert attack("calm") == "calm"
    assert attack.last_details["positions"][0]["skip_reason"] == "source_not_single_token"


def test_context_window_never_truncates_original_or_sends_overlong_model_input(attack):
    attack.context_words = 1
    text = "prefix " * 300 + "calm " + "suffix " * 300
    changed = attack(text)
    assert changed == text.replace("calm", "quiet")
    assert all(len(ids) <= 512 for ids, _ in attack.fixture.model_calls)
    assert all(kwargs["truncation"] is False for _, kwargs in attack.fixture.tokenizer.calls)
    attack.context_words = 64
    attack.max_context_tokens = 4
    calls = len(attack.fixture.model_calls)
    assert attack(text) == text
    assert len(attack.fixture.model_calls) == calls
    assert any(row["skip_reason"] == "context_too_long" for row in attack.last_details["positions"])


def test_probability_guards_and_stable_tie_order(attack, monkeypatch):
    tokenizer = attack.fixture.tokenizer
    scores = {tokenizer.token_id("calm"): -3.0, tokenizer.token_id("quiet"): -4.1}
    monkeypatch.setattr(attack, "_masked_log_probs", lambda *args: defaultdict(lambda: -20.0, scores))
    assert attack("calm") == "calm"
    assert attack.last_details["positions"][0]["targets"][0]["skip_reason"] == "target_probability_loss"
    scores[tokenizer.token_id("calm")], scores[tokenizer.token_id("quiet")] = -8.0, -7.0
    assert attack("calm") == "calm"
    assert attack.last_details["positions"][0]["targets"][0]["skip_reason"] == "target_probability_floor"


def test_standard_library_import_and_construction_without_optional_dependencies():
    root = Path(__file__).resolve().parents[1]
    program = f'''
import builtins, sys
sys.path.insert(0, {str(root)!r})
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name.split('.')[0] in {{'nltk', 'torch', 'transformers'}}:
        raise AssertionError('optional dependency imported eagerly: ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
from humanizer_bench.attacks import ContextualSynonymAttack
ContextualSynonymAttack(tagger_path='unused', tagger_sha256='a' * 64)
'''
    completed = subprocess.run([sys.executable, "-I", "-c", program], capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr


def test_resource_hashes_fail_before_optional_import(tmp_path, monkeypatch):
    from humanizer_bench.attacks import contextual_synonym as module

    path = tmp_path / "wordnet.zip"
    path.write_bytes(b"fixture")
    attack = ContextualSynonymAttack(tagger_path=str(tmp_path), tagger_sha256="a" * 64,
                                    wordnet_path=str(path), wordnet_sha256="b" * 64)
    monkeypatch.setattr(module, "require", lambda *args: pytest.fail("hash failure imported dependencies"))
    with pytest.raises(ValueError, match="WordNet.*hash"):
        attack._load()


def test_tagger_directory_hash_is_checked_before_optional_import(tmp_path, monkeypatch):
    from humanizer_bench.attacks import contextual_synonym as module

    wordnet = tmp_path / "wordnet.zip"
    wordnet.write_bytes(b"fixture corpus")
    for name in module._TAGGER_FILES:
        (tmp_path / name).write_text("{}")
    result = ContextualSynonymAttack(tagger_path=str(tmp_path), tagger_sha256="a" * 64,
                                    wordnet_path=str(wordnet), wordnet_sha256=hashlib.sha256(wordnet.read_bytes()).hexdigest())
    monkeypatch.setattr(module, "require", lambda *args: pytest.fail("unverified resources imported dependencies"))
    with pytest.raises(ValueError, match="tagger.*hash"):
        result._load()


def test_verified_resources_use_public_nltk_paths_and_frozen_float32_model(tmp_path, monkeypatch):
    from humanizer_bench.attacks import contextual_synonym as module

    corpora = tmp_path / ".cache/corpora"
    tagger = corpora / "averaged_perceptron_tagger_eng"
    tagger.mkdir(parents=True)
    wordnet = corpora / "wordnet.zip"
    wordnet.write_bytes(b"verified fixture corpus")
    digest = hashlib.sha256()
    for name in sorted(module._TAGGER_FILES):
        raw = b"{}"
        (tagger / name).write_bytes(raw)
        digest.update(name.encode() + b"\0" + raw)
    calls = []
    paths = ["existing-resource-root"]
    fake_tagger = SimpleNamespace(load_from_json=lambda **kwargs: calls.append(("tagger", kwargs)))
    fake_nltk = SimpleNamespace(
        data=SimpleNamespace(path=paths, ZipFilePathPointer=lambda *args: args),
        corpus=SimpleNamespace(reader=SimpleNamespace(WordNetCorpusReader=lambda *args, **kwargs: object())),
        tag=SimpleNamespace(PerceptronTagger=lambda **kwargs: fake_tagger),
        tokenize=SimpleNamespace(TreebankWordTokenizer=lambda: object()),
    )
    model = SimpleNamespace()
    model.to = lambda device: calls.append(("device", device)) or model
    model.eval = lambda: calls.append(("eval", True))

    def loader(kind, value):
        def load(name, **kwargs):
            calls.append((kind, name, kwargs))
            return value
        return SimpleNamespace(from_pretrained=load)

    transformers = SimpleNamespace(AutoTokenizer=loader("tokenizer", Tokenizer()), AutoModelForMaskedLM=loader("model", model))
    monkeypatch.setattr(module, "require", lambda name: {"nltk": fake_nltk, "torch": object(), "transformers": transformers}[name])
    result = ContextualSynonymAttack(tagger_path=str(tagger), tagger_sha256=digest.hexdigest(),
                                    wordnet_path=str(wordnet), wordnet_sha256=hashlib.sha256(wordnet.read_bytes()).hexdigest())
    result._load()
    assert set(paths) == {"existing-resource-root", str(corpora), str(corpora.parent)}
    assert ("tagger", {"lang": "eng", "loc": str(tagger)}) in calls
    assert ("device", "cpu") in calls
    assert ("tokenizer", result.model_name, {"revision": result.revision, "use_fast": True}) in calls
    assert ("model", result.model_name, {"revision": result.revision, "dtype": "float32"}) in calls


@pytest.mark.models
def test_masked_model_sees_one_mask_and_all_other_clean_tokens(attack):
    torch = pytest.importorskip("torch")
    encoded = attack._encode("calm breeze")
    position = attack._token_position(encoded, 0, 4)
    target = attack.fixture.tokenizer.token_id("quiet")
    calls = []

    def model(**kwargs):
        calls.append(kwargs)
        logits = torch.zeros((1, len(encoded["input_ids"]), 32))
        logits[0, position, target] = 2.0
        return SimpleNamespace(logits=logits)

    attack._torch, attack._model = torch, model
    values = ContextualSynonymAttack._masked_log_probs(attack, encoded, position)
    assert len(calls) == 1
    ids = calls[0]["input_ids"][0].tolist()
    assert ids[position] == attack._tokenizer.mask_token_id
    assert ids[:position] + ids[position + 1:] == encoded["input_ids"][:position] + encoded["input_ids"][position + 1:]
    assert float(values[target]) > float(values[encoded["input_ids"][position]])


@pytest.mark.parametrize("params", [{"max_fraction": -0.1}, {"context_words": -1}, {"max_context_tokens": 513}, {"max_log_probability_loss": -1}])
def test_invalid_contextual_settings_fail_before_loading(params):
    with pytest.raises(ValueError):
        ContextualSynonymAttack(tagger_path="unused", tagger_sha256="a" * 64, **params)


def test_multisense_variant_unions_exact_sources_and_retains_target_support(attack):
    # Deliberately reverse the source ordering and include an inflection-only
    # match: only exact source lemmas may contribute, with stable provenance.
    synsets = [
        Synset("sense.z", ["ambiguous", "quiet", "calm"]),
        Synset("morphed.a.01", ["ambiguously", "quiet"]),
        Synset("sense.a", ["ambiguous", "quiet"]),
    ]
    attack._wordnet = SimpleNamespace(synsets=lambda *args, **kwargs: synsets)
    assert attack.require_unique_source_sense is True
    assert attack("ambiguous") == "ambiguous"
    assert attack.last_details["positions"][0]["source_senses"] == ["sense.a", "sense.z"]
    attack.require_unique_source_sense = False
    assert attack("ambiguous") == "quiet"
    position = attack.last_details["positions"][0]
    targets = {target["new"]: target for target in position["targets"]}
    assert position["source_senses"] == ["sense.a", "sense.z"]
    assert targets["quiet"]["synsets"] == ["sense.a", "sense.z"]
    assert targets["calm"]["synsets"] == ["sense.z"]
    chosen = attack.last_details["replacements"][0]
    assert chosen["synsets"] == ["sense.a", "sense.z"]
    assert chosen["synset"] == "sense.a"
    assert attack.last_details["mlm_forward_calls"] == 1


@pytest.mark.parametrize("value", [1, "False", None])
def test_unique_source_sense_flag_requires_boolean(value):
    with pytest.raises(ValueError, match="require_unique_source_sense"):
        ContextualSynonymAttack(tagger_path="unused", tagger_sha256="a" * 64, require_unique_source_sense=value)
