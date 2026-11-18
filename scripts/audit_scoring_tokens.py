"""Audit detector input visibility from full archived texts, without scoring.

This concerns the 512-token detector context, not an attack generator's input or
output limits. No score archive or effect metric is opened. The pinned Rust GPT2
backend avoids model-framework imports, and all rows must match independently
archived AutoTokenizer complete/capped token-ID hashes.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.datasets.saved import SavedCorpusDataset
from scripts import analyze_p1 as p1

WORD = re.compile(r"[A-Za-z']+")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _path(path):
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def info(path):
    path = _path(path)
    return {"path": str(path.resolve()), "sha256": _sha(path.read_bytes()), "bytes": path.stat().st_size}


def token_lengths(full_input_tokens, cap):
    require(type(full_input_tokens) is int and full_input_tokens >= 0 and type(cap) is int and cap >= 2,
            "Token count must be nonnegative and cap at least two")
    used = min(full_input_tokens, cap)
    full_positions, used_positions = max(full_input_tokens - 1, 0), max(used - 1, 0)
    return {"full_input_tokens": full_input_tokens, "used_input_tokens": used,
            "exactly_at_input_cap": full_input_tokens == cap, "truncated": full_input_tokens > cap,
            "at_potential_scoring_cap": full_input_tokens >= cap,
            "lost_input_tokens": full_input_tokens - used,
            "full_predictable_positions": full_positions, "potential_scored_positions": used_positions,
            "retained_input_token_fraction": used / full_input_tokens if full_input_tokens else None,
            "retained_scored_position_fraction": used_positions / full_positions if full_positions else None}


def read_rewrites(path, expected_sha256):
    raw = _path(path).read_bytes()
    require(_sha(raw) == expected_sha256, "Rewrite SHA256 differs from independently audited archive")
    return list(iter_jsonl(raw))


def assemble_conditions(corpus, rewrites, attacks):
    names = [spec["name"] for spec in attacks]
    require(len(set(names)) == len(names) and "clean" not in names, "Attack names must be unique")
    require(all(row["row_id"] == i for i, row in enumerate(corpus)), "Corpus row IDs are not sequential")
    ai_ids = {r["row_id"] for r in corpus if r["label"] == 1}
    indexed = {}
    for row in rewrites:
        a, i = row["attack_index"], row["row_id"]
        require(type(a) is int and a in range(len(attacks)) and type(i) is int and i in ai_ids,
                "Invalid AI rewrite condition/example")
        require((a, i) not in indexed, "Duplicate rewrite condition/example")
        clean = corpus[i]
        require(row["attack"] == names[a] and type(row["label"]) is int and row["label"] == 1
                and row["source"] == clean["source"], "Rewrite label/source/name identity differs")
        require(row["clean_text"] == clean["text"] and row["clean_sha256"] == clean["text_sha256"],
                "Rewrite clean identity differs")
        require(_sha(row["text"].encode()) == row["text_sha256"], "Rewrite text hash differs")
        indexed[a, i] = row
    require(set(indexed) == {(a, i) for a in range(len(attacks)) for i in ai_ids}, "Incomplete rewrite grid")
    conditions = {"clean": corpus}
    for a, name in enumerate(names):
        conditions[name] = [dict(base, text=indexed[a, base["row_id"]]["text"],
                                 text_sha256=indexed[a, base["row_id"]]["text_sha256"])
                            if base["label"] == 1 else base for base in corpus]
    return conditions


def summarize(rows, cap):
    def distribution(key):
        values = [r[key] for r in rows if r[key] is not None]
        return {"n": len(values), "min": min(values), "q1": p1._quantile(values, .25),
                "median": p1._quantile(values, .5), "q3": p1._quantile(values, .75), "max": max(values),
                "mean": sum(values) / len(values)} if values else {"n": 0}
    total_input = sum(r["full_input_tokens"] for r in rows)
    total_positions = sum(r["full_predictable_positions"] for r in rows)
    return {"n": len(rows), "input_cap": cap, "full_input_tokens": distribution("full_input_tokens"),
            "used_input_tokens": distribution("used_input_tokens"),
            "over_512_count": sum(r["full_input_tokens"] > 512 for r in rows),
            "exactly_512_count": sum(r["full_input_tokens"] == 512 for r in rows),
            "truncated_count": sum(r["truncated"] for r in rows),
            "truncated_fraction": sum(r["truncated"] for r in rows) / len(rows),
            "at_potential_scoring_cap_count": sum(r["at_potential_scoring_cap"] for r in rows),
            "at_potential_scoring_cap_fraction": sum(r["at_potential_scoring_cap"] for r in rows) / len(rows),
            "shared_word_guard_pass_count": sum(r["passes_shared_word_guard"] for r in rows),
            "lost_input_tokens_total": sum(r["lost_input_tokens"] for r in rows),
            "retained_input_token_fraction_token_weighted": sum(r["used_input_tokens"] for r in rows) / total_input if total_input else None,
            "retained_scored_position_fraction_position_weighted": sum(r["potential_scored_positions"] for r in rows) / total_positions if total_positions else None,
            "retained_scored_position_fraction_per_row": distribution("retained_scored_position_fraction")}


def verify_reference_rows(actual, reference):
    require(len(actual) == len(reference), "AutoTokenizer reference coverage differs")
    fields = ("condition", "attack_index", "row_id", "label", "source", "text_sha256",
              "full_input_tokens", "used_input_tokens", "full_token_ids_sha256", "capped_token_ids_sha256")
    for new, old in zip(actual, reference):
        require(all(new[field] == old[field] for field in fields), "Rust/AutoTokenizer identity or token-ID hash mismatch")
    return len(actual)


def _model_settings(config):
    selected = {d["name"]: d.get("params", {}) for d in config["detectors"] if d["name"] in ("perplexity", "fast_detect_gpt")}
    require(set(selected) == {"perplexity", "fast_detect_gpt"}, "Both detector configurations are required")
    settings = [(p.get("model_name", "distilbert/distilgpt2"), p.get("revision")) for p in selected.values()]
    require(len(set(settings)) == 1 and re.fullmatch(r"[0-9a-f]{40}", settings[0][1] or ""), "Both tokenizers must share one immutable revision")
    cap = selected["fast_detect_gpt"].get("max_length", 512)
    require(cap == 512, "This audit requires the shared frozen 512-token detector cap")
    return settings[0][0], settings[0][1], cap


def audit(config_path, rewrites_path, rewrite_sha256, *, auto_tokenizer_reference, import_diagnosis,
          registration=None, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    config_path, rewrites_path = _path(config_path), _path(rewrites_path)
    config = json.loads(config_path.read_bytes())
    stem = f"{config['dataset']['name']}_perplexity+fast_detect_gpt_scoring-token-audit_" + started.strftime("%Y%m%d-%H%M%S-%f")
    output, sidecar = Path(results_dir) / (stem + ".json"), Path(results_dir) / (stem + ".tokens.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat(),
              "scope": "Detector input visibility only, not generation-input/output truncation; no score archive/effect metric read, no model forward or attack regeneration",
              "config": config, "sources": {"config": info(config_path)}, "provenance": p1._provenance(),
              "method": {"input_tokens": "Complete pinned tokenizers.Tokenizer GPT2 backend encoding, add_special_tokens=True; explicit right truncation for capped encoding; every full/capped ID hash compared with the saved AutoTokenizer encoding of the same row",
                         "context": "Both model detectors use at most512 input tokens, hence at most511 next-token positions; heuristic uses full text and has no GPT2 context cap",
                         "cap_distinction": "full==512 reaches cap without truncation; full>512 actually loses input. A saved scored_tokens=511 alone cannot distinguish them",
                         "retained_fraction": "min(max(full_tokens-1,0),511)/max(full_tokens-1,0); undefined for fewer than2 tokens; both row distribution and pooled-position weighting reported",
                         "short_text_guard": "Both detectors require >=5 regex [A-Za-z']+ spans before model loading. Lengths reported for all texts regardless; potential positions do not assert actual scoring/abstention",
                         "text_policy": "No normalization, trimming, filtering, selection or mutation; physical-LF JSONL parsing preserves embedded Unicode separators",
                         "bootstrap": "none", "seed": config.get("seed"), "threshold": config.get("threshold")}}
    with output.open("x"):
        pass
    try:
        model_name, revision, cap = _model_settings(config)
        corpus_params = config["dataset"]["params"]
        corpus_path = _path(corpus_params["path"])
        examples = list(SavedCorpusDataset(str(corpus_path), corpus_params["sha256"]))
        corpus = list(iter_jsonl(corpus_path.read_bytes()))
        require(len(examples) == len(corpus), "Corpus coverage mismatch")
        record["sources"]["corpus"] = info(corpus_path)
        semantic_digest = hashlib.sha256()
        for row in corpus:
            example = {field: row[field] for field in ("text", "label", "source")}
            semantic_digest.update((json.dumps(example, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
        record["corpus"] = {"n": len(corpus), "counts_by_label": dict(Counter(str(r["label"]) for r in corpus)),
                            "counts_by_source": dict(Counter(r["source"] for r in corpus)), "semantic_sha256": semantic_digest.hexdigest()}
        if registration:
            registration_path = _path(registration)
            frozen = json.loads(registration_path.read_bytes())
            require(frozen["status"] == "frozen" and frozen["config"]["sha256"] == info(config_path)["sha256"]
                    and frozen["corpus"]["sha256"] == corpus_params["sha256"], "Registration/config/corpus binding mismatch")
            record["sources"]["registration"] = info(registration_path)
        rewrites = read_rewrites(rewrites_path, rewrite_sha256)
        conditions = assemble_conditions(corpus, rewrites, config["attacks"])
        record["sources"]["rewrites"] = dict(info(rewrites_path), complete=True, row_count=len(rewrites))
        require(not any(name in sys.modules for name in ("torch", "mlx", "mlx.core", "mlx_lm")), "Fresh tokenizer-only process required")
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
        files = {filename: info(hf_hub_download(model_name, filename, revision=revision, local_files_only=True)) for filename in
                 ("config.json", "tokenizer_config.json", "tokenizer.json", "vocab.json", "merges.txt")}
        require(json.loads(Path(files["config.json"]["path"]).read_bytes())["model_type"] == "gpt2", "Only the verified GPT2 tokenizer wrapper is supported")
        tokenizer = Tokenizer.from_file(files["tokenizer.json"]["path"])
        tokenizer.no_padding()
        record["tokenizer"] = {"model_id": model_name, "revision": revision, "local_files_only": True,
                                "class": "tokenizers.Tokenizer", "detector_wrapper": "transformers.AutoTokenizer",
                                "truncation_side": "right", "model_max_length": json.loads(Path(files["tokenizer_config.json"]["path"]).read_bytes())["model_max_length"],
                                "input_cap": cap, "files": files, "add_special_tokens": True,
                                "source_backend_file_sha256": files["tokenizer.json"]["sha256"]}
        record["provenance"]["script_sha256"] = info(__file__)["sha256"]
        record["provenance"]["sources"] = [info(ROOT / p) for p in ("humanizer_bench/_jsonl.py", "humanizer_bench/datasets/saved.py", "humanizer_bench/detectors/perplexity.py", "humanizer_bench/detectors/fast_detect_gpt.py")]
        cache, all_rows = {}, []
        with sidecar.open("x") as stream:
            for condition_index, (condition, rows) in enumerate(conditions.items()):
                for base in rows:
                    text, key = base["text"], base["text_sha256"]
                    if key not in cache:
                        tokenizer.no_truncation()
                        full = tokenizer.encode(text, add_special_tokens=True).ids
                        tokenizer.enable_truncation(max_length=cap, direction="right")
                        used = tokenizer.encode(text, add_special_tokens=True).ids
                        require(used == full[:cap], "Actual capped tokenization differs from complete prefix")
                        cache[key] = dict(token_lengths(len(full), cap),
                                          full_token_ids_sha256=_sha(json.dumps(full, separators=(",", ":")).encode()),
                                          capped_token_ids_sha256=_sha(json.dumps(used, separators=(",", ":")).encode()))
                    row = {"condition": condition, "attack_index": condition_index - 1 if condition_index else None,
                           **{name: base.get(name) for name in ("row_id", "pair_id", "fold", "domain", "source_id", "label", "source", "text_sha256")},
                           "characters": len(text), "whitespace_words": len(text.split()),
                           "passes_shared_word_guard": len(WORD.findall(text)) >= 5, **cache[key]}
                    stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                    all_rows.append(row)
                stream.flush()
        record["by_condition_and_label"] = {condition: {str(label): summarize([r for r in all_rows if r["condition"] == condition and r["label"] == label], cap)
                                                                       for label in (0, 1)} for condition in conditions}
        record["token_lengths_artifact"] = dict(info(sidecar), row_count=len(all_rows), expected_rows=len(corpus) * len(conditions), complete=True)
        reference_path = _path(auto_tokenizer_reference)
        reference_summary = json.loads(reference_path.read_bytes())
        require(reference_summary["status"] == "failed" and reference_summary["error"]["message"] == "Model framework was unexpectedly imported",
                "Reference must preserve the diagnosed AutoTokenizer import-guard failure")
        require(reference_summary["sources"]["config"]["sha256"] == info(config_path)["sha256"]
                and reference_summary["sources"]["corpus"]["sha256"] == corpus_params["sha256"]
                and reference_summary["sources"]["rewrites"]["sha256"] == rewrite_sha256,
                "AutoTokenizer reference source binding differs")
        reference_artifact = reference_summary["token_lengths_artifact"]
        reference_data = _path(reference_artifact["path"]).read_bytes()
        require(_sha(reference_data) == reference_artifact["sha256"], "AutoTokenizer reference sidecar hash differs")
        matched = verify_reference_rows(all_rows, list(iter_jsonl(reference_data)))
        record["auto_tokenizer_equivalence"] = {"all_rows_passed": True, "rows_compared": matched,
            "fields": "condition/index/row/label/source/textSHA/full+used token counts/full+capped token-ID SHA256",
            "reference_summary": info(reference_path), "reference_artifact": info(reference_artifact["path"]),
            "reference_status": "failed solely at model-framework import guard after all rows were tokenized; no model was constructed or run",
            "import_diagnosis": info(import_diagnosis),
            "isolation_fix": "Transformers5.20.2 AutoTokenizer transitively imports torch through generation/logits_process.py; legacy USE_TORCH=0 is ineffective. Pinned Rust tokenizer backend plus complete per-row ID equivalence avoids the import without deleting the strict guard"}
        require(info(rewrites_path)["sha256"] == rewrite_sha256 and info(corpus_path)["sha256"] == corpus_params["sha256"], "Input archive changed during audit")
        require(not any(name in sys.modules for name in ("torch", "mlx", "mlx.core", "mlx_lm")), "Model framework was unexpectedly imported")
        record["tokenizer_runtime"] = {"frameworks_imported": [], "model_forwards": 0, "generations": 0,
                                        "transformers": p1.version("transformers"), "tokenizers": p1.version("tokenizers"),
                                        "environment_modified": False, "isolation": "Pinned Rust tokenizer only; transformers module not imported",
                                        "unique_texts_tokenized": len(cache)}
        record.update(status="completed", validation_passed=True)
    except Exception as error:
        record.update(status="failed", validation_passed=False, error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        if sidecar.exists():
            record["token_lengths_artifact"] = dict(info(sidecar), complete=False)
        raise
    finally:
        record.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter() - clock)
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--rewrites", required=True, type=Path)
    parser.add_argument("--rewrite-sha256", required=True)
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--auto-tokenizer-reference", required=True, type=Path)
    parser.add_argument("--import-diagnosis", required=True, type=Path)
    args = parser.parse_args()
    audit(args.config, args.rewrites, args.rewrite_sha256, registration=args.registration,
          auto_tokenizer_reference=args.auto_tokenizer_reference, import_diagnosis=args.import_diagnosis)
