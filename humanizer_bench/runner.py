"""Benchmark loops: single runs and detector × attack matrices.

:func:`run` evaluates one detector on one dataset before and after one attack.
:func:`run_matrix` generalizes it to a grid — the shape the eventual heatmap
figures are built from. Swap in more detectors, attacks, datasets, and metrics;
the loops stay the same.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .attacks.base import BaseAttack
from .attacks.sentence_merge import SentenceMergeAttack
from .datasets.base import BaseDataset
from .detectors.base import BaseDetector
from .detectors.heuristic import HeuristicDetector
from .metrics.core import (
    abstention_rate,
    accuracy,
    bootstrap_ci,
    bootstrap_ci_diff,
    false_positive_rate,
    roc_auc,
)


@dataclass
class RunResult:
    """Outcome of a single detector/attack/dataset evaluation."""

    detector: str
    attack: str
    n: int
    acc_clean: float
    acc_attacked: float
    fpr_clean: float
    auc_clean: float = 0.5
    abstention_clean: float = 0.0
    ci_95: Optional[Dict[str, Tuple[float, float]]] = None
    """Optional 95% bootstrap CIs keyed by metric name (see ``run_matrix``)."""

    @property
    def drop(self) -> float:
        """Accuracy lost because of the attack (higher = more vulnerable).

        Negative when the attack made the detector *more* accurate.
        """
        return self.acc_clean - self.acc_attacked

    def as_dict(self) -> Dict[str, Any]:
        """Return a JSON-serializable view, including the derived ``drop``.

        ``dataclasses.asdict`` would omit ``drop`` because it is a property,
        and ``drop`` is the headline number — so build the mapping explicitly.
        """
        return {
            "detector": self.detector,
            "attack": self.attack,
            "n": self.n,
            "acc_clean": self.acc_clean,
            "acc_attacked": self.acc_attacked,
            "drop": self.drop,
            "fpr_clean": self.fpr_clean,
            "auc_clean": self.auc_clean,
            "abstention_clean": self.abstention_clean,
            "ci_95": (
                {k: [lo, hi] for k, (lo, hi) in self.ci_95.items()}
                if self.ci_95 is not None
                else None
            ),
        }


def run_matrix(
    detectors: Sequence[BaseDetector],
    attacks: Sequence[BaseAttack],
    dataset: Optional[BaseDataset] = None,
    threshold: float = 0.5,
    with_ci: bool = False,
    n_bootstrap: int = 1000,
    ci_seed: int = 0,
) -> List[RunResult]:
    """Evaluate every detector × attack pair on one dataset.

    Attacks are applied only to AI-labeled texts (the realistic threat model:
    an adversary launders machine text); human texts pass through untouched so
    the false-positive rate stays meaningful.

    Each attack rewrites the corpus exactly once and the rewritten texts are
    shared across detectors — so every detector is judged on identical inputs,
    and expensive attacks (e.g. back-translation) don't rerun per detector.
    An explicit dataset is required.

    When ``with_ci`` is true, each result also carries 95% bootstrap
    confidence intervals (``n_bootstrap`` resamples, deterministic ``ci_seed``)
    for ``acc_clean``, ``acc_attacked`` and ``fpr_clean``.
    """
    if dataset is None:
        raise ValueError("Supply an explicit dataset; no demonstration corpus is bundled")
    examples = list(dataset)
    y_true = [ex.label for ex in examples]

    # Indexed by position, not attack.name, so duplicate names can't collide.
    attacked_texts: List[List[str]] = [
        [attack(ex.text) if ex.label == 1 else ex.text for ex in examples]
        for attack in attacks
    ]

    results: List[RunResult] = []
    for detector in detectors:
        # score() once per text, then derive predict() from it: run_matrix
        # used to call predict() only, which returns hard 0/1, leaving
        # roc_auc unreachable from the pipeline.
        clean_scores = [detector.score(ex.text) for ex in examples]
        clean_pred = [int(s > threshold) for s in clean_scores]
        acc_clean = accuracy(y_true, clean_pred)
        fpr_clean = false_positive_rate(y_true, clean_pred)
        auc_clean = roc_auc(y_true, clean_scores)
        abstention_clean = (0.0 if getattr(detector, "raises_on_unscorable_input", False)
                            else abstention_rate(clean_scores))
        for attack, texts in zip(attacks, attacked_texts):
            attacked_pred = [int(detector.score(t) > threshold) for t in texts]
            acc_attacked = accuracy(y_true, attacked_pred)
            ci_95 = None
            if with_ci:
                ci_95 = {
                    "acc_clean": bootstrap_ci(
                        accuracy, y_true, clean_pred,
                        n_bootstrap=n_bootstrap, seed=ci_seed,
                    ),
                    "acc_attacked": bootstrap_ci(
                        accuracy, y_true, attacked_pred,
                        n_bootstrap=n_bootstrap, seed=ci_seed,
                    ),
                    "fpr_clean": bootstrap_ci(
                        false_positive_rate, y_true, clean_pred,
                        n_bootstrap=n_bootstrap, seed=ci_seed,
                    ),
                    # drop is the headline number, and its interval cannot
                    # be read off the two marginal ones -- see bootstrap_ci_diff.
                    "drop": bootstrap_ci_diff(
                        accuracy, y_true, clean_pred, attacked_pred,
                        n_bootstrap=n_bootstrap, seed=ci_seed,
                    ),
                }
            results.append(
                RunResult(
                    detector=detector.name,
                    attack=attack.name,
                    n=len(examples),
                    acc_clean=acc_clean,
                    acc_attacked=acc_attacked,
                    fpr_clean=fpr_clean,
                    auc_clean=auc_clean,
                    abstention_clean=abstention_clean,
                    ci_95=ci_95,
                )
            )
    return results


def run(
    dataset: Optional[BaseDataset] = None,
    attack: Optional[BaseAttack] = None,
    detector: Optional[BaseDetector] = None,
    threshold: float = 0.5,
) -> RunResult:
    """Evaluate one detector on one dataset before and after one attack.

    A thin wrapper over :func:`run_matrix` for the 1×1 case. Supply an explicit
    dataset; the lightweight default attack and detector require no model downloads.
    """
    attack = attack if attack is not None else SentenceMergeAttack()
    detector = detector if detector is not None else HeuristicDetector()
    return run_matrix([detector], [attack], dataset=dataset, threshold=threshold)[0]


def format_result(result: RunResult) -> str:
    """Render a :class:`RunResult` as a small fixed-width table."""
    rows = [
        f"detector={result.detector}   attack={result.attack}   n={result.n}",
        "-" * 44,
        f"{'metric':<26}{'value':>10}",
        f"{'accuracy (clean)':<26}{result.acc_clean:>10.3f}",
        f"{'accuracy (attacked)':<26}{result.acc_attacked:>10.3f}",
        f"{'accuracy drop':<26}{result.drop:>10.3f}",
        f"{'FPR on human (clean)':<26}{result.fpr_clean:>10.3f}",
        f"{'ROC-AUC (clean)':<26}{result.auc_clean:>10.3f}",
        f"{'abstained (no evidence)':<26}{result.abstention_clean:>10.3f}",
    ]
    if result.ci_95:
        rows.append("95% bootstrap CIs:")
        # Iterate what is actually there: a hardcoded name tuple silently
        # drops any interval added later.
        for name, (lo, hi) in result.ci_95.items():
            rows.append(f"  {name:<24}[{lo:+.3f}, {hi:+.3f}]")
    return "\n".join(rows)


def format_matrix(results: Sequence[RunResult]) -> str:
    """Render matrix results as a grid: one detector per row, one attack per column.

    Cells show the attack-induced accuracy drop (higher = more vulnerable);
    ``clean`` and ``FPR`` columns give each detector's no-attack baseline.
    """
    if not results:
        return "(no results)"

    detectors: List[str] = []
    attacks: List[str] = []
    cell = {}
    for r in results:
        if r.detector not in detectors:
            detectors.append(r.detector)
        if r.attack not in attacks:
            attacks.append(r.attack)
        cell[(r.detector, r.attack)] = r

    det_w = max(len("detector"), max(len(d) for d in detectors)) + 2
    col_ws = [max(len(a), 6) + 2 for a in attacks]

    lines = [
        f"n={results[0].n}   cells: accuracy drop after attack (higher = more vulnerable)",
        f"{'detector':<{det_w}}{'clean':>7}{'FPR':>7}  "
        + "".join(f"{a:>{w}}" for a, w in zip(attacks, col_ws)),
    ]
    for d in detectors:
        base = next(cell[(d, a)] for a in attacks if (d, a) in cell)
        row = f"{d:<{det_w}}{base.acc_clean:>7.3f}{base.fpr_clean:>7.3f}  "
        for a, w in zip(attacks, col_ws):
            r = cell.get((d, a))
            row += f"{r.drop:>{w}.3f}" if r is not None else f"{'--':>{w}}"
        lines.append(row)
    return "\n".join(lines)
