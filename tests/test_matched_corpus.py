"""The P1 control corpus keeps complete jointly matched pairs."""

from collections import Counter
import hashlib
import json

import pytest

from humanizer_bench.datasets import Example
from scripts import prepare_matched_corpus as prepare


@pytest.fixture
def candidates():
    return [Example(f"alpha beta {i}", 1, "ai") for i in range(8)] + [
        Example(f"human beta {i}", 0, "human") for i in range(8)
    ]


def test_pair_selection_matches_both_lengths_without_replacement(candidates):
    pairs, available = prepare.select_pairs(candidates, target_pairs=5, seed=0)
    assert available == 8
    assert len(pairs) == 5
    ids = [i for pair in pairs for i in pair]
    assert len(ids) == len(set(ids))
    for human, ai in pairs:
        assert candidates[human].label == 0 and candidates[ai].label == 1
        assert prepare.joint_length(candidates[human].text) == prepare.joint_length(candidates[ai].text)
    assert (pairs, available) == prepare.select_pairs(candidates, target_pairs=5, seed=0)


def test_same_word_count_different_character_count_is_not_a_match():
    examples = [Example("a b", 0, "human"), Example("long words", 1, "ai")]
    pairs, available = prepare.select_pairs(examples, target_pairs=5, seed=0)
    assert pairs == [] and available == 0


def test_saved_corpus_is_balanced_with_whole_pairs_in_each_fold(tmp_path, monkeypatch, candidates):
    calls = []

    def loader(**params):
        calls.append(params)
        return candidates

    monkeypatch.setattr(prepare, "load_hf_dataset", loader)
    output = prepare.prepare_corpus(target_pairs=5, seed=0, results_dir=tmp_path)
    record = json.loads(output.read_text())
    assert calls[0]["limit"] is None
    assert calls[0]["human_dataset"] == "fancyzhx/ag_news"
    assert record["status"] == "completed"
    assert record["candidate_pool"]["n"] == len(candidates)
    assert record["matching"]["available_pairs"] == 8
    assert record["corpus"]["counts_by_label"] == {"0": 5, "1": 5}
    artifact = record["corpus_artifact"]
    path = output.parent / artifact["path"]
    assert artifact["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r["row_id"] for r in rows] == list(range(10))
    for pair_id in range(5):
        pair = [r for r in rows if r["pair_id"] == pair_id]
        assert len(pair) == 2
        assert {r["label"] for r in pair} == {0, 1}
        assert len({r["fold"] for r in pair}) == 1
        assert len({(r["word_count"], r["char_count"]) for r in pair}) == 1
    for fold in range(5):
        assert Counter(r["label"] for r in rows if r["fold"] == fold) == {0: 1, 1: 1}
    for feature in ("words", "characters"):
        assert record["distributions"][feature]["exact_overlap"] == 1
        assert record["distributions"][feature]["ks_distance"] == 0
        for model in ("stump", "histogram"):
            result = record["length_classifiers"][feature][model]
            assert result["accuracy"] == result["auc"] == 0.5
            assert result["abstention_rate"] == 0
    second = prepare.prepare_corpus(target_pairs=5, seed=0, results_dir=tmp_path / "repeat")
    second_record = json.loads(second.read_text())
    assert second_record["corpus"]["sha256"] == record["corpus"]["sha256"]
    assert second_record["corpus_artifact"]["sha256"] == artifact["sha256"]


def test_insufficient_common_support_records_failure(tmp_path, monkeypatch, candidates):
    monkeypatch.setattr(prepare, "load_hf_dataset", lambda **params: candidates)
    with pytest.raises(ValueError, match="available.*8.*requested.*9"):
        prepare.prepare_corpus(target_pairs=9, results_dir=tmp_path)
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert record["status"] == "failed"
    assert record["candidate_pool"]["n"] == len(candidates)
    assert record["matching"]["available_pairs"] == 8
    assert record["corpus_artifact"] is None
    assert record["error"]["type"] == "ValueError"
    assert record["provenance"]["git_commit"]
