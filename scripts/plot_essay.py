"""Render validated essay archives; no inference or confidence-interval resampling."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import time
import traceback

from humanizer_bench._jsonl import iter_jsonl
from scripts import figstyle

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(analysis_path, validation_path):
    now, clock = datetime.now(timezone.utc), time.perf_counter()
    stamp = now.strftime("%Y%m%d-%H%M%S-%f")
    report_path = ROOT/f"results/asap2-text_two-generators_figures_{stamp}.json"
    report = {"kind": "archive_only_essay_figures", "status": "running", "utc_timestamp": now.isoformat(),
              "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "sources": {"analysis": {"path": str(analysis_path), "sha256": sha(analysis_path)},
                          "validation": {"path": str(validation_path), "sha256": sha(validation_path)}},
              "producer_sha256": sha(__file__), "outputs": [],
              "process_pythonpath": os.environ.get("PYTHONPATH"),
              "process_mplconfigdir": os.environ.get("MPLCONFIGDIR")}
    try:
        analysis = json.loads(Path(analysis_path).read_text(encoding="utf-8"))
        gate = json.loads(Path(validation_path).read_text(encoding="utf-8"))
        if gate["status"] != "passed" or gate["analysis"]["sha256"] != sha(analysis_path):
            raise ValueError("Figure source lacks matching passed archive validation")
        figstyle.apply_style()
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D
        cells = {(r["generator"], r["detector_index"], r["attack_index"]): r for r in analysis["cells"]}
        fig, axes = plt.subplots(1, 2, figsize=(7, 3.9))
        fig.subplots_adjust(left=.13, right=.985, bottom=.27, top=.78, wspace=.48)
        for d, ax in enumerate(axes):
            for model, color, marker, offset in zip(("qwen", "mistral"), figstyle.COLORS, figstyle.MARKERS, (.12, -.12)):
                for y, a in zip((2, 1, 0), (None, 0, 1)):
                    cell = cells[model, d, a]
                    value, (lo, hi) = cell["tpr"], cell["tpr_wilson_95"]
                    ax.errorbar(value, y+offset, xerr=[[max(0, value-lo)], [max(0, hi-value)]],
                                fmt=marker, color=color, ms=4.5, capsize=2, lw=1)
            cell = cells["qwen", d, None]
            value, (lo, hi) = cell["fpr"], cell["fpr_wilson_95"]
            ax.errorbar(value, 3, xerr=[[max(0, value-lo)], [max(0, hi-value)]],
                        fmt="D", color="#333333", ms=4.5, capsize=2, lw=1)
            ax.set(xlim=(-.03, 1.03), ylim=(-.45, 3.45), xticks=[0, .25, .5, .75, 1],
                   yticks=[3, 2, 1, 0], yticklabels=["Human FPR", "AI recall:\nclean", "AI recall:\nmerge", "AI recall:\nrewrite"],
                   xlabel="Rate at the fixed decision threshold")
            ax.xaxis.grid(True, color="#dddddd", linewidth=.4)
            figstyle.panel_title(ax, ("Fast-DetectGPT variant", "HC3 RoBERTa")[d]+"\n(full-text character mean)")
        handles = [Line2D([], [], color=figstyle.COLORS[0], marker="o", ls="", label="Qwen3-8B output"),
                   Line2D([], [], color=figstyle.COLORS[1], marker="^", ls="", label="Mistral7B output"),
                   Line2D([], [], color="#333333", marker="D", ls="", label="Shared human reference")]
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5, .105), ncol=3)
        fig.text(.02, .035, "Wilson 95% intervals; one task, 30 texts per source. Controls have documented quality limits.", fontsize=8)
        figstyle.panel_letters(fig, axes)
        paths = figstyle.save(fig, ROOT/f"paper/figures/essay_rates_{stamp}")
        plt.close(fig)
        fig, ax = plt.subplots(figsize=(7, 3.4))
        fig.subplots_adjust(left=.1, right=.98, bottom=.23, top=.9)
        lengths = {}
        for model in ("qwen", "mistral"):
            source = analysis["sources"][model]["effective_config"]["dataset"]["params"]
            path = Path(source["path"])
            if sha(path) != source["sha256"]:
                raise ValueError("Frozen figure corpus hash differs")
            rows = list(iter_jsonl(path.read_bytes()))
            lengths[model] = [len(r["text"].split()) for r in rows if r["label"] == 1]
            if "human" not in lengths:
                lengths["human"] = [len(r["text"].split()) for r in rows if r["label"] == 0]
        for key, color, label, style in (("human", "#333333", "Human reference", "-"),
                                         ("qwen", figstyle.COLORS[0], "Qwen3-8B", "--"),
                                         ("mistral", figstyle.COLORS[1], "Mistral7B", "-.")):
            counts, cumulative, xs, ys = Counter(lengths[key]), 0, [0], [0]
            for x in sorted(counts):
                cumulative += counts[x];xs.append(x);ys.append(cumulative/len(lengths[key]))
            ax.step(xs, ys, where="post", label=label, color=color, ls=style, lw=1.5)
        ax.set(xlabel="Whitespace-delimited word count (clean text)", ylabel="Empirical cumulative proportion", ylim=(0, 1.03))
        ax.legend(loc="lower right")
        ax.set_title("Shared assignment and materials; length was not matched", pad=10)
        fig.text(.02, .035, "One held-out task. Each human essay is counted once; 30 human and 30 outputs per generator.", fontsize=8)
        paths += figstyle.save(fig, ROOT/f"paper/figures/essay_lengths_{stamp}")
        plt.close(fig)
        report.update(status="completed", outputs=[{"path": str(p.relative_to(ROOT)), "sha256": sha(p)} for p in paths],
                      matplotlib_version=importlib.metadata.version("matplotlib"),
                      scope="Archived rates/Wilson intervals and exact clean-text length ECDFs; no model or bootstrap executed; draft 7-inch width")
    except BaseException as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        report["wall_clock_seconds"] = time.perf_counter()-clock
        report_path.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("analysis", type=Path)
    parser.add_argument("validation", type=Path)
    args = parser.parse_args()
    print(render(args.analysis, args.validation))
