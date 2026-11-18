"""P3 acceptance is stricter than successful generic archive analysis."""

from copy import deepcopy
import hashlib
from itertools import combinations
import json
from pathlib import Path

import pytest

from scripts import analyze_p1 as audit
from scripts import analyze_p3 as analysis
from scripts import run_experiment as runner
from scripts import validate_p3_gate as gate


def _save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False))
    return audit._hash(path)


@pytest.fixture(scope="module")
def complete_archives(tmp_path_factory):
    directory = tmp_path_factory.mktemp("p3-full-grid")
    metadata = []
    for pair in range(2000):
        for label in (0, 1):
            text = f"This complete fixture passage retains all details {pair:04d}."
            if pair == 0:
                text += "\u0085Retain next-line control.\u2028Retain line separator.\u2029Retain paragraph separator."
            metadata.append({"row_id": len(metadata), "pair_id": pair, "candidate_row_id": len(metadata),
                             "label": label, "source": "human" if label == 0 else "ai", "text": text,
                             "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                             "word_count": len(text.split()), "char_count": len(text), "fold": pair % 5})
    corpus = directory / "fixed.corpus.jsonl"
    corpus.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in metadata))
    preparation = directory / "fixed.json"
    _save(preparation, {"status": "completed", "config": {"target_pairs": 2000},
                        "corpus_artifact": {"path": corpus.name, "sha256": audit._hash(corpus), "row_count": 4000, "complete": True}})
    config = {
        "dataset": {"name": "hf-matched", "params": {"path": str(corpus), "sha256": audit._hash(corpus)}},
        "detectors": [{"name": "heuristic", "params": {}},
                      {"name": "perplexity", "params": {"model_name": "distilbert/distilgpt2", "revision": "a" * 40}},
                      {"name": "fast_detect_gpt", "params": {"model_name": "distilbert/distilgpt2", "revision": "a" * 40,
                                                             "criterion_threshold": 0.0, "precision_audit": True}}],
        # Duplicate names deliberately require index-based five-attack coverage.
        "attacks": [{"name": "noise", "params": {"rate": rate, "seed": 0}} for rate in (0, .1, .2, .3, .4)],
    }
    effective, components = runner._resolve_config(config)
    rows, rewrites, groups = [], [], {}
    for d, detector in enumerate(effective["detectors"]):
        for a in (None, *range(5)):
            selected = []
            for original in metadata:
                row = {key: original[key] for key in ("row_id", "label", "source", "text", "text_sha256")}
                row.update(detector_index=d, detector=detector["name"], attack_index=a,
                           condition="clean" if a is None else "noise", score=.9 if row["label"] else .1,
                           prediction=row["label"], abstained=False)
                if d == 2:
                    z = 1.0 if row["label"] else -1.0
                    row["details"] = {"raw_discrepancy": z, "criterion_threshold": 0.0,
                                      "reference_float32": {"raw_discrepancy32": z, "status": "valid"}}
                rows.append(row)
                selected.append(row)
            groups[d, a] = selected
    for a in range(5):
        for row in metadata:
            if row["label"]:
                rewrites.append({**row, "attack_index": a, "attack": "noise", "clean_text": row["text"],
                                 "clean_sha256": row["text_sha256"]})
    scores, rewrite_path = directory / "fixed.scores.jsonl", directory / "fixed.rewrites.jsonl"
    for path, saved in ((scores, rows), (rewrite_path, rewrites)):
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in saved))
    examples = [runner.SavedCorpusDataset(str(corpus), audit._hash(corpus))]
    models = runner._model_info(components)
    for model in models:
        model.update(loaded_in_current_run=True, device="cpu", dtype="torch.float32", torch_num_threads=4)
    source = {
        "status": "completed", "started_at_utc": "2026-11-18T01:00:00Z", "finished_at_utc": "2026-11-18T02:00:00Z",
        "wall_seconds": 3600, "config": effective, "corpus": runner._corpus_info(list(examples[0])), "models": models,
        "provenance": {"git_commit": "b" * 40, "runner_sha256": audit._hash(runner.__file__),
                       "core_sha256": gate._core_hash(), "versions": {"torch": "fixture", "transformers": "fixture", "datasets": "fixture"}},
        "results": [],
    }
    for key, path, count in (("score_artifact", scores, len(rows)), ("rewrite_artifact", rewrite_path, len(rewrites))):
        source[key] = {"schema_version": 1, "path": str(path), "sha256": audit._hash(path),
                       "complete": True, "row_count": count, "expected_rows": count}
    matrix = []
    for d, detector in enumerate(effective["detectors"]):
        for a in range(5):
            cell = {"detector_index": d, "detector": detector["name"], "attack_index": a, "attack": "noise", "n": 4000, "n_pairs": 2000,
                    "acc_clean": 1.0, "acc_attacked": 1.0, "drop": 0.0, "fpr_clean": 0.0, "fpr_attacked": 0.0,
                    "auc_clean": 1.0, "auc_attacked": 1.0, "abstention_clean": 0.0, "abstention_attacked": 0.0}
            source["results"].append(dict(cell, ci_95=None))
            matrix.append(dict(cell, ci_95={key: [value, value] for key, value in cell.items()
                                           if key in ("acc_clean", "acc_attacked", "drop", "fpr_clean", "fpr_attacked", "abstention_clean", "abstention_attacked")},
                               transitions=audit.transition_analysis(groups[d, None], groups[d, a], detector["name"])))
    p2 = directory / "p2.json"
    _save(p2, {"status": "completed", "gate": {"gate_passed": True},
               "config": {"model": {"model_name": "distilbert/distilgpt2", "revision": "a" * 40, "max_length": 512}},
               "calibration": {"criterion_threshold": 0.0, "reference_float32": {"complete": True, "criterion_threshold": 0.0}}})
    evidence = directory / "authorization.json"
    _save(evidence, {"maintainer_authorized": True, "scope": "quality-limited controls only"})
    registration = {
        "schema_version": 1, "study": "P3", "status": "frozen", "registered_at_utc": "2026-11-18T00:00:00Z",
        "corpus": {"path": str(corpus), "sha256": audit._hash(corpus),
                   "preparation_manifest": {"path": str(preparation), "sha256": audit._hash(preparation)}},
        "p2_reference": {"path": str(p2), "sha256": audit._hash(p2), "criterion_threshold": 0.0},
        "source_provenance": {key: source["provenance"][key] for key in ("git_commit", "runner_sha256", "core_sha256")},
        "analysis_script_sha256": audit._hash(analysis.__file__),
        "analysis": {"n_bootstrap": 1000, "contrast_bootstrap": 20000, "seed": 0},
        "authorization": {"route": "quality_limited_controls", "evidence": [{"path": str(evidence), "sha256": audit._hash(evidence)}],
                          "claim_scope": "Measured controls; no qualified readable-humanizer claim.", "limitations": ["Meaning and coverage qualifications failed."]},
    }
    analyzed = {
        "status": "completed", "started_at_utc": "2026-11-18T03:00:00Z", "config": effective, "corpus": source["corpus"],
        "models": models, "source_provenance": source["provenance"], "provenance": {"script_sha256": audit._hash(analysis.__file__)},
        "pairing": {"n_pairs": 2000, "unit": "saved pair_id; both rows and all detector/attack conditions retained",
                    "row_order_within_pair": "human, AI", "pair_id_order": list(range(2000)),
                    "equal_word_length_pairs": 2000, "equal_character_length_pairs": 2000,
                    "corpus_artifact": {"path": str(corpus), "sha256": audit._hash(corpus)},
                    "preparation_manifest": {"path": str(preparation), "sha256": audit._hash(preparation), "config": {"target_pairs": 2000}, "candidate_pool": None}},
        "analysis_config": registration["analysis"] | {"contrast_family_size": 15,
                         "drop_metric": "bootstrap_ci_diff(block_accuracy), flatten both members inside metric",
                         "contrast_metric": "bootstrap_ci_diff(mean per-pair correctness loss)",
                         "family_correction": "Bonferroni familywise 95% intervals in addition to pointwise 95% intervals",
                         "auc_intervals": "not computed; clean/attacked AUC are point estimates"},
        "matrix": matrix,
        "contrasts": [{"attack": "noise", "attack_index": a, "detector_a_index": first, "detector_b_index": second,
                       "detector_a": effective["detectors"][first]["name"], "detector_b": effective["detectors"][second]["name"],
                       "sign": "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy", "contrast": 0,
                       "pointwise_ci_95": [0, 0], "familywise_ci_95": [0, 0], "family_size": 15,
                       "per_contrast_family_confidence": 1 - .05 / 15}
                      for a in range(5) for first, second in combinations(range(3), 2)],
        "rewrite_diagnostics": analysis.rewrite_diagnostics(rewrites, effective["attacks"]),
        "precision_audit": analysis.precision_by_condition(source, groups, p2),
    }
    return config, source, analyzed, registration


