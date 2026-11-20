"""The experiment entry point must preserve evidence, including failures."""

import hashlib
import json
import os
from functools import wraps
from types import SimpleNamespace

import pytest

from humanizer_bench.datasets import Example
from humanizer_bench.metrics import abstention_rate, accuracy, false_positive_rate, roc_auc
from scripts import run_experiment as experiment
from humanizer_bench.datasets.saved import SavedCorpusDataset
from humanizer_bench.detectors.base import BaseDetector


@pytest.fixture
def config():
    return {
        "dataset": {"name": "hf-mixed", "params": {"limit": 2}},
        "detectors": [{"name": "heuristic", "params": {}}],
        "attacks": [{"name": "sentence_merge", "params": {}}],
        "seed": 37,
        "threshold": 0.5,
        "with_ci": True,
        "n_bootstrap": 40,
        "ci_seed": 37,
    }


@pytest.fixture
def examples():
    return [
        Example("The dog runs fast. The cat runs fast.", 1, "ai-corpus"),
        Example("Birds fly over trees. Fish swim under boats.", 1, "ai-corpus"),
        Example("Hello there. My family spends many long evenings by the river.", 0, "human-corpus"),
        Example("This human example has just one sentence.", 0, "human-corpus"),
    ]


def test_python_api_accepts_local_components_and_keeps_their_evidence(tmp_path, examples):
    class ExternalDetector(BaseDetector):
        name = "external_detector"

        def score(self, text):
            return 0.7

        def model_metadata(self):
            return {"model_id": "fixture/classifier", "revision": "fixed"}

    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text("".join(json.dumps({"row_id": i, "text": ex.text, "label": ex.label,
                                        "source": ex.source,
                                        "text_sha256": hashlib.sha256(ex.text.encode()).hexdigest()}) + "\n"
                              for i, ex in enumerate(examples)))
    config = {"dataset": {"name": "task-corpus", "params": {"path": str(corpus), "sha256": hashlib.sha256(corpus.read_bytes()).hexdigest()}},
              "detectors": [{"name": "external-detector", "params": {}}],
              "attacks": [{"name": "sentence_merge", "params": {}}]}
    study = {"generator": {"model_id": "fixture/generator", "revision": "fixed"}}
    path = experiment.run_experiment(config, results_dir=tmp_path / "run",
                                    component_factories={"dataset": {"task-corpus": SavedCorpusDataset},
                                                         "detectors": {"external-detector": ExternalDetector}},
                                    study_metadata=study)
    record = json.loads(path.read_text())
    assert record["status"] == "completed"
    assert record["study"] == study
    assert "RAID" not in record["protocol"]["scope"]
    assert any(model.get("model_id") == "fixture/classifier" for model in record["models"])
    assert record["component_factory_sources"]["detectors"]["external-detector"]["source_sha256"]
    with pytest.raises(KeyError):
        experiment._resolve_config(config)  # injection must not mutate a global registry


def test_experiment_records_effective_config_and_actual_corpus(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    output = experiment.run_experiment(config, results_dir=tmp_path)
    record = json.loads(output.read_text())

    assert record["status"] == "completed"
    assert record["config"]["attacks"][0]["params"] == {"rate": 1.0, "seed": 37}
    assert record["config"]["dataset"]["params"]["human_dataset"] == "fancyzhx/ag_news"
    assert record["corpus"]["n"] == len(examples)
    assert record["corpus"]["counts_by_label"] == {"0": 2, "1": 2}
    assert record["corpus"]["counts_by_source"] == {"ai-corpus": 2, "human-corpus": 2}
    assert len(record["corpus"]["sha256"]) == 64
    assert set(record["provenance"]["versions"]) >= {"torch", "transformers", "datasets"}
    assert record["provenance"]["git_commit"]
    assert record["wall_seconds"] >= 0
    assert record["started_at_utc"].endswith("Z")

    result = record["results"][0]
    # Merging two sentences removes the heuristic's signal; human rows stay intact.
    assert result["abstention_attacked"] > result["abstention_clean"]
    assert result["fpr_attacked"] == result["fpr_clean"]
    assert result["drop"] > 0
    assert result["ci_95"]["drop"][0] <= result["drop"] <= result["ci_95"]["drop"][1]

    second = json.loads(
        experiment.run_experiment(config, results_dir=tmp_path / "repeat").read_text()
    )
    assert second["results"] == record["results"]
    assert second["corpus"] == record["corpus"]


def test_short_corpus_is_a_recorded_failure(tmp_path, monkeypatch, config, examples):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples[:-1])
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    with pytest.raises(ValueError, match="per class"):
        experiment.run_experiment(config, results_dir=tmp_path)
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert record["status"] == "failed"
    assert record["corpus"]["n"] == len(examples) - 1
    assert record["error"]["type"] == "ValueError"
    assert record["error"]["traceback"]
    assert record["results"] == []


