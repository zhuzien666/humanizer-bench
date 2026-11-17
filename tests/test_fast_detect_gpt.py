"""Independent checks of the analytic conditional-discrepancy statistic."""

import ast
import itertools
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from humanizer_bench.detectors.fast_detect_gpt import (
    FastDetectGPTDetector, analytic_self_discrepancy, _score_from_discrepancy,
)


@pytest.fixture
def torch():
    return pytest.importorskip("torch")


def test_missing_signal_is_neutral_without_loading_model(monkeypatch):
    detector = FastDetectGPTDetector()

    def fail():
        raise AssertionError("short input must not load a model")

    monkeypatch.setattr(detector, "_load", fail)
    assert detector.score("Only two.") == 0.5
    assert detector.last_details["raw_discrepancy"] is None
    assert detector.last_details["abstention_reason"] == "too_few_words"


@pytest.mark.parametrize("margin", [-1000.0, -1.0, -1e-300, 0.0, 1e-300, 1.0, 1000.0])
def test_valid_criterion_never_becomes_operational_abstention(margin):
    score = _score_from_discrepancy(margin, 0.0)
    assert math.isfinite(score) and 0 <= score <= 1
    assert score != 0.5
    assert (score > 0.5) == (margin > 0)


@pytest.mark.models
def test_conditional_moments_equal_exhaustive_tiny_vocabulary(torch):
    probabilities = [[0.2, 0.8], [0.7, 0.3], [0.4, 0.6]]
    logits = torch.tensor(probabilities, dtype=torch.float64).log().unsqueeze(0)
    labels = torch.tensor([[1, 0, 1]])
    measured = analytic_self_discrepancy(logits, labels)
    outcomes = []
    for tokens in itertools.product(range(2), repeat=len(probabilities)):
        probability = math.prod(probabilities[i][token] for i, token in enumerate(tokens))
        log_likelihood = sum(math.log(probabilities[i][token]) for i, token in enumerate(tokens))
        outcomes.append((probability, log_likelihood))
    mean = sum(p * value for p, value in outcomes)
    variance = sum(p * (value - mean) ** 2 for p, value in outcomes)
    observed = math.log(0.8) + math.log(0.7) + math.log(0.6)
    assert measured["scored_tokens"] == len(probabilities)
    assert measured["observed_log_likelihood"] == pytest.approx(observed, abs=1e-12)
    assert measured["conditional_mean"] == pytest.approx(mean, abs=1e-12)
    assert measured["conditional_variance"] == pytest.approx(variance, abs=1e-12)
    assert measured["raw_discrepancy"] == pytest.approx((observed - mean) / math.sqrt(variance), abs=1e-12)


@pytest.mark.models
def test_matches_pinned_author_function_and_ignores_logit_offsets(torch):
    reference_path = Path(__file__).resolve().parents[1] / "references/fast_detect_gpt/paper_era_author_repository/scripts/fast_detect_gpt.py"
    tree = ast.parse(reference_path.read_text())
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "get_sampling_discrepancy_analytic")
    namespace = {"torch": torch}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(reference_path), "exec"), namespace)
    generator = torch.Generator().manual_seed(17)
    logits = torch.randn((1, 11, 7), generator=generator, dtype=torch.float64)
    labels = torch.randint(7, (1, 11), generator=generator)
    expected = namespace["get_sampling_discrepancy_analytic"](logits, logits, labels)
    measured = analytic_self_discrepancy(logits, labels)
    shifted = analytic_self_discrepancy(logits + 1000, labels)
    assert measured["raw_discrepancy"] == pytest.approx(expected, abs=1e-12)
    assert shifted["raw_discrepancy"] == pytest.approx(expected, abs=1e-10)
    assert shifted["conditional_variance"] == pytest.approx(measured["conditional_variance"], abs=1e-10)


@pytest.mark.models
def test_zero_variance_abstains_but_nonfinite_logits_fail(torch):
    uniform = analytic_self_discrepancy(torch.zeros((1, 3, 3)), torch.tensor([[0, 1, 2]]))
    assert uniform["raw_discrepancy"] is None
    assert uniform["conditional_variance"] == 0
    assert uniform["abstention_reason"] == "zero_conditional_variance"
    for invalid in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ValueError, match="finite"):
            analytic_self_discrepancy(torch.tensor([[[invalid, 0.0]]]), torch.tensor([[0]]))


