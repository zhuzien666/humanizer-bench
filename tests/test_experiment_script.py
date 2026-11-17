"""The experiment entry point must preserve evidence, including failures."""

import json
from functools import wraps

import pytest

from humanizer_bench.datasets import Example
from scripts import run_experiment as experiment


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