@pytest.fixture
def frozen_inputs(tmp_path, complete_archives):
    config, source, analyzed, registration = deepcopy(complete_archives)
    config_path, raw_path, analysis_path, registration_path = [tmp_path / name for name in ("config.json", "raw.json", "analyzed.json", "registration.json")]
    registration["config"] = {"path": str(config_path), "sha256": _save(config_path, config)}
    raw_sha = _save(raw_path, source)
    analyzed["source"] = {"path": str(raw_path), "sha256": raw_sha,
                          "score_artifact": source["score_artifact"], "rewrite_artifact": source["rewrite_artifact"]}
    _save(analysis_path, analyzed)
    _save(registration_path, registration)
    return registration_path, raw_path, analysis_path


def _run(paths, output):
    registration, source, analyzed = paths
    return gate.validate(registration, source, analyzed, registration_sha256=audit._hash(registration),
                         experiment_sha256=audit._hash(source), analysis_sha256=audit._hash(analyzed), results_dir=output)


def test_full_five_attack_grid_accepts_registered_family_and_records_scope(frozen_inputs, tmp_path):
    output = _run(frozen_inputs, tmp_path / "gate")
    result = json.loads(output.read_text())
    assert result["status"] == "completed" and result["gate"]["gate_passed"]
    assert result["gate"]["score_rows"] == 4000 * 3 * 6
    assert result["gate"]["rewrite_rows"] == 2000 * 5 and result["gate"]["contrasts"] == 3 * 5
    assert result["authorization"]["route"] == "quality_limited_controls"
    assert "no qualified" in result["authorization"]["claim_scope"]


