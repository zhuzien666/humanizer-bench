"""Properties of the held-out length audit and score-archive validation."""

import hashlib
import json

import pytest

from scripts import analyze_p1 as analysis


def test_overlap_identical_and_disjoint_distributions():
    same = analysis.distribution_metrics([2, 4, 2, 4], [0, 0, 1, 1], bin_width=1)
    assert same["exact_overlap"] == same["histogram_overlap"] == 1.0
    assert same["ks_distance"] == 0
    apart = analysis.distribution_metrics([1, 2, 10, 11], [0, 0, 1, 1], bin_width=1)
    assert apart["exact_overlap"] == apart["histogram_overlap"] == 0.0
    assert apart["ks_distance"] == 1.0
    assert same["by_label"]["0"]["median"] == 3


def test_nonmonotone_model_recognizes_two_tails_without_test_leakage():
    lengths = [1] * 20 + [5] * 40 + [9] * 20
    labels = [1] * 20 + [0] * 40 + [1] * 20
    fitted = analysis.fit_length_models(lengths, labels, [1, 5, 9, 100000])
    assert fitted["histogram"]["predictions"][:3] == [1, 0, 1]
    assert max(fitted["histogram"]["fit"]["edges"]) <= max(lengths)
    folds = analysis.stratified_folds(labels, n_splits=5, seed=0)
    first = analysis.length_oof(lengths, labels, folds)
    changed = list(lengths)
    changed[0] = 100000
    second = analysis.length_oof(changed, labels, folds)
    # A test example may change its prediction, never its fold's fitted model.
    for model in first:
        assert first[model]["fold_fits"][folds[0]] == second[model]["fold_fits"][folds[0]]
    assert first["histogram"]["predictions"] == labels


