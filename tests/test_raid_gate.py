"""The transfer Gate requires frozen authority and source/domain identities."""

from copy import deepcopy
import hashlib
from itertools import combinations
import json
from pathlib import Path
from uuid import UUID

import pytest

from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.datasets import SavedCorpusDataset
from scripts import analyze_p1 as audit
from scripts import analyze_p3 as p3
from scripts import analyze_raid as raid
from scripts import run_experiment as runner
from scripts import validate_p3_gate as previous
from scripts import validate_raid_gate as gate


def _save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False))
    return audit._hash(path)


@pytest.fixture(scope="module")
def cohort(tmp_path_factory):
    directory = tmp_path_factory.mktemp("raid-gate")
    metadata = []
    for pair in range(500):
        domain, rank = ("news", pair) if pair < 250 else ("reviews", pair - 250)
        human, ai = str(UUID(int=pair * 2 + 1)), str(UUID(int=pair * 2 + 2))
        for label in (0, 1):
            text = f"{'Human' if label == 0 else 'Machine generated longer'}\u0085passage\u2028number\u2029{pair}."
            raid_id = human if label == 0 else ai
            metadata.append({"row_id": len(metadata), "pair_id": f"raid:{domain}:{human}", "label": label,
                             "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                             "source": f"liamdugan/raid:{domain}:{'human' if label == 0 else 'gpt3'}",
                             "source_id": human, "human_source_id": human, "ai_generation_id": ai, "raid_id": raid_id,
                             "adv_source_id": raid_id, "domain": domain, "title": f"Title {0 if pair == 1 else pair}",
                             "model": "human" if label == 0 else "gpt3", "attack": "none",
                             "decoding": "" if label == 0 else "sampling", "repetition_penalty": "" if label == 0 else "no",
                             "fold": rank % 5, "word_count": len(text.split()), "char_count": len(text)})
    corpus = directory / "raid.corpus.jsonl"
    corpus.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in metadata))
    pairs = [[i, i + 1] for i in range(0, 1000, 2)]
    domains = raid.validate_source_pairs(metadata, pairs)
    prep = {"status": "completed", "config": {"dataset": "raid-source-paired", "pairs_per_domain": 250, "folds": 5},
            "corpus_artifact": {"schema_version": 1, "path": corpus.name, "complete": True, "row_count": 1000,
                                "expected_rows": 1000, "sha256": audit._hash(corpus)},
            "pairing": {"n_pairs": 500, "selected_source_ids": domains["source_ids_in_pair_order"], "selected_title_count": 499,
                        "duplicate_title_counts": [{"domain": "news", "title": "Title 0", "n_pairs": 2}],
                        "fold_label_domain_counts": [{"domain": d, "fold": f, "label": y, "n": 50}
                                                     for d in ("news", "reviews") for f in range(5) for y in (0, 1)]}}
    preparation = directory / "raid.json"
    _save(preparation, prep)
    config, components = runner._resolve_config({
        "dataset": {"name": "hf-matched", "params": {"path": str(corpus), "sha256": audit._hash(corpus)}},
        "detectors": [{"name": "heuristic", "params": {}},
                      {"name": "perplexity", "params": {"revision": "a" * 40}},
                      {"name": "fast_detect_gpt", "params": {"revision": "a" * 40, "criterion_threshold": 0.0, "precision_audit": True}}],
        "attacks": [{"name": "noise", "params": {"rate": rate}} for rate in (0, .1, .2, .3)],
    })
    config["dataset"]["name"] = "raid-source-paired"
    groups, scores = {}, []
    for d, detector in enumerate(config["detectors"]):
        for a in (None, *range(4)):
            groups[d, a] = []
            for original in metadata:
                row = {k: original[k] for k in ("row_id", "label", "source", "text", "text_sha256")}
                row.update(detector_index=d, detector=detector["name"], attack_index=a, condition="clean" if a is None else "noise",
                           score=.9 if row["label"] else .1, prediction=row["label"], abstained=False)
                if d == 2:
                    z = 1.0 if row["label"] else -1.0
                    row["details"] = {"raw_discrepancy": z, "criterion_threshold": 0.0,
                                      "reference_float32": {"status": "valid", "raw_discrepancy32": z}}
                scores.append(row)
                groups[d, a].append(row)
    rewrites = [{**row, "attack_index": a, "attack": "noise", "clean_text": row["text"], "clean_sha256": row["text_sha256"]}
                for a in range(4) for row in metadata if row["label"]]
    models = runner._model_info(components)
    for model in models:
        model.update(device="cpu", dtype="torch.float32", torch_num_threads=4)
    source = {"status": "completed", "started_at_utc": "2026-11-18T02:00:00Z", "finished_at_utc": "2026-11-18T03:00:00Z",
              "config": config, "models": models, "corpus": runner._corpus_info(list(SavedCorpusDataset(str(corpus), audit._hash(corpus)))),
              "provenance": {"git_commit": "b" * 40, "runner_sha256": audit._hash(runner.__file__), "core_sha256": previous._core_hash(),
                             "versions": {"torch": "fixture", "transformers": "fixture", "datasets": "fixture"}}, "results": []}
    for name, rows in (("score", scores), ("rewrite", rewrites)):
        path = directory / f"raid.{name}s.jsonl"
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
        source[f"{name}_artifact"] = {"schema_version": 1, "path": str(path), "sha256": audit._hash(path), "complete": True,
                                      "row_count": len(rows), "expected_rows": len(rows)}
    def cells(selected):
        output = []
        for d, detector in enumerate(config["detectors"]):
            for a in range(4):
                row = {"detector": detector["name"], "detector_index": d, "attack": "noise", "attack_index": a,
                       "n": 2 * len(selected), "n_pairs": len(selected), "acc_clean": 1., "acc_attacked": 1., "drop": 0.,
                       "fpr_clean": 0., "fpr_attacked": 0., "auc_clean": 1., "auc_attacked": 1., "abstention_clean": 0., "abstention_attacked": 0.}
                row["ci_95"] = {k: [row[k], row[k]] for k in ("acc_clean", "acc_attacked", "drop", "fpr_clean", "fpr_attacked", "abstention_clean", "abstention_attacked")}
                row["transitions"] = audit.transition_analysis(raid._subset(groups[d, None], selected), raid._subset(groups[d, a], selected), detector["name"])
                output.append(row)
        return output
    matrix = cells(pairs)
    source["results"] = [{k: v for k, v in row.items() if k != "transitions"} | {"ci_95": None} for row in matrix]
    p2_path = directory / "p2.json"
    _save(p2_path, {"status": "completed", "gate": {"gate_passed": True}, "config": {"model": config["detectors"][2]["params"]},
                    "calibration": {"criterion_threshold": 0., "reference_float32": {"complete": True, "criterion_threshold": 0.}}})
    p3_path = directory / "p3-gate.json"
    _save(p3_path, {"study": "P3", "status": "completed", "gate": {"gate_passed": True, "n": 4000, "n_pairs": 2000, "n_detectors": 3, "n_attacks": 4, "contrasts": 12}, "finished_at_utc": "2026-11-18T00:00:00Z",
                    "config": config, "source_provenance": source["provenance"]})
    evidence = directory / "authorization.json"
    _save(evidence, {"maintainer_authorized": True, "claim_scope": "quality-limited controls"})
    registration = {"schema_version": 1, "study": "RAID", "status": "frozen", "registered_at_utc": "2026-11-18T01:00:00Z",
                    "p3_reference": {"path": str(p3_path), "sha256": audit._hash(p3_path)},
                    "p2_reference": {"path": str(p2_path), "sha256": audit._hash(p2_path), "criterion_threshold": 0.},
                    "corpus": {"path": str(corpus), "sha256": audit._hash(corpus),
                               "preparation_manifest": {"path": str(preparation), "sha256": audit._hash(preparation)}},
                    "source_provenance": source["provenance"], "analysis_script_sha256": audit._hash(raid.__file__),
                    "analysis": {"n_bootstrap": 1000, "contrast_bootstrap": 20000, "seed": 0, "contrast_family_size": 12,
                                 "strata": {"field": "domain", "pairs_by_domain": {"news": 250, "reviews": 250},
                                            "unit": "source_pair_id", "domain_contrasts": "descriptive_only"}},
                    "authorization": {"route": "quality_limited_controls", "evidence": [{"path": str(evidence), "sha256": audit._hash(evidence)}],
                                      "claim_scope": "No strict-equivalence humanizer claim.", "limitations": ["Residual dependence includes one repeated title."]}}
    temporary = directory / "for-validation.json"
    _save(temporary, source)
    _, _, _, _, pairing = raid.validate_archives(temporary)
    contrasts = []
    for a in range(4):
        for first, second in combinations(range(3), 2):
            contrasts.append({"attack": "noise", "attack_index": a, "detector_a": config["detectors"][first]["name"], "detector_a_index": first,
                              "detector_b": config["detectors"][second]["name"], "detector_b_index": second,
                              "sign": "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy", "contrast": 0.,
                              "pointwise_ci_95": [0., 0.], "familywise_ci_95": [0., 0.], "family_size": 12,
                              "per_contrast_family_confidence": 1 - .05 / 12})
    descriptive = [{k: v for k, v in row.items() if k not in ("pointwise_ci_95", "familywise_ci_95", "family_size", "per_contrast_family_confidence")}
                   | {"scope": "Descriptive domain point estimate only; not an additional confirmatory family or a domain-interaction test."} for row in contrasts]
    analyzed = {"study": "RAID", "status": "completed", "started_at_utc": "2026-11-18T04:00:00Z", "config": config, "models": models,
                "source_provenance": source["provenance"], "corpus": source["corpus"], "pairing": pairing,
                "provenance": {"script_sha256": audit._hash(raid.__file__),
                               "helper_sha256": {name: audit._hash(runner.ROOT / name) for name in
                                                 ("scripts/analyze_p1.py", "scripts/analyze_p3.py", "humanizer_bench/metrics/core.py", "humanizer_bench/_jsonl.py")}},
                "analysis_config": {"n_bootstrap": 1000, "contrast_bootstrap": 20000, "seed": 0, "contrast_family_size": 12,
                                    "bootstrap_unit": "source pair_id; both labels and all detector/condition observations kept together",
                                    "stratification": "independent within-domain replacement draws at original domain size; no fixed cross-domain superblocks",
                                    "drop_metric": "bootstrap_ci_diff(block_accuracy, strata=pair_domains); flatten both members inside metric",
                                    "contrast_metric": "bootstrap_ci_diff(mean per-source-pair correctness loss, strata=pair_domains)",
                                    "domain_contrasts": "descriptive point estimates only; no additional inferential family or domain-interaction claim"},
                "matrix": matrix, "contrasts": contrasts,
                "by_domain": {domain: {"n": 500, "n_pairs": 250, "matrix": cells([p for p in pairs if metadata[p[0]]["domain"] == domain]),
                                       "contrasts_descriptive": descriptive} for domain in ("news", "reviews")},
                "precision_audit": p3.precision_by_condition(source, groups, p2_path),
                "rewrite_diagnostics": p3.rewrite_diagnostics(rewrites, config["attacks"])}
    return config, source, analyzed, registration, metadata, prep