def test_full_gate_preserves_non_lf_unicode_line_characters(frozen_inputs, tmp_path):
    registration = json.loads(frozen_inputs[0].read_text())
    raw_corpus = Path(registration["corpus"]["path"]).read_bytes()
    assert all(character.encode() in raw_corpus for character in ("\u0085", "\u2028", "\u2029"))
    output = _run(frozen_inputs, tmp_path / "gate")
    assert json.loads(output.read_text())["gate"]["gate_passed"]


@pytest.mark.parametrize("mutation,match", [
    (lambda document: document["corpus"].update(n=12), "population"),
    (lambda document: document["config"]["detectors"].pop(), "configuration"),
])
def test_generic_completed_flag_does_not_admit_small_or_unregistered_matrix(frozen_inputs, tmp_path, mutation, match):
    path = frozen_inputs[1]
    document = json.loads(path.read_text())
    mutation(document)
    _save(path, document)
    with pytest.raises(ValueError, match=match):
        _run(frozen_inputs, tmp_path / "gate")
    failed = json.loads(next((tmp_path / "gate").glob("*.json")).read_text())
    assert failed["status"] == "failed" and not failed["gate"]["gate_passed"]


@pytest.mark.parametrize("mutation,match", [
    (lambda document: document["precision_audit"].update(review_required=True), "precision"),
    (lambda document: document["contrasts"].__setitem__(1, document["contrasts"][0]), "contrast.*grid"),
    (lambda document: document["matrix"][0]["ci_95"].update(drop=[.1, -.1]), "interval"),
    (lambda document: document["analysis_config"].update(contrast_bootstrap=4000), "bootstrap"),
    (lambda document: document["matrix"][0].update(drop=.1), "drop"),
])
def test_completed_analysis_still_fails_unresolved_review_or_statistical_mismatch(frozen_inputs, tmp_path, mutation, match):
    path = frozen_inputs[2]
    document = json.loads(path.read_text())
    mutation(document)
    _save(path, document)
    with pytest.raises(ValueError, match=match):
        _run(frozen_inputs, tmp_path / "gate")


