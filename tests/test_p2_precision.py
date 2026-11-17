"""The numerical audit must use the logits that produced each actual score."""

from types import SimpleNamespace
import json
import math

import pytest

from scripts.diagnose_p2_precision import (
    REPEAT_COUNTS, SANITY_TEXTS, _capture_once, _moment_components, _precision_impact, _same_tensor_checks, numerical_cases,
)


@pytest.fixture
def changing_detector():
    torch = pytest.importorskip("torch")

    class ChangingModel(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def forward(self, input_ids, attention_mask):
            self.calls += 1
            return SimpleNamespace(logits=torch.full((1, input_ids.shape[1], 3), float(self.calls)))

    class Detector:
        def __init__(self):
            self._model = ChangingModel()
            self.last_details = None
            self.fail = False

        def _load(self):
            pass

        def score(self, text):
            output = self._model(input_ids=torch.tensor([[1, 2]]), attention_mask=torch.ones((1, 2)))
            if self.fail:
                raise RuntimeError("score failed after the forward")
            self.last_details = {"raw_discrepancy": output.logits.sum().item()}
            return 0.25

    return Detector()


def test_capture_matches_scored_forward_even_when_next_forward_changes(changing_detector):
    detector = changing_detector
    captured = _capture_once(detector, "fixed text")
    assert detector._model.calls == 1
    assert captured["details"]["raw_discrepancy"] == captured["logits"].sum().item()
    assert str(captured["logits"].dtype) == "torch.float32"
    repeated = detector._model(**captured["inputs"]).logits
    assert repeated.sum().item() != captured["details"]["raw_discrepancy"]
    assert captured["logits"].sum().item() == captured["details"]["raw_discrepancy"]
    assert not detector._model._forward_hooks


def test_capture_removes_hook_if_scoring_fails(changing_detector):
    changing_detector.fail = True
    with pytest.raises(RuntimeError, match="score failed"):
        _capture_once(changing_detector, "fixed text")
    assert not changing_detector._model._forward_hooks


def test_shared_numerical_plan_covers_every_original_and_stress_case():
    cases = numerical_cases()
    assert len(cases) == len(SANITY_TEXTS) * len(REPEAT_COUNTS) == 15
    assert len({case["case_id"] for case in cases}) == len({case["text_sha256"] for case in cases}) == 15
    for base in range(len(SANITY_TEXTS)):
        group = [case for case in cases if case["base_text_index"] == base]
        assert {case["repeat_count"] for case in group} == set(REPEAT_COUNTS)
        assert next(case["text"] for case in group if case["repeat_count"] == 1) == SANITY_TEXTS[base]


def test_precision_impact_counts_ties_separately_from_rank_reversals():
    impact = _precision_impact([
        {"case_id": "a", "production64": 0.2, "author32": 0.2},
        {"case_id": "b", "production64": 0.1, "author32": 0.2},
        {"case_id": "c", "production64": 0.4, "author32": -0.1},
    ])
    assert impact["thresholds"]["0"]["flipped_case_ids"] == ["c"]
    assert len(impact["rank_reversals"]) == 2
    assert len(impact["rank_tie_changes"]) == 1
    assert impact["weighted_rank_discordance"] == pytest.approx(2.5 / 3)


@pytest.mark.parametrize("alter64", [False, True])
def test_formula_gate_is_strict_about_same_dtype_and_reports_cross_dtype(alter64):
    torch = pytest.importorskip("torch")
    from humanizer_bench.detectors.fast_detect_gpt import analytic_self_discrepancy

    logits = torch.tensor([[[0.2, 0.8], [0.7, 0.3]]], dtype=torch.float32)
    labels = torch.tensor([[1, 0]])
    details = analytic_self_discrepancy(logits, labels)

    def reference(ref, score, target):
        correct = analytic_self_discrepancy(score.to(torch.float64), target)["raw_discrepancy"]
        return correct + 0.25 if alter64 or score.dtype == torch.float32 else correct

    if alter64:
        with pytest.raises(ValueError, match="Same-float64 formula mismatch"):
            _same_tensor_checks(logits, labels, details, [("test-policy-reference", reference)])
    else:
        checks = _same_tensor_checks(logits, labels, details, [("test-policy-reference", reference)])
        assert checks["passed"]
        assert checks["references"][0]["cross_precision_absolute_difference"] == pytest.approx(0.25)


def test_invalid_float32_diagnostics_remain_json_safe_without_changing_valid64():
    torch = pytest.importorskip("torch")
    from humanizer_bench.detectors.fast_detect_gpt import analytic_self_discrepancy

    logits = torch.tensor([[[3e38, -3e38, 3e38], [0.0, 0.5, 1.0]]], dtype=torch.float32)
    labels = torch.tensor([[0, 2]])
    production = analytic_self_discrepancy(logits, labels)
    assert production["raw_discrepancy"] is not None and math.isfinite(production["raw_discrepancy"])
    assert production["abstention_reason"] is None
    for centered in (False, True):
        diagnostic = _moment_components(logits, labels, torch.float32, centered=centered)
        assert diagnostic["status"] == "nonfinite_components"
        assert diagnostic["nonfinite_count"] > 0
        assert diagnostic["raw_discrepancy"] is None
        json.dumps(diagnostic, allow_nan=False)
    actual64 = _moment_components(logits, labels, torch.float64, centered=True)
    assert actual64["status"] == "valid" and actual64["nonfinite_count"] == 0
    assert actual64["raw_discrepancy"] == pytest.approx(production["raw_discrepancy"])
    json.dumps(actual64, allow_nan=False)