@pytest.fixture
def inputs(tmp_path, cohort):
    config, source, analyzed, registration, _, _ = deepcopy(cohort)
    paths = [tmp_path / name for name in ("registration.json", "raw.json", "analyzed.json")]
    config_path = tmp_path / "config.json"
    registration["config"] = {"path": str(config_path), "sha256": _save(config_path, config)}
    raw_sha = _save(paths[1], source)
    analyzed["source"] = {"path": str(paths[1]), "sha256": raw_sha, "score_artifact": source["score_artifact"], "rewrite_artifact": source["rewrite_artifact"]}
    _save(paths[2], analyzed)
    _save(paths[0], registration)
    return paths


def _run(paths, output):
    return gate.validate(*paths, registration_sha256=audit._hash(paths[0]), experiment_sha256=audit._hash(paths[1]),
                         analysis_sha256=audit._hash(paths[2]), results_dir=output)


def test_full_transfer_grid_passes_without_length_matching_or_dropping_repeated_title(inputs, tmp_path):
    result = json.loads(_run(inputs, tmp_path / "gate").read_text())
    assert result["gate"] == {"gate_passed": True, "n": 1000, "n_pairs": 500, "n_detectors": 3, "n_attacks": 4,
                              "score_rows": 15000, "rewrite_rows": 2000, "contrasts": 12}
    assert result["pairing"]["pairs_by_domain"] == {"news": 250, "reviews": 250}
    assert result["pairing"]["unique_domain_titles"] == 499
    assert "not independently redrawn" in result["interval_verification"]