def _row(row_id, label, score, *, text="There are several words in this sentence."):
    return {
        "row_id": row_id, "label": label, "source": str(label),
        "detector": "heuristic", "detector_index": 0,
        "condition": "clean", "attack_index": None,
        "score": score, "prediction": int(score > 0.5), "abstained": score == 0.5,
        "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }


def test_transitions_keep_offsets_and_abstention_swaps_visible():
    clean = [_row(i, 1, score) for i, score in enumerate([0.8, 0.2, 0.5, 0.8])]
    attacked = [_row(i, 1, score) for i, score in enumerate([0.5, 0.8, 0.2, 0.2])]
    result = analysis.transition_analysis(clean, attacked, "heuristic")
    ai = result["by_label"]["1"]
    assert ai["lost_correct"] == 2
    assert ai["gained_correct"] == 1
    assert ai["net_lost_correct"] == 1
    assert ai["entered_abstention_ids"] == [0]
    assert ai["left_abstention_ids"] == [2]
    assert ai["net_abstention_change"] == 0
    assert not ai["abstaining_ids_unchanged"]
    assert ai["active_to_active_lost_correct"] == 1


def test_exact_matching_preserves_pairs_and_shared_length_distribution():
    lengths, labels = [1, 1, 1, 2, 4, 4], [0, 0, 1, 1, 0, 1]
    ids, pairs = analysis.matched_indices(lengths, labels)
    assert len(ids) == 4
    assert ids == sorted(i for pair in pairs for i in pair)
    assert all(labels[a] == 0 and labels[b] == 1 and lengths[a] == lengths[b] for a, b in pairs)
    assert (ids, pairs) == analysis.matched_indices(lengths, labels)
    assert analysis.matched_indices([1, 2], [0, 1]) == ([], [])


@pytest.fixture
def saved_experiment(tmp_path):
    clean = [_row(i, int(i < 5), 0.8 if i < 5 else 0.5) for i in range(10)]
    attacked = [_row(i, int(i < 5), 0.5) for i in range(10)]
    for row in attacked:
        row.update(condition="sentence_merge", attack_index=0)
    rows = clean + attacked
    archive = tmp_path / "experiment.scores.jsonl"
    archive.write_text("".join(json.dumps(row) + "\n" for row in rows))
    corpus_hash = hashlib.sha256()
    for row in clean:
        example = {key: row[key] for key in ("text", "label", "source")}
        corpus_hash.update((json.dumps(example, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode())
    summary = {
        "status": "completed",
        "config": {"threshold": 0.5, "seed": 0,
                   "dataset": {"name": "hf-mixed", "params": {"split": "train", "limit": 1}},
                   "detectors": [{"name": "heuristic", "params": {}}],
                   "attacks": [{"name": "sentence_merge", "params": {}}]},
        "corpus": {"n": 10, "counts_by_label": {"0": 5, "1": 5},
                   "counts_by_source": {"0": 5, "1": 5}, "sha256": corpus_hash.hexdigest()},
        "models": [],
        "score_artifact": {"path": archive.name, "row_count": 20, "expected_rows": 20,
                           "complete": True, "schema_version": 1,
                           "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()},
        "results": [{"detector": "heuristic", "attack": "sentence_merge", "n": 10,
                     "acc_clean": 1.0, "acc_attacked": 0.5, "drop": 0.5,
                     "fpr_clean": 0.0, "fpr_attacked": 0.0, "auc_clean": 1.0,
                     "abstention_clean": 0.5, "abstention_attacked": 1.0, "ci_95": None}],
    }
    path = tmp_path / "experiment.json"
    path.write_text(json.dumps(summary))
    return path, archive


def test_archive_validation_rejects_tampering_and_records_failure(tmp_path, saved_experiment):
    path, archive = saved_experiment
    analysis.validate_experiment(path)
    archive.write_text(archive.read_text().replace('"score": 0.8', '"score": 0.7'))
    with pytest.raises(ValueError, match="hash"):
        analysis.analyze(path, results_dir=tmp_path / "audit")
    failed = json.loads(next((tmp_path / "audit").glob("*.json")).read_text())
    assert failed["status"] == "failed"
    assert failed["error"]["type"] == "ValueError"
    assert failed["provenance"]["git_commit"]


def test_end_to_end_analysis_saves_all_heldout_predictions(tmp_path, monkeypatch, saved_experiment):
    path, archive = saved_experiment
    monkeypatch.setattr(analysis, "N_BOOTSTRAP", 20)
    output = analysis.analyze(path, results_dir=tmp_path / "audit")
    record = json.loads(output.read_text())
    assert record["status"] == "completed"
    assert record["exact_length_matched_subset"]["n"] == 10
    assert record["exact_length_matched_subset"]["word_distributions"]["exact_overlap"] == 1
    predictions_path = output.parent / record["heldout_predictions_artifact"]["path"]
    predictions = [json.loads(line) for line in predictions_path.read_text().splitlines()]
    assert len(predictions) == record["heldout_predictions_artifact"]["row_count"] == 60
    assert record["heldout_predictions_artifact"]["sha256"] == hashlib.sha256(predictions_path.read_bytes()).hexdigest()
    for feature in ("words", "characters"):
        for model in ("stump", "histogram"):
            rows = [r for r in predictions if r["subset"] == "full" and r["feature"] == feature and r["model"] == model]
            assert sorted(r["row_id"] for r in rows) == list(range(10))
            assert {r["fold"] for r in rows} == set(range(5))


def test_disjoint_length_support_is_a_result_not_a_validation_failure(tmp_path, monkeypatch, saved_experiment):
    path, archive = saved_experiment
    summary = json.loads(path.read_text())
    rows = [json.loads(line) for line in archive.read_text().splitlines()]
    for row in rows:
        row["text"] = "one" if row["label"] else "one two"
        row["text_sha256"] = hashlib.sha256(row["text"].encode()).hexdigest()
    archive.write_text("".join(json.dumps(row) + "\n" for row in rows))
    summary["score_artifact"]["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    digest = hashlib.sha256()
    for row in rows[:10]:
        example = {key: row[key] for key in ("text", "label", "source")}
        digest.update((json.dumps(example, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode())
    summary["corpus"]["sha256"] = digest.hexdigest()
    path.write_text(json.dumps(summary))
    monkeypatch.setattr(analysis, "N_BOOTSTRAP", 20)
    output = analysis.analyze(path, results_dir=tmp_path / "audit")
    record = json.loads(output.read_text())
    assert record["status"] == "completed"
    assert record["length_distributions"]["words"]["exact_overlap"] == 0
    assert not record["exact_length_matched_subset"]["common_support_available"]
    assert record["exact_length_matched_subset"]["n"] == 0


def test_missing_input_is_a_recorded_failure(tmp_path):
    with pytest.raises(FileNotFoundError):
        analysis.analyze(tmp_path / "missing.json", results_dir=tmp_path / "audit")
    failed = json.loads(next((tmp_path / "audit").glob("*.json")).read_text())
    assert failed["status"] == "failed"
    assert failed["error"]["type"] == "FileNotFoundError"
