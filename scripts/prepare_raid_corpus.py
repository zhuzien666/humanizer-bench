"""Freeze the agreed small RAID source-paired transfer cohort; no model inference."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from humanizer_bench.datasets import Example, SavedCorpusDataset
from humanizer_bench._jsonl import iter_jsonl
from scripts.run_experiment import _corpus_info, _provenance

DOMAINS = ("news", "reviews")
AI_CONDITION = {"model": "gpt3", "decoding": "sampling", "repetition_penalty": "no", "attack": "none"}
EXCLUSION_SOURCES = {
    "results/hf-matched_length_none_20261117-2100.corpus.jsonl": "fd95845cf0c1062069642cefcd9e9d2afce391fbbd78fa86880aab5b5c2e2f1f",
    "results/hf-matched_fast_detect_gpt_clean_20261117-2155.development.corpus.jsonl": "0c6d3eaffc2121b8bdd27b1f6983b5129c2e7a60a4ed50dff26f988cfa35e969",
    "results/hf-matched_fast_detect_gpt_precision-diagnosis_20261117-2151.json": "847b80ee6ed1cbdde6d461bc8e99c3f2f08643202bae765910d0cfed6bea92c9",
    "results/hf-matched_fast_detect_gpt_author-validation_20261117-2152.json": "c431c1c6628d512f86104ea77acc1d81bf839b1b16f97ab5db33f27a5c530a42",
}


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _file_sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _valid_uuid(value):
    try:
        UUID(value)
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def collect_candidates(rows, overlap_hashes):
    """Census every input row; retain target human/AI rows, join only source UUIDs."""
    humans, machines, seen = defaultdict(list), defaultdict(list), set()
    totals, models, attacks, domains, conditions = Counter(), Counter(), Counter(), Counter(), Counter()
    duplicate_rows = []
    for ordinal, row in enumerate(rows):
        if None in row or not all(isinstance(v, str) for v in row.values()):
            raise ValueError(f"Malformed CSV record {ordinal}")
        totals["source_rows"] += 1
        models[row["model"]] += 1
        attacks[row["attack"]] += 1
        domains[row["domain"]] += 1
        conditions[tuple(row[k] for k in ("domain", "model", "decoding", "repetition_penalty", "attack"))] += 1
        if row["domain"] not in DOMAINS or row["attack"] != "none":
            continue
        human = row["model"] == "human"
        if not human and any(row[k] != v for k, v in AI_CONDITION.items()):
            continue
        totals["target_rows_before_exact_dedup"] += 1
        signature = _sha(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        if signature in seen:
            duplicate_rows.append({"csv_record_index": ordinal, "id": row["id"], "source_id": row["source_id"], "row_sha256": signature})
            continue
        seen.add(signature)
        (humans[row["id"]] if human else machines[row["source_id"]]).append(row)
    original_ids = Counter(row["id"] for group in (humans, machines) for values in group.values() for row in values)
    candidates, excluded = [], []
    for source_id in sorted(set(humans) | set(machines)):
        hs, ais = humans[source_id], machines[source_id]
        entry = {"source_id": source_id, "human_ids": [r["id"] for r in hs], "ai_ids": [r["id"] for r in ais]}
        reason = None
        if not hs:
            reason = "missing_human"
        elif len(hs) != 1:
            reason = "ambiguous_human"
        elif not ais:
            reason = "missing_ai"
        elif len(ais) != 1:
            reason = "ambiguous_ai"
        else:
            h, a = hs[0], ais[0]
            if original_ids[h["id"]] != 1 or original_ids[a["id"]] != 1:
                reason = "original_id_reused"
            elif not all(_valid_uuid(r[k]) for r in (h, a) for k in ("id", "source_id", "adv_source_id")):
                reason = "invalid_uuid"
            elif h["source_id"] != source_id or h["adv_source_id"] != source_id or a["source_id"] != h["id"] or a["adv_source_id"] != a["id"]:
                reason = "source_or_adv_self_link_mismatch"
            elif h["domain"] != a["domain"]:
                reason = "domain_mismatch"
            elif h["title"] != a["title"]:
                reason = "title_mismatch"
            elif not h["generation"].strip() or not a["generation"].strip():
                reason = "blank_text"
            elif h["generation"] == a["generation"]:
                reason = "identical_human_ai_text"
            elif any(_sha(r["generation"]) in overlap_hashes for r in (h, a)):
                reason = "prior_study_text_overlap"
            else:
                candidates.append({"source_id": source_id, "domain": h["domain"], "human": h, "ai": a,
                                   "human_text_sha256": _sha(h["generation"]), "ai_text_sha256": _sha(a["generation"]),
                                   "selection_hash": _sha("0\0" + h["domain"] + "\0" + source_id)})
        if reason:
            excluded.append(entry | {"reason": reason})
    audit = {"source_rows": totals["source_rows"], "source_counts_by_model": dict(models), "source_counts_by_attack": dict(attacks),
             "source_counts_by_domain": dict(domains),
             "source_condition_counts": [dict(zip(("domain", "model", "decoding", "repetition_penalty", "attack"), k)) | {"n": v} for k, v in sorted(conditions.items())],
             "target_rows_before_exact_dedup": totals["target_rows_before_exact_dedup"], "exact_duplicate_rows": len(duplicate_rows),
             "duplicate_row_records": duplicate_rows, "target_unique_human_source_ids": len(humans), "target_unique_ai_parent_ids": len(machines),
             "eligible_pairs_before_global_text_dedup": len(candidates), "eligible_pairs_by_domain": dict(Counter(p["domain"] for p in candidates)),
             "excluded_pairs": excluded, "exclusion_counts": dict(Counter(r["reason"] for r in excluded))}
    return candidates, audit


def select_cohort(candidates, *, per_domain=250):
    """Globally hash-rank pairs, enforce quotas and uniqueness across both labels/domains."""
    selected, rejected, counts, used = [], [], Counter(), {}
    for pair in sorted(candidates, key=lambda p: (p["selection_hash"], p["domain"], p["source_id"])):
        hashes = (pair["human_text_sha256"], pair["ai_text_sha256"])
        reason = "domain_quota_reached" if counts[pair["domain"]] >= per_domain else "duplicate_selected_text" if any(h in used for h in hashes) else None
        if reason:
            rejected.append({"source_id": pair["source_id"], "domain": pair["domain"], "selection_hash": pair["selection_hash"],
                             "reason": reason, "collides_with_selected_source_ids": sorted({used[h] for h in hashes if h in used})})
            continue
        selected.append(pair)
        counts[pair["domain"]] += 1
        used.update({h: pair["source_id"] for h in hashes})
    if any(counts[d] != per_domain for d in DOMAINS):
        raise ValueError(f"Insufficient unique source pairs after fixed rules: {dict(counts)}, need {per_domain} per domain")
    return selected, rejected


def freeze_rows(selected):
    output, ranks = [], Counter()
    for pair in selected:
        domain = pair["domain"]
        rank = ranks[domain]
        ranks[domain] += 1
        for label, original in ((0, pair["human"]), (1, pair["ai"])):
            text = original["generation"]
            output.append({"row_id": len(output), "label": label, "source": f"liamdugan/raid:{domain}:{original['model']}",
                           "text": text, "text_sha256": _sha(text), "pair_id": f"raid:{domain}:{pair['source_id']}",
                           "fold": rank % 5, "domain": domain, "source_id": pair["source_id"],
                           "human_source_id": pair["human"]["id"], "ai_generation_id": pair["ai"]["id"],
                           "raid_id": original["id"], "adv_source_id": original["adv_source_id"],
                           "model": original["model"], "decoding": original["decoding"], "repetition_penalty": original["repetition_penalty"],
                           "attack": original["attack"], "title": original["title"], "prompt": original["prompt"],
                           "selection_hash": pair["selection_hash"], "retained_rank_within_domain": rank,
                           "word_count": len(text.split()), "char_count": len(text)})
    return output


def _overlap_exclusions():
    union, sources = set(), []
    numeric_hashes = None
    for relative, expected_sha in EXCLUSION_SOURCES.items():
        path = ROOT / relative
        if _file_sha(path) != expected_sha:
            raise ValueError(f"Prior-study exclusion source hash differs: {relative}")
        if relative.endswith(".jsonl"):
            rows = list(iter_jsonl(path.read_bytes()))
        else:
            artifact = json.loads(path.read_text())
            if artifact["status"] != "completed" or artifact["validation_passed"] is not True:
                raise ValueError("Numerical exclusion reference did not pass")
            rows = artifact.get("cases", artifact.get("text_checks"))
        hashes = set()
        for row in rows:
            if _sha(row["text"]) != row["text_sha256"]:
                raise ValueError("Prior-study per-text hash differs")
            hashes.add(row["text_sha256"])
        if not relative.endswith(".jsonl"):
            if numeric_hashes is not None and numeric_hashes != hashes:
                raise ValueError("Numerical author validation and diagnosis inputs differ")
            numeric_hashes = hashes
        union.update(hashes)
        sources.append({"path": relative, "sha256": expected_sha, "n_texts": len(rows), "n_unique_hashes": len(hashes), "text_sha256s": sorted(hashes)})
    return union, sources


def prepare_raid_corpus(download_manifest, *, results_dir=ROOT / "results"):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    output = Path(results_dir) / started.strftime("raid_source-paired_none_%Y%m%d-%H%M.json")
    with output.open("x"):
        pass
    record = {"schema_version": 1, "status": "running", "started_at_utc": started.isoformat().replace("+00:00", "Z"),
              "scope": "Data preparation only; no detector or attack inference, calibration or score-based selection.",
              "config": {"dataset": "raid-source-paired", "split": "publisher public labeled train without adversarial attacks", "seed": 0, "threshold": None,
                         "detectors": [], "attacks": [], "ai_condition": AI_CONDITION, "domains": list(DOMAINS), "pairs_per_domain": 250,
                         "selection": "Global ascending SHA256('0\\0'+domain+'\\0'+source_id), then domain/source_id tiebreak; greedily retain globally text-unique complete pairs, at most250/domain.",
                         "duplicate_policy": "Collapse only byte-equivalent complete parsed-row copies; exclude ambiguous parents/AI conditions and identical-label-pair text; global selected-text uniqueness across domains and labels.",
                         "fold_assignment": "Retained rank within each domain modulo5; both source-pair members remain together.", "folds": 5}, "provenance": {}}
    try:
        record["provenance"] = _provenance()
        record["provenance"]["script_sha256"] = _file_sha(__file__)
        manifest_path = Path(download_manifest)
        manifest = json.loads(manifest_path.read_text())
        if manifest["status"] != "completed" or not manifest["source_artifact"]["complete"]:
            raise ValueError("Source download is incomplete")
        src = manifest["source_artifact"]
        source_path = ROOT / src["path"]
        if source_path.stat().st_size != src["bytes"] or _file_sha(source_path) != src["sha256"]:
            raise ValueError("Complete publisher source bytes differ from download manifest")
        record["source_download"] = {"manifest_path": str(manifest_path.resolve()), "manifest_sha256": _file_sha(manifest_path),
                                     "source_artifact": src, "request": manifest["config"], "response": manifest["response"],
                                     "identity_scope": "Actual publisher snapshot bytes, not assumed identical to the independently pinned HF release."}
        exclusions, exclusion_sources = _overlap_exclusions()
        record["overlap_exclusion_sources"] = exclusion_sources
        record["unique_prior_study_text_hashes"] = len(exclusions)
        csv.field_size_limit(sys.maxsize)
        with source_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, strict=True)
            required = {"id", "source_id", "adv_source_id", "model", "decoding", "repetition_penalty", "attack", "domain", "title", "prompt", "generation"}
            if not required <= set(reader.fieldnames or ()):
                raise ValueError("Source CSV lacks required fields")
            record["source_csv_fields"] = reader.fieldnames
            candidates, census = collect_candidates(reader, exclusions)
        if set(census["source_counts_by_attack"]) != {"none"}:
            raise ValueError("Publisher no-adversarial source includes unexpected attack values")
        record["census"] = census
        selected, rejected = select_cohort(candidates)
        record["selection"] = {"eligible_pair_count": len(candidates), "selected_pair_count": len(selected),
                               "selected_pairs_by_domain": dict(Counter(p["domain"] for p in selected)), "not_selected_counts": dict(Counter(p["reason"] for p in rejected)),
                               "not_selected_pairs": rejected,
                               "eligible_pairs": [{k: p[k] for k in ("domain", "source_id", "selection_hash", "human_text_sha256", "ai_text_sha256")} | {"ai_generation_id": p["ai"]["id"]} for p in sorted(candidates, key=lambda p: (p["selection_hash"], p["domain"], p["source_id"]))]}
        rows = freeze_rows(selected)
        if len(rows) != 1000 or len({r["pair_id"] for r in rows}) != 500 or len({r["text_sha256"] for r in rows}) != 1000 or len({r["raid_id"] for r in rows}) != 1000:
            raise ValueError("Frozen pair/text uniqueness or corpus size failed")
        expected_folds = {(d, f, label): 50 for d in DOMAINS for f in range(5) for label in (0, 1)}
        if Counter((r["domain"], r["fold"], r["label"]) for r in rows) != expected_folds:
            raise ValueError("Frozen fold/label/domain balance differs")
        archive = output.with_suffix(".corpus.jsonl")
        with archive.open("x", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        archive_sha = _file_sha(archive)
        examples = list(SavedCorpusDataset(str(archive), archive_sha))
        if examples != [Example(r["text"], r["label"], r["source"]) for r in rows]:
            raise ValueError("Saved corpus API replay differs")
        record["corpus"] = _corpus_info(examples)
        record["corpus_artifact"] = {"schema_version": 1, "path": archive.name, "sha256": archive_sha, "row_count": len(rows), "expected_rows": 1000, "complete": True}
        record["pairing"] = {"n_pairs": 500, "unit": "clean AI.source_id equals human.id, verified title/domain source link; not semantic equivalence", "selected_source_ids": [p["source_id"] for p in selected],
                             "fold_label_domain_counts": [{"domain": d, "fold": f, "label": label, "n": n} for (d, f, label), n in sorted(expected_folds.items())],
                             "selected_title_count": len({(p["domain"], p["human"]["title"]) for p in selected}),
                             "duplicate_title_counts": [{"domain": d, "title": title, "n_pairs": n} for (d, title), n in Counter((p["domain"], p["human"]["title"]) for p in selected).items() if n > 1]}
        record["limitations"] = ["Source pairs share a title/domain generation context, not semantic content or matched length.",
                                 "Dataset tags gpt3/news retained; README vs paper backend/news-source inconsistencies are unresolved, not silently resolved.",
                                 "No RAID detector, attack, length-classifier or quality measurement is performed by this preparation.",
                                 "Global exact-text uniqueness does not prove independent topics, authors, or absence of near duplicates.",
                                 "Dataset card/repository declare MIT; retain original IDs/attribution and underlying-source license boundaries."]
        record["status"] = "completed"
    except BaseException as error:
        record["status"] = "failed"
        record["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        record["finished_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record["wall_seconds"] = time.perf_counter() - clock
        output.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        print(json.dumps({"status": record["status"], "path": str(output), "corpus_artifact": record.get("corpus_artifact")}), flush=True)
    return output
