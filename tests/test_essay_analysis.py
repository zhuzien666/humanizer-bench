"""Small-sample intervals and separate generator samples need explicit semantics."""

from scripts.analyze_essay import independent_rate_difference, wilson_interval, length_summary

import hashlib
import importlib.metadata
import json
from pathlib import Path
import pytest
import shutil
from scripts import analyze_essay


def test_zero_observed_errors_does_not_imply_zero_population_error():
    lower, upper = wilson_interval(0, 30)
    assert lower == 0 and 0 < upper < 1
    lower, upper = wilson_interval(30, 30)
    assert 0 < lower < 1 and upper == 1


def test_identical_mixed_generator_samples_are_not_falsely_paired():
    result = independent_rate_difference([0, 1], [0, 1], n_bootstrap=1000, seed=0)
    assert result["difference"] == 0
    assert result["ci_95"][0] < 0 < result["ci_95"][1]
    assert result["bootstrap_unit"] == "independent AI outputs within each generator; fixed task"


def test_identical_length_distributions_have_complete_binned_overlap():
    result = length_summary(["one two", "red sky"], [0, 1])
    assert result["word_histogram_overlap_width100"] == 1
    result = length_summary(["a "*2, "b "*150], [0, 1])
    assert result["word_histogram_overlap_width100"] == 0


def _case(path, name, *, alter_human=False):
    path.mkdir()
    rows = []
    for condition, attack_index, ai_scores in [("clean", None, [.9, .8] if name == "a" else [.2, .8]),
                                               ("merge", 0, [.5, .8] if name == "a" else [.2, .5]),
                                               ("rewrite", 1, [.2, .3])]:
        for i, (label, score) in enumerate(zip([0, 0, 1, 1], [.9, .2]+ai_scores)):
            text = "human"+str(i) if label == 0 else name+str(i)+condition
            if alter_human and i == 0 and attack_index == 0:
                score = .1
            rows.append({"row_id": i, "label": label, "source": "h"+str(i) if label == 0 else name+str(i),
                         "detector": "fixture_fulltext", "detector_index": 0, "attack_index": attack_index,
                         "condition": condition, "score": score, "text": text,
                         "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                         "details": {"covered_characters": len(text), "neutral_character_fraction": int(score == .5),
                                     "chunks": [{"start": 0, "end": len(text), "text": text, "tokens": 5, "score": score}]}})
    data = "".join(json.dumps(row)+"\n" for row in rows).encode()
    (path/"scores.jsonl").write_bytes(data)
    record = {"status": "completed", "score_artifact": {"complete": True, "path": "scores.jsonl",
               "sha256": hashlib.sha256(data).hexdigest(), "row_count": len(rows)},
              "corpus": {"n": 4}, "config": {"threshold": .5}}
    (path/"raw.json").write_text(json.dumps(record))
    return path/"raw.json"


def test_archive_only_analysis_counts_shared_humans_once_without_model_deps(tmp_path, monkeypatch):
    def missing(package):
        raise importlib.metadata.PackageNotFoundError(package)
    monkeypatch.setattr(analyze_essay.importlib.metadata, "version", missing)
    a, b = _case(tmp_path/"a", "a"), _case(tmp_path/"b", "b")
    out = analyze_essay.analyze({"a": a, "b": b}, results_dir=tmp_path/"analysis", n_bootstrap=40)
    record = json.loads(out.read_text())
    assert record["actual_corpus_size"] == 6  # shared two humans, four separate AI sources
    assert len(record["cells"]) == 6 and len(record["paired_drops"]) == 4
    assert record["paired_drops"][0]["to_abstention"] == 1
    assert record["library_versions"]["torch"] is None


def test_changed_human_controls_stop_analysis_and_leave_failure_record(tmp_path):
    a, b = _case(tmp_path/"a", "a", alter_human=True), _case(tmp_path/"b", "b")
    with pytest.raises(ValueError, match="Human controls changed"):
        analyze_essay.analyze({"a": a, "b": b}, results_dir=tmp_path/"analysis", n_bootstrap=40)
    records = [json.loads(p.read_text()) for p in (tmp_path/"analysis").glob("*.json")]
    assert len(records) == 1 and records[0]["status"] == "failed"