@pytest.mark.parametrize("mutation,match", [
    (lambda document: document.update(registered_at_utc="2026-11-18T01:00:00Z"), "before"),
    (lambda document: document["authorization"].update(evidence=[]), "authorization"),
    (lambda document: document["p2_reference"].update(criterion_threshold=1.0), "P2.*cutoff"),
])
def test_registration_is_authority_for_timing_authorization_and_p2_cutoff(frozen_inputs, tmp_path, mutation, match):
    path = frozen_inputs[0]
    document = json.loads(path.read_text())
    mutation(document)
    _save(path, document)
    with pytest.raises(ValueError, match=match):
        _run(frozen_inputs, tmp_path / "gate")


def test_expected_input_hash_is_required_and_failures_are_saved(frozen_inputs, tmp_path):
    registration, source, analyzed = frozen_inputs
    with pytest.raises(ValueError, match="analysis.*hash"):
        gate.validate(registration, source, analyzed, registration_sha256=audit._hash(registration),
                      experiment_sha256=audit._hash(source), analysis_sha256="0" * 64, results_dir=tmp_path / "gate")
    failed = json.loads(next((tmp_path / "gate").glob("*.json")).read_text())
    assert failed["error"]["type"] == "ValueError"


@pytest.mark.parametrize("field,value,match", [
    ("expected", {"scores": 1}, "expected.*scores"),
    ("models", [{"component": "perplexity", "model_id": "wrong/model", "revision": "a" * 40}], "Registered model"),
])
def test_additional_frozen_expectations_cannot_be_ignored(frozen_inputs, tmp_path, field, value, match):
    path = frozen_inputs[0]
    document = json.loads(path.read_text())
    document[field] = value
    _save(path, document)
    with pytest.raises(ValueError, match=match):
        _run(frozen_inputs, tmp_path / "gate")


def test_runtime_version_drift_from_registration_is_rejected(frozen_inputs, tmp_path):
    path = frozen_inputs[0]
    document = json.loads(path.read_text())
    document["source_provenance"]["versions"] = {"torch": "a different frozen runtime"}
    _save(path, document)
    with pytest.raises(ValueError, match="versions"):
        _run(frozen_inputs, tmp_path / "gate")


def test_extra_frozen_helper_input_hash_is_enforced(frozen_inputs, tmp_path):
    path = frozen_inputs[0]
    document = json.loads(path.read_text())
    helper = tmp_path / "analysis_helper.py"
    helper.write_text("original frozen implementation")
    document["frozen_inputs"] = [{"path": str(helper), "sha256": audit._hash(helper)}]
    _save(path, document)
    helper.write_text("changed implementation")
    with pytest.raises(ValueError, match="frozen input.*hash"):
        _run(frozen_inputs, tmp_path / "gate")
