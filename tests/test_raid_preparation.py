"""RAID freezing must preserve source joins and independent paired observations."""
import hashlib
from collections import Counter
from uuid import UUID

import pytest

from scripts.prepare_raid_corpus import collect_candidates, freeze_rows, select_cohort


def source_pair(number, domain="news", human_text=None, ai_text=None):
    source_id, ai_id = str(UUID(int=number * 2 + 1)), str(UUID(int=number * 2 + 2))
    common = {"domain": domain, "title": f"Title {number}", "attack": "none", "prompt": ""}
    human = common | {"id": source_id, "source_id": source_id, "adv_source_id": source_id,
                      "model": "human", "decoding": "", "repetition_penalty": "",
                      "generation": human_text or f"Human source passage {number}."}
    ai = common | {"id": ai_id, "source_id": source_id, "adv_source_id": ai_id,
                   "model": "gpt3", "decoding": "sampling", "repetition_penalty": "no",
                   "generation": ai_text or f"Machine generated passage {number}."}
    return human, ai


def test_parent_join_is_order_independent_and_exact_row_copies_do_not_make_ambiguity():
    h1, a1 = source_pair(1)
    h2, a2 = source_pair(2, "reviews")
    pairs, audit = collect_candidates([a2, a1, h2, dict(a1), h1], set())
    assert {(p["source_id"], p["human"]["generation"], p["ai"]["generation"]) for p in pairs} == {
        (h1["id"], h1["generation"], a1["generation"]),
        (h2["id"], h2["generation"], a2["generation"]),
    }
    assert audit["exact_duplicate_rows"] == 1


def test_ambiguous_ai_identical_classes_and_prior_study_overlap_are_not_eligible():
    h1, a1 = source_pair(1)
    h2, a2 = source_pair(2, human_text="Same text", ai_text="Same text")
    h3, a3 = source_pair(3)
    other_ai = a1 | {"id": str(UUID(int=99)), "adv_source_id": str(UUID(int=99)), "generation": "Another valid but ambiguous generation."}
    overlap = {hashlib.sha256(h3["generation"].encode()).hexdigest()}
    pairs, audit = collect_candidates([h1, a1, other_ai, h2, a2, h3, a3], overlap)
    assert not pairs
    assert {r["reason"] for r in audit["excluded_pairs"]} >= {
        "ambiguous_ai", "identical_human_ai_text", "prior_study_text_overlap",
    }


def test_missing_parent_or_wrong_title_is_never_repaired_by_row_position():
    h1, a1 = source_pair(1)
    h2, a2 = source_pair(2)
    pairs, audit = collect_candidates([a1, h2, a2 | {"title": "Unrelated title"}], set())
    assert not pairs
    assert {r["reason"] for r in audit["excluded_pairs"]} >= {"missing_human", "title_mismatch"}


def test_reused_original_generation_uuid_is_not_treated_as_two_independent_outputs():
    h1, a1 = source_pair(1)
    h2, a2 = source_pair(2)
    a2.update(id=a1["id"], adv_source_id=a1["id"])
    pairs, audit = collect_candidates([h1, a1, h2, a2], set())
    assert not pairs
    assert {r["reason"] for r in audit["excluded_pairs"]} == {"original_id_reused"}


def test_global_text_uniqueness_and_grouped_folds_survive_input_permutation():
    raw = []
    for i in range(20):
        raw.extend(source_pair(i + 1, "news" if i < 10 else "reviews"))
    # A human passage in one domain duplicates a machine passage in the other.
    raw[-2]["generation"] = raw[1]["generation"]
    candidates, _ = collect_candidates(raw, set())
    selected, rejected = select_cohort(candidates, per_domain=5)
    reversed_selected, _ = select_cohort(list(reversed(candidates)), per_domain=5)
    assert [p["source_id"] for p in selected] == [p["source_id"] for p in reversed_selected]
    rows = freeze_rows(selected)
    assert len(rows) == 20 and len({r["text_sha256"] for r in rows}) == 20
    assert Counter((r["domain"], r["fold"], r["label"]) for r in rows) == {
        (domain, fold, label): 1 for domain in ("news", "reviews") for fold in range(5) for label in (0, 1)
    }
    for i in range(0, len(rows), 2):
        assert rows[i]["pair_id"] == rows[i + 1]["pair_id"]
        assert rows[i]["label"] == 0 and rows[i + 1]["label"] == 1
        assert rows[i]["source_id"] == rows[i + 1]["source_id"]
        assert rows[i]["fold"] == rows[i + 1]["fold"]


def test_domain_shortage_stops_without_changing_the_requested_condition():
    candidates, _ = collect_candidates([r for n, domain in ((1, "news"), (2, "reviews")) for r in source_pair(n, domain)], set())
    with pytest.raises(ValueError, match="Insufficient"):
        select_cohort(candidates, per_domain=2)
