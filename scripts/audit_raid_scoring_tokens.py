"""RAID-only detector-window audit in two independent tokenizer processes.

No detector scores are read. AutoTokenizer's transitive framework imports are
permitted and recorded in its reference process; the Rust process retains strict
framework isolation. Neither process constructs a model or loads model weights.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humanizer_bench._jsonl import iter_jsonl
from humanizer_bench.datasets.saved import SavedCorpusDataset
from scripts import audit_scoring_tokens as common

PYTHON = ROOT / ".venv/bin/python"
FRAMEWORKS = ("torch", "mlx", "mlx.core", "mlx_lm")


def check_frameworks(backend, imported):
    common.require(backend in ("auto", "rust"), "Unknown tokenizer backend")
    if backend == "rust":
        common.require(not imported, "Rust tokenizer process imported a model framework")


def load_inputs(config_path, registration_path, rewrites_path, rewrite_sha):
    config_path, registration_path = common._path(config_path), common._path(registration_path)
    config, registration = [json.loads(p.read_bytes()) for p in (config_path, registration_path)]
    common.require(registration["study"] == "RAID" and registration["status"] == "frozen", "Frozen RAID registration required")
    common.require(common.info(config_path)["sha256"] == registration["config"]["sha256"], "Frozen config differs")
    params = config["dataset"]["params"]
    corpus_path = common._path(params["path"])
    common.require(params["sha256"] == registration["corpus"]["sha256"], "Frozen corpus pin differs")
    examples = list(SavedCorpusDataset(str(corpus_path), params["sha256"]))
    corpus = list(iter_jsonl(corpus_path.read_bytes()))
    common.require(len(corpus) == len(examples) == 1000 and Counter(r["label"] for r in corpus) == {0: 500, 1: 500}, "RAID must retain1000 rows/500 per label")
    pairs = defaultdict(list)
    for row in corpus:
        pairs[row["pair_id"]].append(row)
    common.require(len(pairs) == 500 and all(len(pair) == 2 and {r["label"] for r in pair} == {0, 1}
                   and len({(r["domain"], r["source_id"], r["fold"]) for r in pair}) == 1 for pair in pairs.values()), "Source pair identities differ")
    common.require(Counter((r["domain"], r["label"]) for r in corpus) == {(d, y): 250 for d in ("news", "reviews") for y in (0, 1)}, "Frozen domain allocation differs")
    rewrites = common.read_rewrites(rewrites_path, rewrite_sha)
    common.require(len(config["attacks"]) == 4 and len(rewrites) == 2000, "Complete four-control2000 rewrite archive required")
    conditions = common.assemble_conditions(corpus, rewrites, config["attacks"])
    return config, conditions, {"config": common.info(config_path), "registration": common.info(registration_path),
                                "corpus": common.info(corpus_path), "rewrites": dict(common.info(rewrites_path), row_count=2000, complete=True)}


def token_rows(conditions, encode_pair, cap):
    cache = {}
    for condition_index, (condition, rows) in enumerate(conditions.items()):
        for base in rows:
            text, key = base["text"], base["text_sha256"]
            if key not in cache:
                full, used = encode_pair(text)
                common.require(used == full[:cap], "Capped tokenization differs from complete prefix")
                cache[key] = dict(common.token_lengths(len(full), cap),
                                  full_token_ids_sha256=common._sha(json.dumps(full, separators=(",", ":")).encode()),
                                  capped_token_ids_sha256=common._sha(json.dumps(used, separators=(",", ":")).encode()))
            yield {"condition": condition, "attack_index": condition_index - 1 if condition_index else None,
                   **{name: base.get(name) for name in ("row_id", "pair_id", "fold", "domain", "source_id", "label", "source", "text_sha256")},
                   "characters": len(text), "whitespace_words": len(text.split()),
                   "passes_shared_word_guard": len(common.WORD.findall(text)) >= 5, **cache[key]}


def _load_tokenizer(backend, model_name, revision, cap):
    check_frameworks(backend, [name for name in FRAMEWORKS if name in sys.modules])
    from huggingface_hub import hf_hub_download
    files = {name: common.info(hf_hub_download(model_name, name, revision=revision, local_files_only=True))
             for name in ("config.json", "tokenizer_config.json", "tokenizer.json", "vocab.json", "merges.txt")}
    common.require(json.loads(Path(files["config.json"]["path"]).read_bytes())["model_type"] == "gpt2", "GPT2 tokenizer required")
    if backend == "auto":
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(model_name, revision=revision, local_files_only=True)
        common.require(tokenizer.truncation_side == "right", "Right truncation required")
        def encode(text):
            options = {"return_attention_mask": False, "return_token_type_ids": False, "add_special_tokens": True}
            return (tokenizer(text, truncation=False, **options)["input_ids"],
                    tokenizer(text, truncation=True, max_length=cap, **options)["input_ids"])
        tokenizer_class = type(tokenizer).__name__
    else:
        from tokenizers import Tokenizer
        tokenizer = Tokenizer.from_file(files["tokenizer.json"]["path"])
        tokenizer.no_padding()
        def encode(text):
            tokenizer.no_truncation()
            full = tokenizer.encode(text, add_special_tokens=True).ids
            tokenizer.enable_truncation(max_length=cap, direction="right")
            return full, tokenizer.encode(text, add_special_tokens=True).ids
        tokenizer_class = "tokenizers.Tokenizer"
    return encode, {"backend": backend, "class": tokenizer_class, "model_id": model_name, "revision": revision,
                    "local_files_only": True, "input_cap": cap, "add_special_tokens": True,
                    "truncation_side": "right", "files": files}


def worker(backend, config_path, registration_path, rewrites_path, rewrite_sha, output):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output, sidecar = Path(output), Path(output).with_suffix(".tokens.jsonl")
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat(), "backend": backend,
              "scope": "Tokenizer APIs only; no model construction, model weights, forward, generation or score file reads",
              "framework_import_policy": "AutoTokenizer transitive imports allowed and recorded" if backend == "auto" else "Strictly no model framework imported"}
    with output.open("x"):
        pass
    try:
        config, conditions, sources = load_inputs(config_path, registration_path, rewrites_path, rewrite_sha)
        record.update(config=config, sources=sources, provenance=common.p1._provenance())
        record["provenance"]["script_sha256"] = common.info(__file__)["sha256"]
        record["provenance"]["helper_sha256"] = common.info(common.__file__)["sha256"]
        model_name, revision, cap = common._model_settings(config)
        encode, record["tokenizer"] = _load_tokenizer(backend, model_name, revision, cap)
        count = 0
        with sidecar.open("x") as stream:
            for row in token_rows(conditions, encode, cap):
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                count += 1
        common.require(count == 5000, "Worker must retain all5000 observations")
        imported = [name for name in FRAMEWORKS if name in sys.modules]
        check_frameworks(backend, imported)
        record["runtime"] = {"frameworks_imported": imported, "transformers_module_imported": "transformers" in sys.modules,
                             "python_executable": sys.executable, "transformers": common.p1.version("transformers"),
                             "tokenizers": common.p1.version("tokenizers"), "model_forwards": 0, "generations": 0,
                             "environment_modified": False}
        for name in ("config", "registration", "corpus", "rewrites"):
            common.require(common.info(sources[name]["path"])["sha256"] == sources[name]["sha256"], "Input changed during tokenization")
        record.update(status="completed", validation_passed=True,
                      token_lengths_artifact=dict(common.info(sidecar), row_count=count, complete=True))
    except Exception as error:
        record.update(status="failed", validation_passed=False, error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        if sidecar.exists():
            record["token_lengths_artifact"] = dict(common.info(sidecar), complete=False)
        raise
    finally:
        record.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter() - clock)
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(output)


def audit(config_path, registration_path, rewrites_path, rewrite_sha, *, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    stem = "raid-source-paired_perplexity+fast_detect_gpt_scoring-token-audit_" + started.strftime("%Y%m%d-%H%M%S-%f")
    output = Path(results_dir) / (stem + ".json")
    output.parent.mkdir(parents=True, exist_ok=True)
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat(), "study": "RAID",
              "scope": "Archived detector-window visibility only; no score archive/effect metrics, model forward, attack regeneration or inference",
              "provenance": common.p1._provenance(),
              "method": {"conditions": "clean plus four independent controls; human text unchanged; no normalization/filtering",
                         "tokenization": "Local pinned GPT2 AutoTokenizer and Rust tokenizers in separate fresh processes; every RAID row identity and complete/capped ID hash compared",
                         "context": "512 input tokens, at most511 next-token positions for perplexity and Fast-DetectGPT only; heuristic reads full text",
                         "cap": "full>512 is actual detector-input truncation; full==512 is at cap without truncation; neither is inferred from saved scored_tokens",
                         "retained_positions": "min(max(full_tokens-1,0),511)/max(full_tokens-1,0), undefined if denominator0; pooled-position weighting and row distribution reported",
                         "guard_scope": "Potential positions only; shared minimum5 ASCII regex-word guard separately recorded, actual model scoring/abstention not inferred",
                         "not_generation_audit": "No claim about attack model input/output caps or semantic quality",
                         "stratification": "news/reviews summaries descriptive only; no statistical testing or bootstrap",
                         "prior_study_boundary": "P3 token equivalence is background only; current result verifies RAID's own5000 observations"}}
    with output.open("x"):
        pass
    try:
        config, conditions, sources = load_inputs(config_path, registration_path, rewrites_path, rewrite_sha)
        record.update(config=config, sources=sources, seed=config.get("seed"), threshold=config.get("threshold"))
        record["provenance"]["script_sha256"] = common.info(__file__)["sha256"]
        record["provenance"]["source_files"] = [common.info(path) for path in (Path(common.__file__), ROOT / "humanizer_bench/_jsonl.py", ROOT / "humanizer_bench/datasets/saved.py", ROOT / "humanizer_bench/detectors/perplexity.py", ROOT / "humanizer_bench/detectors/fast_detect_gpt.py")]
        workers, rows = {}, {}
        for backend in ("auto", "rust"):
            worker_output = output.with_name(output.stem + f".{backend}.json")
            log = output.with_name(output.stem + f".{backend}.log")
            command = [str(PYTHON), str(Path(__file__).resolve()), "--worker", backend, "--config", str(common._path(config_path)),
                       "--registration", str(common._path(registration_path)), "--rewrites", str(common._path(rewrites_path)),
                       "--rewrite-sha256", rewrite_sha, "--output", str(worker_output)]
            with log.open("x") as stream:
                result = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, text=True)
            workers[backend] = {"command": command, "returncode": result.returncode, "log": common.info(log),
                                "summary": common.info(worker_output) if worker_output.exists() else None}
            record["workers"] = workers
            common.require(result.returncode == 0, f"{backend} tokenizer worker failed; see saved log")
            data = json.loads(worker_output.read_bytes())
            common.require(data["status"] == "completed" and data["validation_passed"], "Worker did not validate")
            workers[backend].update(tokenizer=data["tokenizer"], runtime=data["runtime"], token_lengths_artifact=data["token_lengths_artifact"])
            artifact = data["token_lengths_artifact"]
            common.require(common.info(artifact["path"])["sha256"] == artifact["sha256"], "Worker sidecar hash differs")
            rows[backend] = list(iter_jsonl(Path(artifact["path"]).read_bytes()))
        common.require(len(rows["auto"]) == len(rows["rust"]) == 5000, "Current RAID observation coverage differs")
        compared = common.verify_reference_rows(rows["rust"], rows["auto"])
        common.require(rows["rust"] == rows["auto"], "Derived metadata or length counts differ across backends")
        record["auto_tokenizer_equivalence"] = {"study": "RAID", "rows_compared": compared, "all_rows_passed": True,
            "complete_and_capped_token_ID_hashes": True, "all_saved_metadata_exactly_equal": True, "same_prior_P3_rows_reused": False}
        cap = 512
        selected = rows["rust"]
        record["by_condition_and_label"] = {condition: {str(label): common.summarize([r for r in selected if r["condition"] == condition and r["label"] == label], cap) for label in (0, 1)} for condition in conditions}
        record["by_domain"] = {domain: {condition: {str(label): common.summarize([r for r in selected if r["condition"] == condition and r["label"] == label and r["domain"] == domain], cap) for label in (0, 1)} for condition in conditions} for domain in ("news", "reviews")}
        record["corpus"] = {"n": 1000, "n_source_pairs": 500, "counts_by_label": {"0": 500, "1": 500},
                             "observations": 5000, "domain_label_allocation": "250 per domain per label; repeated across5conditions"}
        for source in sources.values():
            common.require(common.info(source["path"])["sha256"] == source["sha256"], "Source changed during audit")
        record.update(status="completed", validation_passed=True)
    except Exception as error:
        record.update(status="failed", validation_passed=False, error={"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        raise
    finally:
        record.update(finished_at_utc=datetime.now(timezone.utc).isoformat(), wall_seconds=time.perf_counter() - clock)
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--registration", required=True, type=Path)
    parser.add_argument("--rewrites", required=True, type=Path)
    parser.add_argument("--rewrite-sha256", required=True)
    parser.add_argument("--worker", choices=("auto", "rust"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.worker:
        if args.output is None:
            parser.error("--worker requires --output")
        worker(args.worker, args.config, args.registration, args.rewrites, args.rewrite_sha256, args.output)
    else:
        audit(args.config, args.registration, args.rewrites, args.rewrite_sha256)
