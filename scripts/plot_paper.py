"""Render archived evidence only; never runs models or resamples intervals.

Use the project's absolute Python path. Matplotlib may live in a process-local
PYTHONPATH. The default 7-inch width is a draft, not a measured venue text width.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.datasets.saved import SavedCorpusDataset
import analyze_p1 as audit
import figstyle

P0 = ROOT / "results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-2050.json"
P0_REFERENCE = ROOT / "results/hf-mixed_heuristic+perplexity_sentence_merge+noise_20261117-0736.json"
P1 = ROOT / "results/hf-matched_length_none_20261117-2100.json"
RAID = ROOT / "results/raid_source-paired_none_20261118-0549.json"
RUNTIME_REPORT = ROOT / "results/figure-runtime-pip_20261118-0612.json"


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def file_info(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}


def ecdf(values):
    """Exact right-continuous empirical CDF, retaining the mass of ties."""
    _require(bool(values), "ECDF requires nonempty observations")
    counts = Counter(values)
    x, y, cumulative = [], [], 0
    for value, count in sorted(counts.items()):
        cumulative += count
        x.append(value)
        y.append(cumulative / len(values))
    return x, y


def _describe(rows):
    return {str(label): {"n": len(values), "minimum": min(values),
                        "q1": audit._quantile(values, .25), "median": audit._quantile(values, .5),
                        "q3": audit._quantile(values, .75), "maximum": max(values)}
            for label in (0, 1) if (values := [len(r["text"].split()) for r in rows if r["label"] == label])}


def _prepared(path, expected_n):
    manifest = json.loads(Path(path).read_bytes())
    _require(manifest["status"] == "completed", "Corpus preparation is incomplete")
    artifact = manifest["corpus_artifact"]
    _require(artifact["complete"] and artifact["schema_version"] == 1, "Corpus artifact is incomplete")
    corpus_path = Path(path).parent / artifact["path"]
    examples = list(SavedCorpusDataset(str(corpus_path), artifact["sha256"]))
    rows = list(iter_jsonl(corpus_path.read_bytes()))
    _require(len(rows) == len(examples) == artifact["row_count"] == manifest["corpus"]["n"] == expected_n, "Corpus row-count mismatch")
    digest = hashlib.sha256()
    for row in rows:
        example = {key: row[key] for key in ("text", "label", "source")}
        digest.update((json.dumps(example, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
        _require(row["word_count"] == len(row["text"].split()), "Saved word count differs")
    _require(digest.hexdigest() == manifest["corpus"]["sha256"], "Semantic corpus hash mismatch")
    _require(dict(Counter(str(r["label"]) for r in rows)) == manifest["corpus"]["counts_by_label"], "Corpus labels differ")
    _require(dict(Counter(r["source"] for r in rows)) == manifest["corpus"]["counts_by_source"], "Corpus sources differ")
    return rows, {"manifest": file_info(path), "corpus_artifact": file_info(corpus_path), "corpus": manifest["corpus"]}


def load_lengths():
    summary, groups = audit.validate_experiment(P0, reference_path=P0_REFERENCE)
    original = groups[0, None]
    matched, p1_source = _prepared(P1, 4000)
    raid, raid_source = _prepared(RAID, 1000)
    pairs = defaultdict(list)
    for row in matched:
        pairs[row["pair_id"]].append(row)
    _require(len(pairs) == 2000 and all(len(p) == 2 and {r["label"] for r in p} == {0, 1}
             and len({(len(r["text"].split()), len(r["text"])) for r in p}) == 1 for p in pairs.values()),
             "P1 joint length matching is not exact")
    panels = [("Original P0", original), ("Length-matched P1", matched), ("Source-paired RAID", raid)]
    sources = [{"archive_summary": file_info(P0), "original_reference": file_info(P0_REFERENCE),
                "score_artifact": file_info(P0.parent / summary["score_artifact"]["path"]),
                "corpus": summary["corpus"], "selection": "detector_index=0, attack_index=null; one clean row per example",
                "verification": "Exact config, corpus metadata/hash and all point metrics agree with original P0"},
               p1_source, raid_source]
    return panels, sources


def load_contrasts(path):
    data = json.loads(Path(path).read_bytes())
    _require(data["status"] == "completed", "Contrast analysis is not completed")
    detectors, attacks = data["config"]["detectors"], data["config"]["attacks"]
    _require(len(detectors) == 3 and len(attacks) == 4, "Forest requires a three-detector/four-control matrix")
    _require(data["analysis_config"]["contrast_family_size"] == 12, "Each study must declare its own 12-contrast family")
    expected = {(a, d, e) for a in range(4) for d, e in combinations(range(3), 2)}
    indexed = {}
    for row in data["contrasts"]:
        key = row["attack_index"], row["detector_a_index"], row["detector_b_index"]
        _require(key in expected and key not in indexed, "Duplicate or invalid contrast identity")
        a, d, e = key
        _require(row["attack"] == attacks[a]["name"] and row["detector_a"] == detectors[d]["name"]
                 and row["detector_b"] == detectors[e]["name"], "Contrast names and indices differ")
        _require(row["family_size"] == 12, "Saved contrast belongs to a different family")
        _require(math.isfinite(row["contrast"]), "Nonfinite contrast estimate")
        for field in ("pointwise_ci_95", "familywise_ci_95"):
            interval = row[field]
            _require(len(interval) == 2 and all(math.isfinite(v) for v in interval) and interval[0] <= interval[1], "Invalid saved interval")
        indexed[key] = row
    _require(set(indexed) == expected, "Missing contrast grid entries")
    return {"rows": [indexed[key] for key in sorted(expected)], "detectors": detectors, "attacks": attacks,
            "source": file_info(path), "analysis_config": data["analysis_config"],
            "corpus": data.get("corpus"), "dataset": data["config"].get("dataset"),
            "models": data.get("models"), "producer_provenance": data.get("provenance"),
            "precision_audit": data.get("precision_audit"), "limitations": data.get("limitations"),
            "gate_note": "Completed analysis is not itself a study Gate acceptance"}


def load_contrast_acceptance(p3_gate_path, raid_acceptance_path, p3_path, raid_path):
    """Bind plotted analyses to saved decisions without rerunning their Gates."""
    _require(p3_gate_path is not None and raid_acceptance_path is not None,
             "Forest requires saved P3 Gate and explicit RAID post-review acceptance")
    p3_gate, accepted = [json.loads(Path(path).read_bytes()) for path in (p3_gate_path, raid_acceptance_path)]
    _require(p3_gate["status"] == "completed" and p3_gate["study"] == "P3" and p3_gate["gate"]["gate_passed"] is True,
             "P3 automatic Gate has not passed")
    _require(accepted["status"] == "completed" and accepted["study"] == "RAID"
             and accepted["post_review_acceptance"]["accepted"] is True
             and accepted["post_review_acceptance"]["original_gate_override"] is False
             and accepted["original_automated_gate_passed"] is False
             and accepted["precision_review"]["review_required_retained"] is True,
             "RAID must retain its failed original Gate and explicit accepted precision review")
    def bound(reference):
        path = Path(reference["path"])
        current = file_info(path if path.is_absolute() else ROOT / path)
        _require(current["sha256"] == reference["sha256"], "Acceptance context source hash differs")
        return current
    for decision, analysis_path in ((p3_gate, p3_path), (accepted, raid_path)):
        _require(bound(decision["inputs"]["analysis"]) == file_info(analysis_path), "Acceptance is bound to a different analysis")
    context = {"p3_automatic_gate": file_info(p3_gate_path), "raid_post_review_acceptance": file_info(raid_acceptance_path),
               "p3_inputs": {name: bound(reference) for name, reference in p3_gate["inputs"].items()},
               "raid_inputs": {name: bound(reference) for name, reference in accepted["inputs"].items()},
               "raid_original_automated_gate_passed": False, "raid_post_review_accepted": True,
               "raid_precision_review_flag_retained": True,
               "scope": "Use registered production64 saved estimates/intervals; no absolute-metric precision invariance or original automatic Gate pass claimed"}
    failed = json.loads(Path(context["raid_inputs"]["failed_gate"]["path"]).read_bytes())
    _require(failed["status"] == "failed" and failed["gate"]["gate_passed"] is False
             and failed["error"]["message"] == "RAID precision audit is incomplete or requires review",
             "RAID original precision-review failure context differs")
    if "automatic_gate_replay" in accepted:
        context["raid_automatic_gate_replay"] = bound(accepted["automatic_gate_replay"])
    return context


def draw_lengths(panels, stem, width):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator
    fig, axes = plt.subplots(1, 3, figsize=(width, 3.0), sharex=True, sharey=True)
    maximum = max(len(row["text"].split()) for _, rows in panels for row in rows)
    magnitude = 10 ** math.floor(math.log10(maximum))
    upper = math.ceil(maximum / magnitude) * magnitude
    for ax, (title, rows) in zip(axes, panels):
        for label in (0, 1):
            x, y = ecdf([len(r["text"].split()) for r in rows if r["label"] == label])
            x, y = [1, *x, upper], [0, *y, 1]
            ax.step(x, y, where="post", color=figstyle.COLORS[label], linestyle=("-", "--")[label],
                    linewidth=1.3, label=("Human", "Machine")[label])
        ax.set_xscale("log")
        ax.set_xlim(1, upper)
        ax.set_ylim(0, 1)
        ax.yaxis.set_major_locator(FixedLocator([0, .25, .5, .75, 1]))
        ax.minorticks_off()
        ax.set_xlabel("Whitespace words (log scale)")
        ax.set_title(title, pad=24)
        n = Counter(r["label"] for r in rows)
        ax.text(.5, 1.025, f"{n[0]:,} human / {n[1]:,} machine", transform=ax.transAxes,
                ha="center", fontsize=figstyle.ANNOT)
    axes[0].set_ylabel("Cumulative fraction")
    fig.text(.53, .025, "P1 curves coincide: pairs are matched exactly on word and character counts.",
             ha="center", fontsize=figstyle.ANNOT)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(.53, 1.0))
    fig.subplots_adjust(left=.09, right=.985, bottom=.22, top=.75, wspace=.19)
    figstyle.panel_letters(fig, axes)
    paths = figstyle.save(fig, stem)
    plt.close(fig)
    return paths


def draw_contrasts(studies, stem, width):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    first, second = studies
    _require(first["detectors"] == second["detectors"] and first["attacks"] == second["attacks"], "Study component specifications differ")
    fig, axes = plt.subplots(1, 2, figsize=(width, 5.9), sharex=True, sharey=True)
    pairs = list(combinations(range(3), 2))
    maximum = max(abs(value) for study in studies for row in study["rows"] for value in [row["contrast"], *row["familywise_ci_95"], *row["pointwise_ci_95"]])
    bound = max(.05, math.ceil(maximum * 1.08 / .05) * .05)
    names = {"heuristic": "H", "perplexity": "P", "fast_detect_gpt": "F"}
    attack_labels = {"sentence_merge": "Sentence merge", "noise": "Character noise",
                     "synonym": "WordNet synonym", "instruct_paraphrase": "Qwen rewrite"}
    labels = []
    for index, row in enumerate(first["rows"]):
        labels.append(f"{attack_labels.get(row['attack'], row['attack'].replace('_', ' '))}\n{names.get(row['detector_a'], row['detector_a'])} − {names.get(row['detector_b'], row['detector_b'])}")
    for ax, study, title in zip(axes, studies, ("P3: length-matched corpus", "RAID: source-paired corpus\npost-review accepted*")):
        for index, row in enumerate(study["rows"]):
            pair = pairs.index((row["detector_a_index"], row["detector_b_index"]))
            y = 11 - index
            ax.hlines(y, *row["familywise_ci_95"], color="0.55", linewidth=1.2)
            ax.hlines(y, *row["pointwise_ci_95"], color=figstyle.COLORS[pair], linewidth=2)
            ax.plot(row["contrast"], y, marker=figstyle.MARKERS[pair], markersize=3,
                    color=figstyle.COLORS[pair], linestyle="none")
        ax.axvline(0, color="0.25", linewidth=.7, linestyle=":")
        for y in (2.5, 5.5, 8.5):
            ax.axhline(y, color="0.85", linewidth=.5)
        ax.set_xlim(-bound, bound)
        ax.set_ylim(-.7, 11.7)
        ax.set_yticks(list(reversed(range(12))), labels)
        ax.set_xlabel("Accuracy-drop contrast\n(fraction; first − second)")
        figstyle.panel_title(ax, title)
    handles = [Line2D([], [], color="0.55", linewidth=1.2, label="Familywise 95% (12 per study)"),
               Line2D([], [], color="0.2", linewidth=2, label="Pointwise 95%")]
    fig.legend(handles=handles, loc="upper center", ncol=2, bbox_to_anchor=(.58, .995))
    fig.text(.52, .065, "H: heuristic   P: perplexity   F: Fast-DetectGPT surrogate; positive = first detector loses more accuracy",
             ha="center", fontsize=figstyle.ANNOT)
    fig.text(.52, .022, "* RAID accepted after precision review; original automatic Gate failed. Families are separate.",
             ha="center", fontsize=figstyle.ANNOT)
    fig.subplots_adjust(left=.23, right=.985, bottom=.22, top=.85, wspace=.17)
    figstyle.panel_letters(fig, axes)
    paths = figstyle.save(fig, stem)
    plt.close(fig)
    return paths


def render(*, figure="ecdf", p3=None, raid=None, p3_gate=None, raid_acceptance=None,
           figures_dir=ROOT / "paper/figures", results_dir=ROOT / "results", width=7.0):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    stamp = started.strftime("%Y%m%d-%H%M%S-%f")
    output = Path(results_dir) / f"paper_figures_{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat(),
              "config": {"figure": figure, "width_inches": width, "width_basis": "Provisional draft; venue class/textwidth not yet selected or measured",
                         "seed": None, "detectors_executed": [], "attacks_executed": [], "bootstrap_resamples": 0},
              "method": {"words": "len(text.split()), exact ECDF; all observations retained with no bins or truncation",
                         "axis": "ECDF uses shared log10 word-count axis/CDF[0,1]; forest uses shared symmetric linear accuracy-drop-contrast axis",
                         "intervals": "Use saved pointwise/familywise intervals verbatim; separate 12-contrast family per study",
                         "figure_gate": "Plots describe saved evidence; completed analysis does not replace study Gate acceptance"}}
    with output.open("x"):
        pass
    try:
        _require(math.isfinite(width) and width > 0, "Width must be positive")
        _require(figure in ("ecdf", "contrasts", "all"), "Unknown requested figure")
        if figure in ("contrasts", "all"):
            _require(p3 is not None and raid is not None, "Both real --p3 and --raid analyzed JSONs are required; no placeholder forest is produced")
            studies = [load_contrasts(p3), load_contrasts(raid)]
            record["contrast_sources"] = studies
            record["acceptance_context"] = load_contrast_acceptance(p3_gate, raid_acceptance, p3, raid)
        record["provenance"] = audit._provenance()
        record["provenance"]["script_sha256"] = audit._hash(__file__)
        record["provenance"]["helper_sources"] = [file_info(p) for p in (Path(figstyle.__file__), Path(audit.__file__), ROOT / "humanizer_bench/_jsonl.py", ROOT / "humanizer_bench/datasets/saved.py")]
        record["plot_runtime"] = {"python_executable": sys.executable,
                                   "process_pythonpath": os.environ.get("PYTHONPATH"), "process_mplconfigdir": os.environ.get("MPLCONFIGDIR"),
                                   "process_xdg_cache_home": os.environ.get("XDG_CACHE_HOME"),
                                   "project_environment_modified": False, "pip_download_report": file_info(RUNTIME_REPORT),
                                   "packages": {}}
        report = json.loads(RUNTIME_REPORT.read_bytes())
        record["plot_runtime"]["downloads"] = [{"name": i["metadata"]["name"], "version": i["metadata"]["version"], "download_info": i["download_info"]} for i in report["install"]]
        for name in ("matplotlib", "numpy", "pillow", "contourpy", "fonttools", "kiwisolver", "cycler", "packaging", "pyparsing", "python-dateutil", "tzdata"):
            try:
                record["plot_runtime"]["packages"][name] = version(name)
            except PackageNotFoundError:
                record["plot_runtime"]["packages"][name] = None
        figstyle.apply_style(width)
        import matplotlib
        record["plot_runtime"].update(matplotlib_path=matplotlib.__file__, matplotlib_backend=matplotlib.get_backend())
        paths = []
        if figure in ("ecdf", "all"):
            panels, sources = load_lengths()
            record["length_sources"] = sources
            record["length_distributions"] = {title: _describe(rows) for title, rows in panels}
            print(json.dumps(record["length_distributions"], ensure_ascii=False, indent=2))
            paths += draw_lengths(panels, Path(figures_dir) / f"word_count_ecdf_{stamp}", width)
        if figure in ("contrasts", "all"):
            paths += draw_contrasts(studies, Path(figures_dir) / f"detector_drop_contrasts_{stamp}", width)
        record["outputs"] = [file_info(path) for path in paths]
        record["style"] = {"font": "STIXGeneral with DejaVu Serif fallback; no external TeX", "dpi": 300,
                           "colors": figstyle.COLORS, "markers": figstyle.MARKERS, "background_grid": False,
                           "legend": "shared and frameless", "inspection": "PNG requires separate visual inspection"}
        record["status"] = "completed"
    except Exception as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        record.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter() - clock)
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(f"Figure manifest: {output}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figure", choices=("ecdf", "contrasts", "all"), default="ecdf")
    parser.add_argument("--p3", type=Path)
    parser.add_argument("--raid", type=Path)
    parser.add_argument("--p3-gate", type=Path)
    parser.add_argument("--raid-acceptance", type=Path)
    parser.add_argument("--width-inches", type=float, default=7.0)
    args = parser.parse_args()
    render(figure=args.figure, p3=args.p3, raid=args.raid, p3_gate=args.p3_gate,
           raid_acceptance=args.raid_acceptance, width=args.width_inches)