@pytest.mark.models
def test_model_path_uses_next_token_labels_and_skips_last_logit(torch):
    detector = FastDetectGPTDetector()
    inputs = torch.tensor([[1, 0, 1, 0]])
    probabilities = [[0.2, 0.8], [0.7, 0.3], [0.4, 0.6], [0.001, 0.999]]
    logits = torch.tensor(probabilities, dtype=torch.float64).log().unsqueeze(0)
    calls = []

    def tokenize(text, **kwargs):
        calls.append(kwargs)
        return {"input_ids": inputs}

    detector._tokenizer = tokenize
    detector._torch = torch
    detector._model = lambda **kwargs: SimpleNamespace(logits=logits)
    score = detector.score("There are enough English words here.")
    observed = math.log(0.2) + math.log(0.3) + math.log(0.4)
    assert detector.last_details["observed_log_likelihood"] == pytest.approx(observed, abs=1e-12)
    assert detector.last_details["scored_tokens"] == inputs.shape[1] - 1
    assert detector.last_details["abstention_reason"] is None
    assert score == _score_from_discrepancy(detector.last_details["raw_discrepancy"], 0.0)
    assert calls[0]["max_length"] == 512 and calls[0]["truncation"]


@pytest.mark.models
def test_model_path_distinguishes_insufficient_tokens_and_zero_variance(torch):
    detector = FastDetectGPTDetector()
    detector._torch = torch
    detector._tokenizer = lambda *args, **kwargs: {"input_ids": torch.tensor([[0]])}
    detector._model = lambda **kwargs: SimpleNamespace(logits=torch.zeros((1, 3, 3)))
    assert detector.score("There are enough English words here.") == 0.5
    assert detector.last_details["abstention_reason"] == "too_few_tokens"
    detector._tokenizer = lambda *args, **kwargs: {"input_ids": torch.tensor([[0, 1, 2]])}
    assert detector.score("There are enough English words here.") == 0.5
    assert detector.last_details["abstention_reason"] == "zero_conditional_variance"


@pytest.mark.parametrize("params", [{"max_length": 1}, {"criterion_threshold": float("nan")}, {"criterion_threshold": float("inf")}])
def test_invalid_detector_configuration_fails_early(params):
    with pytest.raises(ValueError):
        FastDetectGPTDetector(**params)


@pytest.mark.models
def test_author_float32_audit_matches_pinned_function_exactly(torch):
    from humanizer_bench.detectors.fast_detect_gpt import author32_self_discrepancy

    path = Path(__file__).resolve().parents[1] / "references/fast_detect_gpt/paper_era_author_repository/scripts/fast_detect_gpt.py"
    function = next(node for node in ast.parse(path.read_text()).body if isinstance(node, ast.FunctionDef) and node.name == "get_sampling_discrepancy_analytic")
    namespace = {"torch": torch}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)
    generator = torch.Generator().manual_seed(29)
    logits = torch.randn((1, 13, 17), generator=generator, dtype=torch.float32)
    labels = torch.randint(17, (1, 13), generator=generator)
    expected = namespace["get_sampling_discrepancy_analytic"](logits, logits, labels)
    measured = author32_self_discrepancy(logits, labels)
    assert measured["status"] == "valid"
    assert measured["raw_discrepancy32"] == expected


@pytest.mark.models
def test_optional_float32_audit_reuses_forward_and_preserves_valid_production(torch):
    # Float32 rounds this almost-uniform vocabulary to zero variance; float64
    # still measures a nonzero variance. The diagnostic must not change the API.
    logits = torch.tensor([[[0.0, 1e-10], [0.0, -1e-10], [0.0, 0.0]]], dtype=torch.float32)
    inputs = torch.tensor([[0, 1, 0]])
    calls = []

    def model(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(logits=logits)

    results = []
    for enabled in (False, True):
        detector = FastDetectGPTDetector(precision_audit=enabled)
        detector._torch = torch
        detector._model = model
        detector._tokenizer = lambda *args, **kwargs: {"input_ids": inputs}
        score = detector.score("There are enough English words here.")
        results.append((score, detector.last_details))
    assert len(calls) == 2  # exactly one forward per score, with or without audit
    assert results[0][0] == results[1][0] != 0.5
    assert results[0][1]["raw_discrepancy"] == results[1][1]["raw_discrepancy"]
    assert results[1][1]["abstention_reason"] is None
    assert "reference_float32" not in results[0][1]
    diagnostic = results[1][1]["reference_float32"]
    assert diagnostic["status"] == "nonpositive_variance"
    assert diagnostic["raw_discrepancy32"] is None
    json.dumps(diagnostic, allow_nan=False)


@pytest.mark.models
def test_nonfinite_reference_audit_is_explicit_and_json_safe(torch):
    from humanizer_bench.detectors.fast_detect_gpt import author32_self_discrepancy

    result = author32_self_discrepancy(torch.tensor([[[float("nan"), 0.0]]]), torch.tensor([[0]]))
    assert result["status"] == "nonfinite_moments"
    assert result["raw_discrepancy32"] is None
    json.dumps(result, allow_nan=False)


def test_precision_audit_configuration_requires_boolean():
    with pytest.raises(ValueError, match="precision_audit"):
        FastDetectGPTDetector(precision_audit=1)