def test_detector_failure_retains_provenance(tmp_path, monkeypatch, config, examples):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)

    def fail(*args, **kwargs):
        raise RuntimeError("detector could not load")

    monkeypatch.setattr(experiment, "run_matrix", fail)
    with pytest.raises(RuntimeError, match="detector could not load"):
        experiment.run_experiment(config, results_dir=tmp_path)
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert record["status"] == "failed"
    assert record["config"]["seed"] == config["seed"]
    assert record["corpus"]["n"] == len(examples)
    assert record["error"]["type"] == "RuntimeError"
    assert record["provenance"]["git_commit"]


def test_saved_scores_reconstruct_results_with_duplicate_components(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    config["detectors"] *= 2
    config["attacks"] = [
        {"name": "sentence_merge", "params": {"rate": 1.0}},
        {"name": "sentence_merge", "params": {"rate": 0.0}},
    ]
    output = experiment.run_experiment(config, results_dir=tmp_path)
    summary = json.loads(output.read_text())
    artifact = summary["score_artifact"]
    path = output.parent / artifact["path"]
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert artifact["complete"]
    assert artifact["row_count"] == artifact["expected_rows"] == len(rows)
    assert len(rows) == len(examples) * 2 * 3
    assert artifact["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    rewrite_manifest = summary["rewrite_artifact"]
    rewrite_path = output.parent / rewrite_manifest["path"]
    rewrites = [json.loads(line) for line in rewrite_path.read_text().splitlines()]
    assert rewrite_manifest["complete"]
    assert rewrite_manifest["row_count"] == rewrite_manifest["expected_rows"] == len(rewrites)
    assert len(rewrites) == sum(e.label == 1 for e in examples) * len(config["attacks"])
    assert rewrite_manifest["sha256"] == hashlib.sha256(rewrite_path.read_bytes()).hexdigest()
    by_rewrite = {(r["attack_index"], r["row_id"]): r for r in rewrites}
    assert len(by_rewrite) == len(rewrites)
    for rewrite in rewrites:
        example = examples[rewrite["row_id"]]
        assert rewrite["label"] == example.label == 1
        assert rewrite["source"] == example.source
        assert rewrite["clean_text"] == example.text
        assert rewrite["clean_sha256"] == hashlib.sha256(example.text.encode()).hexdigest()
        assert rewrite["text_sha256"] == hashlib.sha256(rewrite["text"].encode()).hexdigest()
    keys = {(r["detector_index"], r["attack_index"], r["row_id"]) for r in rows}
    assert len(keys) == len(rows)
    for row in rows:
        assert row["label"] == examples[row["row_id"]].label
        assert row["source"] == examples[row["row_id"]].source
        assert row["text_sha256"] == hashlib.sha256(row["text"].encode()).hexdigest()
        assert row["prediction"] == int(row["score"] > config["threshold"])
        assert row["abstained"] == (row["score"] == 0.5)
        if row["attack_index"] is None or row["label"] == 0:
            assert row["text"] == examples[row["row_id"]].text
        else:
            rewrite = by_rewrite[row["attack_index"], row["row_id"]]
            assert row["text"] == rewrite["text"]
            assert row["text_sha256"] == rewrite["text_sha256"]
    for index, result in enumerate(summary["results"]):
        detector_index, attack_index = divmod(index, len(config["attacks"]))
        clean = [r for r in rows if r["detector_index"] == detector_index and r["attack_index"] is None]
        attacked = [r for r in rows if r["detector_index"] == detector_index and r["attack_index"] == attack_index]
        assert [r["row_id"] for r in clean] == [r["row_id"] for r in attacked] == list(range(len(examples)))
        labels = [r["label"] for r in clean]
        assert result["acc_clean"] == accuracy(labels, [r["prediction"] for r in clean])
        assert result["acc_attacked"] == accuracy(labels, [r["prediction"] for r in attacked])
        assert result["fpr_clean"] == false_positive_rate(labels, [r["prediction"] for r in clean])
        assert result["fpr_attacked"] == false_positive_rate(labels, [r["prediction"] for r in attacked])
        assert result["auc_clean"] == roc_auc(labels, [r["score"] for r in clean])
        assert result["abstention_clean"] == abstention_rate([r["score"] for r in clean])
        assert result["abstention_attacked"] == abstention_rate([r["score"] for r in attacked])


def test_scores_are_streamed_and_partial_failure_is_preserved(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    score = experiment.HeuristicDetector.score
    calls = 0

    def fail_after_one(self, text):
        nonlocal calls
        calls += 1
        if calls == 2:
            # The first valid score must be readable before the run finishes.
            saved = next(tmp_path.glob("*.scores.jsonl")).read_text().splitlines()
            assert len(saved) == 1
            assert json.loads(saved[0])["row_id"] == 0
            raise RuntimeError("interrupted scoring")
        return score(self, text)

    monkeypatch.setattr(experiment.HeuristicDetector, "score", fail_after_one)
    with pytest.raises(RuntimeError, match="interrupted scoring"):
        experiment.run_experiment(config, results_dir=tmp_path)
    summary = json.loads(next(tmp_path.glob("*.json")).read_text())
    artifact = summary["score_artifact"]
    assert summary["status"] == "failed"
    assert artifact["row_count"] == 1 < artifact["expected_rows"]
    assert not artifact["complete"]
    assert len((tmp_path / artifact["path"]).read_text().splitlines()) == 1
    # Attack generation completed before the detector failed, so it is reusable.
    assert summary["rewrite_artifact"]["complete"]


@pytest.mark.parametrize("invalid_score", [float("nan"), float("inf"), -0.01, 1.01])
def test_invalid_scores_fail_without_contaminating_saved_rows(
    tmp_path, monkeypatch, config, examples, invalid_score
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    monkeypatch.setattr(experiment.HeuristicDetector, "score", lambda *args: invalid_score)
    with pytest.raises(ValueError, match="finite.*\\[0, 1\\]"):
        experiment.run_experiment(config, results_dir=tmp_path)
    summary = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert summary["status"] == "failed"
    assert summary["score_artifact"]["row_count"] == 0
    assert not summary["score_artifact"]["complete"]


def test_attack_failure_preserves_completed_rewrites_before_any_scoring(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    transform = experiment.SentenceMergeAttack.transform
    calls = 0

    def fail_after_one(self, text):
        nonlocal calls
        calls += 1
        if calls == 2:
            saved = next(tmp_path.glob("*.rewrites.jsonl")).read_text().splitlines()
            assert len(saved) == 1
            assert json.loads(saved[0])["clean_text"] == examples[0].text
            raise RuntimeError("interrupted translation")
        return transform(self, text)

    monkeypatch.setattr(experiment.SentenceMergeAttack, "transform", fail_after_one)
    with pytest.raises(RuntimeError, match="interrupted translation"):
        experiment.run_experiment(config, results_dir=tmp_path)
    summary = json.loads(next(tmp_path.glob("*.json")).read_text())
    artifact = summary["rewrite_artifact"]
    assert summary["status"] == "failed"
    assert artifact["row_count"] == 1 < artifact["expected_rows"]
    assert not artifact["complete"]
    assert summary["score_artifact"]["row_count"] == 0
    path = tmp_path / artifact["path"]
    assert artifact["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def saved_corpus(tmp_path, examples):
    rows = [{
        "row_id": i, "label": example.label, "source": example.source,
        "text": example.text, "text_sha256": hashlib.sha256(example.text.encode()).hexdigest(),
        "candidate_row_id": i + 10, "pair_id": i % 2,
        "word_count": len(example.text.split()), "char_count": len(example.text), "fold": i % 2,
    } for i, example in enumerate(examples)]
    path = tmp_path / "matched.corpus.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return path, rows


def test_saved_corpus_verifies_hash_and_is_repeatable(saved_corpus, examples):
    from humanizer_bench.datasets import SavedCorpusDataset

    path, _ = saved_corpus
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    dataset = SavedCorpusDataset(str(path), digest)
    assert list(dataset) == list(dataset) == examples
    path.write_text(path.read_text().replace("The dog", "The fox"))
    # A materialized dataset is repeatable; a fresh load must verify its input.
    assert list(dataset) == examples
    with pytest.raises(ValueError, match="hash"):
        list(SavedCorpusDataset(str(path), digest))


@pytest.mark.parametrize("changed", [
    {"row_id": 8}, {"label": 2}, {"label": True},
    {"text": "   "}, {"text_sha256": "0" * 64},
])
def test_saved_corpus_rejects_invalid_rows(saved_corpus, changed):
    from humanizer_bench.datasets import SavedCorpusDataset

    path, rows = saved_corpus
    rows[0].update(changed)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        list(SavedCorpusDataset(str(path), digest))


def test_runner_uses_saved_corpus_without_hub_and_records_input(
    tmp_path, monkeypatch, config, examples, saved_corpus
):
    path, _ = saved_corpus
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    relative = os.path.relpath(path, experiment.ROOT)
    config["dataset"] = {"name": "hf-matched", "params": {"path": relative, "sha256": digest}}
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    output = experiment.run_experiment(config, results_dir=tmp_path / "results")
    record = json.loads(output.read_text())
    assert record["status"] == "completed"
    params = record["config"]["dataset"]["params"]
    assert params == {"path": str(path.resolve()), "sha256": digest}
    assert record["corpus"]["input_artifact"] == params
    assert record["corpus"]["n"] == len(examples)
    assert "archive" in record["protocol"]["sampling"]
    assert "P0" not in record["protocol"]["scope"]
    rows = [json.loads(line) for line in (output.parent / record["score_artifact"]["path"]).read_text().splitlines()]
    clean = [r for r in rows if r["attack_index"] is None]
    assert [r["source"] for r in clean] == [example.source for example in examples]
    assert [r["text"] for r in clean] == [example.text for example in examples]


def test_raid_alias_preserves_scientific_name_source_pairs_and_replay(tmp_path, monkeypatch):
    from uuid import UUID
    from scripts import analyze_raid

    metadata = []
    for pair in range(500):
        domain = "news" if pair < 250 else "reviews"
        human_id, ai_id = str(UUID(int=2 * pair + 1)), str(UUID(int=2 * pair + 2))
        for label in (0, 1):
            text = f"Human source passage {pair}." if label == 0 else f"Machine generated source passage {pair}."
            raid_id = human_id if label == 0 else ai_id
            metadata.append({"row_id": len(metadata), "label": label, "text": text,
                             "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                             "pair_id": f"raid:{domain}:{human_id}", "domain": domain,
                             "source": f"liamdugan/raid:{domain}:{'human' if label == 0 else 'gpt3'}",
                             "source_id": human_id, "human_source_id": human_id, "ai_generation_id": ai_id,
                             "raid_id": raid_id, "adv_source_id": raid_id, "title": f"Source {pair}",
                             "model": "human" if label == 0 else "gpt3", "attack": "none", "fold": pair % 5,
                             "decoding": "" if label == 0 else "sampling", "repetition_penalty": "" if label == 0 else "no"})
    corpus = tmp_path / "raid-source.corpus.jsonl"
    corpus.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in metadata))
    digest = hashlib.sha256(corpus.read_bytes()).hexdigest()
    (tmp_path / "raid-source.json").write_text(json.dumps({"status": "completed", "config": {"pairs_per_domain": 250},
                                                         "corpus_artifact": {"sha256": digest}}))
    config = {
        "dataset": {"name": "raid-source-paired", "params": {"path": os.path.relpath(corpus, experiment.ROOT), "sha256": digest}},
        "detectors": [{"name": name, "params": {}} for name in ("heuristic", "perplexity", "fast_detect_gpt")],
        "attacks": [{"name": "noise", "params": {"rate": 0}} for _ in range(4)],
        "with_ci": False,
    }
    monkeypatch.setattr(experiment, "load_hf_dataset", lambda **kwargs: pytest.fail("saved RAID attempted Hub loading"))
    # The adapter integration uses the real archival pipeline; model scoring is
    # a finite neutral stub so this property test never loads a model.
    monkeypatch.setattr(experiment.PerplexityDetector, "score", lambda self, text: .5)
    monkeypatch.setattr(experiment.FastDetectGPTDetector, "score", lambda self, text: .5)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    output = experiment.run_experiment(config, results_dir=tmp_path / "results")
    record, groups, pairs, rewrites, pairing = analyze_raid.validate_archives(output)
    assert output.name.startswith("raid-source-paired_")
    assert record["config"]["dataset"] == {"name": "raid-source-paired", "params": {"path": str(corpus.resolve()), "sha256": digest}}
    assert record["corpus"]["input_artifact"] == record["config"]["dataset"]["params"]
    assert "source-paired" in record["protocol"]["sampling"] and "saved row_id order" in record["protocol"]["sampling"]
    assert "P1" not in record["protocol"]["scope"] and "without length matching or semantic equivalence" in record["protocol"]["scope"]
    assert pairing["n_pairs"] == len(pairs) == 500 and pairing["pairs_by_domain"] == {"news": 250, "reviews": 250}
    assert len(groups) == 3 * 5 and len(rewrites) == 500 * 4
    assert [(r["text"], r["source"]) for r in groups[0, None]] == [(r["text"], r["source"]) for r in metadata]


def test_detector_details_are_archived_immediately_per_score(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    original = experiment.HeuristicDetector.score

    def with_details(self, text):
        self.last_details = {"raw_discrepancy": float(len(text)), "scored_tokens": len(text.split())}
        return original(self, text)

    monkeypatch.setattr(experiment.HeuristicDetector, "score", with_details)
    output = experiment.run_experiment(config, results_dir=tmp_path)
    summary = json.loads(output.read_text())
    rows = [json.loads(line) for line in (output.parent / summary["score_artifact"]["path"]).read_text().splitlines()]
    for row in rows:
        assert row["details"]["raw_discrepancy"] == len(row["text"])
        assert row["details"]["scored_tokens"] == len(row["text"].split())


def test_fast_detect_gpt_factory_and_model_provenance(config):
    config["detectors"] = [{"name": "fast_detect_gpt", "params": {"criterion_threshold": 1.25}}]
    resolved, components = experiment._resolve_config(config)
    detector = components["detectors"][0]
    assert detector.name == "fast_detect_gpt"
    params = resolved["detectors"][0]["params"]
    assert params["model_name"] == "distilbert/distilgpt2"
    assert params["revision"] == "2290a62682d06624634c1f46a6ad5be0f47f38aa"
    assert params["max_length"] == 512
    assert params["criterion_threshold"] == 1.25
    detector._model = SimpleNamespace(device="cpu", dtype="torch.float32", config=SimpleNamespace(_commit_hash=params["revision"]))
    detector._torch = SimpleNamespace(get_num_threads=lambda: 4)
    metadata = experiment._model_info(components)[0]
    assert metadata["model_id"] == params["model_name"]
    assert metadata["revision"] == params["revision"]
    assert metadata["max_input_tokens"] == params["max_length"]
    assert metadata["criterion_threshold"] == params["criterion_threshold"]
    assert metadata["dtype"] == "torch.float32"
    assert metadata["precision_audit"] is False
    assert "uncalibrated" in metadata["score_mapping"]


def test_synonym_factory_resolves_resource_from_repository(config, tmp_path):
    config["attacks"] = [{"name": "synonym", "params": {
        "wordnet_path": os.path.relpath(tmp_path / "wordnet.zip", experiment.ROOT),
        "wordnet_sha256": "a" * 64,
    }}]
    resolved, components = experiment._resolve_config(config)
    assert components["attacks"][0].name == "synonym"
    assert resolved["attacks"][0]["params"]["wordnet_path"] == str((tmp_path / "wordnet.zip").resolve())


def test_attack_details_are_saved_with_completed_rewrites(tmp_path, monkeypatch, config, examples):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    original = experiment.SentenceMergeAttack.transform

    def transform(self, text):
        self.last_details = {"input_length": len(text), "quality_audit": "available"}
        return original(self, text)

    monkeypatch.setattr(experiment.SentenceMergeAttack, "transform", transform)
    summary = json.loads(experiment.run_experiment(config, results_dir=tmp_path).read_text())
    rows = [json.loads(line) for line in (tmp_path / summary["rewrite_artifact"]["path"]).read_text().splitlines()]
    assert all(row["details"]["input_length"] == len(row["clean_text"]) for row in rows)


def test_complete_rewrites_from_failed_scoring_run_can_be_reused(
    tmp_path, monkeypatch, config, examples
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    original_score = experiment.HeuristicDetector.score

    def fail(*args):
        raise RuntimeError("model unavailable")

    monkeypatch.setattr(experiment.HeuristicDetector, "score", fail)
    with pytest.raises(RuntimeError, match="model unavailable"):
        experiment.run_experiment(config, results_dir=tmp_path / "source")
    source = next((tmp_path / "source").glob("*.json"))
    old = json.loads(source.read_text())
    assert old["status"] == "failed" and old["rewrite_artifact"]["complete"]
    old["models"] = [{"component": "original_attack_model", "revision": "immutable-original"}]
    source.write_text(json.dumps(old))
    monkeypatch.setattr(experiment.HeuristicDetector, "score", original_score)
    monkeypatch.setattr(experiment.SentenceMergeAttack, "transform", lambda *args: pytest.fail("cached attack was recomputed"))
    config["threshold"] = 0.6
    config["detectors"] *= 2
    config["reuse_rewrites_from"] = {"path": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    output = experiment.run_experiment(config, results_dir=tmp_path / "replay")
    replay = json.loads(output.read_text())
    assert replay["status"] == "completed"
    assert replay["rewrite_artifact"]["complete"]
    assert replay["rewrite_reuse"]["source_models"] == old["models"]
    assert replay["rewrite_reuse"]["source_summary"]["sha256"] == config["reuse_rewrites_from"]["sha256"]
    assert (output.parent / replay["rewrite_artifact"]["path"]).read_bytes() == (source.parent / old["rewrite_artifact"]["path"]).read_bytes()


@pytest.mark.parametrize("problem", ["summary_hash", "rewrite_hash", "parameters", "corpus", "identity", "duplicate", "incomplete"])
def test_rewrite_reuse_rejects_mismatches_before_transform(
    tmp_path, monkeypatch, config, examples, problem
):
    loader = wraps(experiment.load_hf_dataset)(lambda **kwargs: examples)
    monkeypatch.setattr(experiment, "load_hf_dataset", loader)
    source = experiment.run_experiment(config, results_dir=tmp_path / "source")
    old = json.loads(source.read_text())
    archive = source.parent / old["rewrite_artifact"]["path"]
    if problem == "rewrite_hash":
        archive.write_text(archive.read_text() + " ")
    if problem in {"identity", "duplicate"}:
        rows = [json.loads(line) for line in archive.read_text().splitlines()]
        if problem == "identity":
            rows[0]["label"] = 0
        else:
            rows[1] = rows[0]
        archive.write_text("".join(json.dumps(row) + "\n" for row in rows))
        old["rewrite_artifact"]["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    if problem == "incomplete":
        old["rewrite_artifact"]["complete"] = False
    source.write_text(json.dumps(old))
    config["reuse_rewrites_from"] = {"path": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    if problem == "summary_hash":
        config["reuse_rewrites_from"]["sha256"] = "0" * 64
    elif problem == "parameters":
        config["attacks"] = [{"name": "sentence_merge", "params": {"rate": 0.0}}]
    elif problem == "corpus":
        changed = [*examples[:-1], Example("Changed human text for cache validation.", 0, "human-corpus")]
        monkeypatch.setattr(experiment, "load_hf_dataset", wraps(experiment.load_hf_dataset)(lambda **kwargs: changed))
    monkeypatch.setattr(experiment.SentenceMergeAttack, "transform", lambda *args: pytest.fail("invalid cache reached an attack"))
    with pytest.raises(ValueError, match="[Cc]ache"):
        experiment.run_experiment(config, results_dir=tmp_path / "replay")
    failed = json.loads(next((tmp_path / "replay").glob("*.json")).read_text())
    assert failed["status"] == "failed"
    assert failed["rewrite_artifact"]["row_count"] == 0


def test_translation_metadata_preserves_requested_pins_and_effective_options():
    attack = experiment.BackTranslationAttack(forward_revision="a" * 40, backward_revision="b" * 40, strict_limits=True)
    model = SimpleNamespace(
        config=SimpleNamespace(_commit_hash=None), device="cpu", dtype="torch.float32",
        generation_config=SimpleNamespace(to_dict=lambda: {"num_beams": 4, "max_length": 512, "eos_token_id": 0}),
    )
    attack._forward = attack._backward = (None, model)
    metadata = experiment._model_info({"attacks": [attack]})
    assert [r["revision"] for r in metadata] == ["a" * 40, "b" * 40]
    for row in metadata:
        assert row["loaded_in_current_run"]
        assert row["strict_limits"]
        assert row["effective_generation_config"]["num_beams"] == 1
        assert row["effective_generation_config"]["max_length"] == attack.max_length
        assert row["effective_generation_config"]["eos_token_id"] == 0
        assert row["effective_generation_config"]["do_sample"] is False
    attack._forward = attack._backward = None
    unloaded = experiment._model_info({"attacks": [attack]})
    assert all(not row["loaded_in_current_run"] for row in unloaded)
    assert all(row["effective_generation_config"] is None for row in unloaded)


def test_failed_attack_partial_diagnostics_survive_in_summary(tmp_path, monkeypatch, config, examples):
    monkeypatch.setattr(experiment, "load_hf_dataset", wraps(experiment.load_hf_dataset)(lambda **kwargs: examples))

    def fail(self, text):
        self.last_details = {"status": "failed", "partial_output_text": "Completed first sentence."}
        raise RuntimeError("failed translation tail")

    monkeypatch.setattr(experiment.SentenceMergeAttack, "transform", fail)
    with pytest.raises(RuntimeError, match="translation tail"):
        experiment.run_experiment(config, results_dir=tmp_path)
    record = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert record["error"]["attack_failures"][0]["details"]["partial_output_text"]
    assert record["rewrite_artifact"]["row_count"] == 0


def test_perplexity_metadata_retains_requested_revision_without_config_hash():
    detector = experiment.PerplexityDetector(revision="a" * 40)
    detector._model = SimpleNamespace(config=SimpleNamespace(_commit_hash=None), device="cpu", dtype="torch.float32")
    detector._torch = SimpleNamespace(get_num_threads=lambda: 4)
    metadata = experiment._model_info({"detectors": [detector]})[0]
    assert metadata["revision"] == metadata["requested_revision"] == "a" * 40
    assert metadata["resolved_revision"] is None


def test_translation_metadata_uses_explicit_model_ids_and_beams():
    attack = experiment.BackTranslationAttack(
        forward_model_name="publisher/forward-model", backward_model_name="publisher/backward-model",
        forward_revision="forward-pin", backward_revision="backward-pin", num_beams=4,
    )
    model = SimpleNamespace(
        config=SimpleNamespace(_commit_hash=None), device="cpu", dtype="torch.float32",
        generation_config=SimpleNamespace(to_dict=lambda: {"num_beams": 8, "max_length": 512}),
    )
    attack._forward = attack._backward = (None, model)
    rows = experiment._model_info({"attacks": [attack]})
    assert [r["model_id"] for r in rows] == ["publisher/forward-model", "publisher/backward-model"]
    assert [r["revision"] for r in rows] == ["forward-pin", "backward-pin"]
    for row in rows:
        assert row["generation_overrides"]["num_beams"] == 4
        assert row["effective_generation_config"]["num_beams"] == 4
        assert row["effective_generation_config"]["do_sample"] is False
        assert row["requested_model_dtype"] is None


def test_contextual_synonym_factory_paths_and_model_resources(config, tmp_path):
    config["attacks"] = [{"name": "contextual_synonym", "params": {
        "tagger_path": os.path.relpath(tmp_path / "tagger", experiment.ROOT), "tagger_sha256": "a" * 64,
        "wordnet_path": os.path.relpath(tmp_path / "wordnet.zip", experiment.ROOT), "wordnet_sha256": "b" * 64,
    }}]
    resolved, components = experiment._resolve_config(config)
    attack = components["attacks"][0]
    params = resolved["attacks"][0]["params"]
    assert params["tagger_path"] == str((tmp_path / "tagger").resolve())
    assert params["wordnet_path"] == str((tmp_path / "wordnet.zip").resolve())
    metadata = experiment._model_info(components)[0]
    assert metadata["model_id"] == "distilbert/distilroberta-base"
    assert metadata["revision"] == "fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b"
    assert metadata["resources"]["tagger_sha256"] == "a" * 64
    assert metadata["resources"]["wordnet_sha256"] == "b" * 64
    assert not metadata["loaded_in_current_run"]


def test_paraphrase_factory_preserves_explicit_model_prefix_and_generation(config):
    config["attacks"] = [{"name": "paraphrase", "params": {
        "model_name": "fixture/dedicated-paraphraser", "revision": "frozen-trial-revision",
        "input_prefix": "paraphrase: ", "num_beams": 5,
    }}]
    resolved, components = experiment._resolve_config(config)
    params = resolved["attacks"][0]["params"]
    assert params["num_beams"] == 5 and params["max_new_tokens"] == 512
    assert params["input_prefix"] == "paraphrase: "
    attack = components["attacks"][0]
    assert attack.name == "paraphrase"
    metadata = experiment._model_info(components)[0]
    assert metadata["model_id"] == params["model_name"]
    assert metadata["revision"] == params["revision"]
    assert metadata["input_prefix"] == params["input_prefix"]
    assert metadata["generation_overrides"]["num_beams"] == 5
    assert metadata["generation_overrides"]["num_return_sequences"] == 1
    assert metadata["requested_model_dtype"] == "float32"
    assert not metadata["loaded_in_current_run"]


def test_instruct_paraphrase_factory_metadata_and_runtime_versions(config):
    config["attacks"] = [{"name": "instruct_paraphrase", "params": {
        "model_name": "fixture/qwen-4bit", "revision": "immutable-mlx-revision",
        "system_prompt": "Preserve all facts and return only the rewritten passage.",
        "user_prefix": "Rewrite:\n",
    }}]
    resolved, components = experiment._resolve_config(config)
    params = resolved["attacks"][0]["params"]
    assert params["max_input_tokens"] == 4096 and params["max_new_tokens"] == 512
    metadata = experiment._model_info(components)[0]
    assert metadata["component"] == "instruct_paraphrase"
    assert metadata["model_id"] == params["model_name"] and metadata["revision"] == params["revision"]
    assert metadata["system_prompt"] == params["system_prompt"] and metadata["user_prefix"] == params["user_prefix"]
    assert metadata["generation_settings"]["temperature"] == 0.0
    assert metadata["generation_settings"]["seed"] == 0
    assert metadata["chat_template_options"]["enable_thinking"] is False
    assert not metadata["loaded_in_current_run"]
    assert {"mlx", "mlx-lm", "mlx-metal"} <= set(experiment._provenance()["versions"])