@pytest.mark.parametrize("mutation,match", [
    (lambda row: row["precision_audit"].update(complete=False), "precision"),
    (lambda row: row["precision_audit"].update(review_required=True), "precision"),
    (lambda row: row["analysis_config"].update(contrast_family_size=15), "family"),
    (lambda row: row["analysis_config"].update(stratification="fixed cross-domain superblocks"), "stratif"),
    (lambda row: row["by_domain"]["news"]["matrix"][0].update(drop=.1), "drop"),
    (lambda row: row["by_domain"]["reviews"]["contrasts_descriptive"][0].update(pointwise_ci_95=[0, 0]), "descriptive"),
    (lambda row: row["contrasts"][0].update(familywise_ci_95=[.1, -.1]), "interval"),
])
def test_completed_analysis_does_not_override_transfer_gate(inputs, tmp_path, mutation, match):
    document = json.loads(inputs[2].read_text())
    mutation(document)
    _save(inputs[2], document)
    with pytest.raises(ValueError, match=match):
        _run(inputs, tmp_path / "gate")
    failed = json.loads(next((tmp_path / "gate").glob("*.json")).read_text())
    assert failed["status"] == "failed" and failed["gate"]["gate_passed"] is False


def test_p3_must_pass_before_transfer_inference(inputs, tmp_path):
    registration = json.loads(inputs[0].read_text())
    old = Path(registration["p3_reference"]["path"])
    parent = json.loads(old.read_text())
    parent["finished_at_utc"] = "2026-11-18T02:00:01Z"
    changed = tmp_path / "late-p3-gate.json"
    registration["p3_reference"] = {"path": str(changed), "sha256": _save(changed, parent)}
    _save(inputs[0], registration)
    with pytest.raises(ValueError, match="P3.*before"):
        _run(inputs, tmp_path / "gate")