def test_analysis_reconstructs_aggregate_from_saved_chunks(tmp_path):
    path = _case(tmp_path/"case", "a")
    record = json.loads(path.read_text())
    data = [json.loads(line) for line in (path.parent/"scores.jsonl").read_text().split("\n") if line]
    data[0]["details"]["chunks"][0]["score"] = .1
    payload = "".join(json.dumps(row)+"\n" for row in data).encode()
    (path.parent/"scores.jsonl").write_bytes(payload)
    record["score_artifact"]["sha256"] = hashlib.sha256(payload).hexdigest()
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="aggregate"):
        analyze_essay._load(path)


def test_analysis_rejects_a_missing_declared_condition(tmp_path):
    path = _case(tmp_path/"case", "a")
    record = json.loads(path.read_text())
    record["config"].update(detectors=[{"name": "fixture"}], attacks=[{"name": "merge"}, {"name": "rewrite"}])
    archive = path.parent/"scores.jsonl"
    rows = [json.loads(x) for x in archive.read_text().split("\n") if x]
    data = "".join(json.dumps(r)+"\n" for r in rows if r["attack_index"] != 1).encode()
    archive.write_bytes(data)
    record["score_artifact"].update(sha256=hashlib.sha256(data).hexdigest(), row_count=8)
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="Declared detector/condition"):
        analyze_essay._load(path)


def test_analysis_checks_labels_against_frozen_input_archive(tmp_path):
    path = _case(tmp_path/"case", "a")
    record = json.loads(path.read_text())
    rows = [json.loads(x) for x in (path.parent/"scores.jsonl").read_text().split("\n") if x]
    original = [dict(r) for r in rows if r["attack_index"] is None]
    original[0]["label"] = 1
    payload = "".join(json.dumps(r)+"\n" for r in original).encode()
    corpus = path.parent/"input.jsonl"
    corpus.write_bytes(payload)
    record["corpus"]["input_artifact"] = {"path": str(corpus), "sha256": hashlib.sha256(payload).hexdigest()}
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="frozen input"):
        analyze_essay._load(path)


def _relocated_case(tmp_path):
    original = _case(tmp_path/"original", "a")
    summary = json.loads(original.read_text())
    score_bytes = (original.parent/"scores.jsonl").read_bytes()
    clean = [r for r in (json.loads(x) for x in score_bytes.decode().split("\n") if x)
             if r["attack_index"] is None]
    corpus_bytes = "".join(json.dumps(r)+"\n" for r in clean).encode()
    old_input = original.parent/"input.jsonl"
    summary["corpus"]["input_artifact"] = {"path": str(old_input), "sha256": hashlib.sha256(corpus_bytes).hexdigest()}
    original.write_text(json.dumps(summary))
    destination = tmp_path/"moved 档案 with spaces"
    destination.mkdir()
    (destination/"summary.json").write_bytes(original.read_bytes())
    (destination/"short-scores.jsonl").write_bytes(score_bytes)
    (destination/"short-input.jsonl").write_bytes(corpus_bytes)
    shutil.rmtree(original.parent)
    return destination/"summary.json", {"scores": destination/"short-scores.jsonl", "input": destination/"short-input.jsonl"}


def test_relocated_artifacts_keep_original_metadata_and_validation(tmp_path):
    path, artifacts = _relocated_case(tmp_path)
    before = path.read_bytes()
    summary, groups = analyze_essay._load(path, artifacts=artifacts)
    assert len(groups) == 3 and len(groups[0, None]) == summary["corpus"]["n"]
    assert path.read_bytes() == before
    assert not Path(summary["corpus"]["input_artifact"]["path"]).exists()


def test_relocation_never_loosens_original_content_hash(tmp_path):
    path, artifacts = _relocated_case(tmp_path)
    artifacts["input"].write_bytes(b'changed corpus\n')
    with pytest.raises(ValueError, match="frozen input archive hash"):
        analyze_essay._load(path, artifacts=artifacts)


def test_archive_analysis_does_not_require_a_git_checkout(tmp_path, monkeypatch):
    a, b = _case(tmp_path/"a", "a"), _case(tmp_path/"b", "b")
    monkeypatch.setattr(analyze_essay, "ROOT", tmp_path)
    out = analyze_essay.analyze({"a": a, "b": b}, results_dir=tmp_path/"reports", n_bootstrap=40)
    record = json.loads(out.read_text())
    assert record["status"] == "completed" and record["git_commit"] is None
    assert record["analysis_source_sha256"] == hashlib.sha256(Path(analyze_essay.__file__).read_bytes()).hexdigest()
