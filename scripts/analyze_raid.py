"""Archive-only RAID analysis with independent domain-stratified source-pair draws.

All drops and detector-drop contrasts use bootstrap_ci_diff on aligned source
blocks. No model, attack, calibration, dataset download or length repair runs.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from itertools import combinations
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from humanizer_bench._jsonl import iter_jsonl  # noqa: E402
from humanizer_bench.metrics import bootstrap_ci, bootstrap_ci_diff  # noqa: E402
from scripts import analyze_p1 as audit  # noqa: E402
from scripts import analyze_p3 as paired  # noqa: E402


def validate_source_pairs(metadata, pairs):
    """Check the frozen 500-pair RAID condition, without requiring equal lengths."""
    audit._require(len(metadata) == 1000 and len(pairs) == 500, "RAID requires 1,000 rows in 500 source pairs")
    domains, source_ids, generation_ids, titles = [], [], [], []
    for indices in pairs:
        audit._require(len(indices) == 2, "RAID source block must have two rows")
        human, machine = (metadata[i] for i in indices)
        audit._require((human["label"], machine["label"]) == (0, 1), "RAID block order must be human, AI")
        domain = human.get("domain")
        audit._require(domain in ("news", "reviews") and machine.get("domain") == domain, "RAID source pair domain mismatch")
        source_id, generation_id = human.get("raid_id"), machine.get("raid_id")
        audit._require(all(isinstance(value, str) and value for value in (source_id, generation_id))
                       and source_id != generation_id, "RAID original source/generation IDs are missing")
        audit._require(all(row.get("source_id") == row.get("human_source_id") == source_id
                           and row.get("ai_generation_id") == generation_id
                           and row.get("pair_id") == f"raid:{domain}:{source_id}"
                           and row.get("adv_source_id") == row.get("raid_id") for row in (human, machine)),
                       "RAID source join/self-link mismatch")
        audit._require(human.get("model") == "human" and machine.get("model") == "gpt3"
                       and human.get("attack") == machine.get("attack") == "none"
                       and machine.get("decoding") == "sampling" and machine.get("repetition_penalty") == "no"
                       and human.get("decoding") in ("", None) and human.get("repetition_penalty") in ("", None),
                       "RAID clean generator condition differs")
        audit._require(isinstance(human.get("title"), str) and human["title"] == machine.get("title"),
                       "RAID source title mismatch")
        for row in (human, machine):
            audit._require(row["source"] == f"liamdugan/raid:{domain}:{row['model']}", "RAID source tag mismatch")
        if "fold" in human or "fold" in machine:
            audit._require(type(human.get("fold")) is int and 0 <= human["fold"] < 5
                           and human["fold"] == machine.get("fold"), "RAID source-pair fold mismatch")
        domains.append(domain)
        source_ids.append(source_id)
        generation_ids.append(generation_id)
        titles.append((domain, human["title"]))
    audit._require(Counter(domains) == {"news": 250, "reviews": 250}, "RAID requires 250 source pairs per domain")
    audit._require(len(set(source_ids)) == len(set(generation_ids)) == 500
                   and set(source_ids).isdisjoint(generation_ids), "RAID source/generation IDs are not unique")
    audit._require(len({row["text_sha256"] for row in metadata}) == 1000, "RAID selected text duplicates are not independent source evidence")
    return {"pair_domains": domains, "pairs_by_domain": dict(Counter(domains)),
            "source_ids_in_pair_order": source_ids, "ai_generation_ids_in_pair_order": generation_ids,
            "unique_domain_titles": len(set(titles)),
            "repeated_title_source_blocks": [{"domain": domain, "title": title, "n_source_pairs": count}
                                              for (domain, title), count in Counter(titles).items() if count > 1],
            "scope": "Natural title/domain-linked source pairs; not semantic rewrites or length matches. Repeated titles can leave residual dependence."}


def validate_archives(experiment_path):
    source, groups, pairs, rewrites, pairing = paired.validate_archives(experiment_path)
    audit._require(len(source["config"]["detectors"]) == 3 and len(source["config"]["attacks"]) > 0,
                   "RAID study requires three detectors and a nonempty declared control set")
    corpus_path = Path(pairing["corpus_artifact"]["path"])
    metadata = list(iter_jsonl(corpus_path.read_bytes()))
    domain_info = validate_source_pairs(metadata, pairs)
    audit._require("preparation_manifest" in pairing, "RAID source preparation manifest is missing")
    pairing.update(domain_info)
    pairing["unit"] = "RAID source pair_id, independently resampled within domain; both labels and every condition retained"
    return source, groups, pairs, rewrites, pairing


def _subset(rows, pairs):
    return [rows[i] for pair in pairs for i in pair]


def _matrix(source, groups, pairs, strata, *, n_bootstrap, seed):
    truth = paired._blocks(groups[0, None], pairs, "label")
    parameters = dict(n_bootstrap=n_bootstrap, seed=seed, strata=strata)
    matrix, losses = [], {}
    for d, detector in enumerate(source["config"]["detectors"]):
        clean = groups[d, None]
        clean_pred = paired._blocks(clean, pairs, "prediction")
        clean_scores = paired._blocks(clean, pairs, "score")
        before = audit._metrics(_subset(clean, pairs))
        base_ci = {"acc_clean": bootstrap_ci(paired.block_accuracy, truth, clean_pred, **parameters),
                   "fpr_clean": bootstrap_ci(paired._block_fpr, truth, clean_pred, **parameters),
                   "abstention_clean": bootstrap_ci(paired._block_abstention, truth, clean_scores, **parameters)}
        for a, attack in enumerate(source["config"]["attacks"]):
            attacked = groups[d, a]
            pred = paired._blocks(attacked, pairs, "prediction")
            scores = paired._blocks(attacked, pairs, "score")
            after = audit._metrics(_subset(attacked, pairs))
            drop = before["accuracy"] - after["accuracy"]
            losses[d, a] = [(sum(p == y for p, y in zip(c, labels)) - sum(p == y for p, y in zip(t, labels))) / len(labels)
                            for c, t, labels in zip(clean_pred, pred, truth)]
            audit._close(paired.mean_loss(truth, losses[d, a]), drop, "RAID per-source-pair drop identity")
            intervals = {**base_ci,
                         "acc_attacked": bootstrap_ci(paired.block_accuracy, truth, pred, **parameters),
                         "fpr_attacked": base_ci["fpr_clean"],
                         "abstention_attacked": bootstrap_ci(paired._block_abstention, truth, scores, **parameters),
                         "drop": bootstrap_ci_diff(paired.block_accuracy, truth, clean_pred, pred, **parameters)}
            matrix.append({"detector": detector["name"], "detector_index": d, "attack": attack["name"], "attack_index": a,
                           "n": 2 * len(pairs), "n_pairs": len(pairs), "acc_clean": before["accuracy"],
                           "acc_attacked": after["accuracy"], "drop": drop,
                           "fpr_clean": before["fpr"], "fpr_attacked": after["fpr"],
                           "auc_clean": before["auc"], "auc_attacked": after["auc"],
                           "abstention_clean": before["abstention_rate"], "abstention_attacked": after["abstention_rate"],
                           "ci_95": intervals,
                           "transitions": audit.transition_analysis(_subset(clean, pairs), _subset(attacked, pairs), detector["name"])})
    return matrix, losses


def _contrasts(source, losses, strata, *, n_bootstrap, seed, descriptive=False):
    comparisons = list(combinations(range(len(source["config"]["detectors"])), 2))
    family = len(comparisons) * len(source["config"]["attacks"])
    output = []
    for a, attack in enumerate(source["config"]["attacks"]):
        for first, second in comparisons:
            left, right = losses[first, a], losses[second, a]
            truth = [0] * len(left)
            row = {"attack": attack["name"], "attack_index": a,
                   "detector_a": source["config"]["detectors"][first]["name"], "detector_a_index": first,
                   "detector_b": source["config"]["detectors"][second]["name"], "detector_b_index": second,
                   "sign": "drop(detector_a) minus drop(detector_b); positive means a loses more accuracy",
                   "contrast": paired.mean_loss(truth, left) - paired.mean_loss(truth, right)}
            if not descriptive:
                parameters = dict(n_bootstrap=n_bootstrap, seed=seed, strata=strata)
                row.update(pointwise_ci_95=list(bootstrap_ci_diff(paired.mean_loss, truth, left, right, ci=.95, **parameters)),
                           familywise_ci_95=list(bootstrap_ci_diff(paired.mean_loss, truth, left, right, ci=1 - .05 / family, **parameters)),
                           family_size=family, per_contrast_family_confidence=1 - .05 / family)
            else:
                row["scope"] = "Descriptive domain point estimate only; not an additional confirmatory family or a domain-interaction test."
            output.append(row)
    return output


def analyze(experiment_path, *, p2_reference=None, results_dir=ROOT / "results", n_bootstrap=1000,
            contrast_bootstrap=20000, seed=0):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("raid_three-detectors_declared-controls-analyzed_%Y%m%d-%H%M%S-%f.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x"):
        pass
    record = {"schema_version": 1, "study": "RAID", "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "analysis_config": {"n_bootstrap": n_bootstrap, "contrast_bootstrap": contrast_bootstrap, "seed": seed,
                                  "bootstrap_unit": "source pair_id; both labels and all detector/condition observations kept together",
                                  "stratification": "independent within-domain replacement draws at original domain size; no fixed cross-domain superblocks",
                                  "drop_metric": "bootstrap_ci_diff(block_accuracy, strata=pair_domains); flatten both members inside metric",
                                  "contrast_metric": "bootstrap_ci_diff(mean per-source-pair correctness loss, strata=pair_domains)",
                                  "contrast_family_size": None, "family_correction": "pointwise 95% plus Bonferroni simultaneous familywise 95% over all declared pooled detector/control contrasts",
                                  "domain_contrasts": "descriptive point estimates only; no additional inferential family or domain-interaction claim",
                                  "auc_intervals": "not computed; clean/attacked AUROC are descriptive point estimates"}}
    try:
        audit._require(type(n_bootstrap) is int and type(contrast_bootstrap) is int and n_bootstrap > 0 and contrast_bootstrap > 0,
                       "Bootstrap counts must be positive integers")
        record["provenance"] = audit._provenance()
        record["provenance"]["script_sha256"] = audit._hash(__file__)
        record["provenance"]["helper_sha256"] = {str(path.relative_to(ROOT)): audit._hash(path) for path in
                                                (Path(audit.__file__), Path(paired.__file__), ROOT / "humanizer_bench/metrics/core.py", ROOT / "humanizer_bench/_jsonl.py")}
        experiment_path = Path(experiment_path)
        record["source"] = {"path": str(experiment_path.resolve()), "sha256": audit._hash(experiment_path)}
        source, groups, pairs, rewrites, pairing = validate_archives(experiment_path)
        record["analysis_config"]["contrast_family_size"] = 3 * len(source["config"]["attacks"])
        record.update(config=source["config"], corpus=source["corpus"], models=source["models"], source_provenance=source["provenance"], pairing=pairing)
        record["source"].update(score_artifact=source["score_artifact"], rewrite_artifact=source["rewrite_artifact"])
        record["precision_audit"] = paired.precision_by_condition(source, groups, p2_reference)
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        strata = pairing["pair_domains"]
        matrix, losses = _matrix(source, groups, pairs, strata, n_bootstrap=n_bootstrap, seed=seed)
        record["matrix"] = matrix
        record["contrasts"] = _contrasts(source, losses, strata, n_bootstrap=contrast_bootstrap, seed=seed)
        record["by_domain"] = {}
        for domain in ("news", "reviews"):
            selected = [pair for pair, tag in zip(pairs, strata) if tag == domain]
            tags = [domain] * len(selected)
            cells, domain_losses = _matrix(source, groups, selected, tags, n_bootstrap=n_bootstrap, seed=seed)
            record["by_domain"][domain] = {"n": len(selected) * 2, "n_pairs": len(selected), "matrix": cells,
                                            "contrasts_descriptive": _contrasts(source, domain_losses, tags,
                                                                                 n_bootstrap=contrast_bootstrap, seed=seed, descriptive=True)}
        record["rewrite_diagnostics"] = paired.rewrite_diagnostics(rewrites, source["config"]["attacks"])
        record["limitations"] = ["Natural title/domain linkage does not establish equivalent propositions or equal length; the length audit is separate.",
                                  "Repeated titles/residual topic dependence are not removed by source-ID blocking.",
                                  "A public partition called train is evaluated without fitting detector cutoffs; P2 production and numerical-counterfactual cutoffs stay fixed.",
                                  "Control eligibility/authorization must be bound by the final registration; this generic analyzer does not promote a failed condition or select/drop arms.",
                                  "The declared controls are quality-limited interventions, not qualified strict-equivalence humanizers; noise is destructive.",
                                  "The pooled contrast family is separate from P3; no claim follows merely from significance in either corpus.",
                                  "Domain contrasts are descriptive and cannot establish a between-domain interaction.",
                                  "Intervals condition on the frozen corpus, scores, model, transformations and development cutoff; they do not include refitting or quality-review uncertainty.",
                                  "Completed analysis is not Gate acceptance; unresolved numerical precision flags require independent review."]
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"{record['status']}: {output}", flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--p2-reference", type=Path, required=True)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    parser.add_argument("--n-bootstrap", type=int, default=1000)
    parser.add_argument("--contrast-bootstrap", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    analyze(args.experiment, p2_reference=args.p2_reference, results_dir=args.results_dir,
            n_bootstrap=args.n_bootstrap, contrast_bootstrap=args.contrast_bootstrap, seed=args.seed)