@pytest.mark.parametrize("field,value", [("source_id", "not-a-uuid"), ("fold", 6), ("title", "Wrong source title")])
def test_source_metadata_is_checked_against_frozen_preparation(cohort, field, value):
    _, _, analyzed, _, metadata, prep = deepcopy(cohort)
    metadata[0][field] = value
    with pytest.raises(ValueError):
        gate._source_metadata(metadata, prep, analyzed["pairing"])


def test_input_hash_failure_has_an_archived_decision(inputs, tmp_path):
    with pytest.raises(ValueError, match="analysis.*hash"):
        gate.validate(*inputs, registration_sha256=audit._hash(inputs[0]), experiment_sha256=audit._hash(inputs[1]),
                      analysis_sha256="0" * 64, results_dir=tmp_path / "gate")
    result = json.loads(next((tmp_path / "gate").glob("*.json")).read_text())
    assert result["error"]["type"] == "ValueError"


def test_incomplete_analysis_helper_provenance_is_not_accepted(inputs, tmp_path):
    document = json.loads(inputs[2].read_text())
    document["provenance"]["helper_sha256"] = {}
    _save(inputs[2], document)
    with pytest.raises(ValueError, match="helper"):
        _run(inputs, tmp_path / "gate")


def test_missing_runtime_versions_cannot_be_frozen_away(inputs, tmp_path):
    registration, source, analyzed = [json.loads(path.read_text()) for path in inputs]
    source["provenance"]["versions"] = {}
    registration["source_provenance"] = source["provenance"]
    analyzed["source_provenance"] = source["provenance"]
    analyzed["source"]["sha256"] = _save(inputs[1], source)
    _save(inputs[0], registration)
    _save(inputs[2], analyzed)
    with pytest.raises(ValueError, match="version"):
        _run(inputs, tmp_path / "gate")


def test_fresh_hash_does_not_hide_changed_human_score(inputs, tmp_path):
    source, analyzed = [json.loads(path.read_text()) for path in inputs[1:]]
    rows = list(iter_jsonl(Path(source["score_artifact"]["path"]).read_bytes()))
    next(row for row in rows if row["label"] == 0 and row["detector_index"] == 0 and row["attack_index"] == 0)["score"] = .2
    archive = tmp_path / "changed-human.scores.jsonl"
    archive.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))
    source["score_artifact"].update(path=str(archive), sha256=audit._hash(archive))
    analyzed["source"].update(sha256=_save(inputs[1], source), score_artifact=source["score_artifact"])
    _save(inputs[2], analyzed)
    with pytest.raises(ValueError, match="human score invariance"):
        _run(inputs, tmp_path / "gate")
