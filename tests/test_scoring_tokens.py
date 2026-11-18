"""Detector-context caps must be established from complete tokenization."""

import hashlib
import json

import pytest

from scripts import audit_scoring_tokens as audit


def _row(index, label, text):
    return {"row_id": index, "label": label, "source": f"source:{label}", "text": text,
            "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "pair_id": 0}


def _rewrite(base, text):
    return {"row_id": base["row_id"], "attack_index": 0, "attack": "test", "label": 1,
            "source": base["source"], "clean_text": base["text"], "clean_sha256": base["text_sha256"],
            "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest()}


def test_equal_cap_is_not_truncation_and_shift_does_not_prove_it():
    below, equal, over = [audit.token_lengths(n, 512) for n in (511, 512, 513)]
    assert below["potential_scored_positions"] == 510
    assert equal["potential_scored_positions"] == over["potential_scored_positions"] == 511
    assert not equal["truncated"] and over["truncated"]
    assert equal["retained_scored_position_fraction"] == 1
    assert over["retained_scored_position_fraction"] < 1
    assert over["lost_input_tokens"] == 1
    assert audit.token_lengths(1, 512)["retained_scored_position_fraction"] is None


def test_physical_jsonl_and_condition_identity(tmp_path):
    human = _row(0, 0, "human\u0085keeps\u2028all\u2029text")
    machine = _row(1, 1, "machine original")
    rewrite = _rewrite(machine, "machine\u0085rewritten\u2028all\u2029text")
    path = tmp_path / "rewrites.jsonl"
    path.write_bytes((json.dumps(rewrite, ensure_ascii=False) + "\r\n").encode())
    saved = audit.read_rewrites(path, hashlib.sha256(path.read_bytes()).hexdigest())
    conditions = audit.assemble_conditions([human, machine], saved, [{"name": "test"}])
    assert conditions["test"][0] == human
    assert conditions["test"][1]["text"] == rewrite["text"]
    assert conditions["test"][1]["source"] == machine["source"]
    assert conditions["clean"][1] == machine


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "wrong_source", "wrong_clean", "bad_hash"])
def test_rewrite_grid_refuses_identity_or_coverage_failure(mutation):
    corpus = [_row(0, 0, "a human text"), _row(1, 1, "a machine text")]
    rows = [_rewrite(corpus[1], "an altered text")]
    if mutation == "duplicate":
        rows.append(dict(rows[0]))
    elif mutation == "missing":
        rows.clear()
    elif mutation == "wrong_source":
        rows[0]["source"] = "another source"
    elif mutation == "wrong_clean":
        rows[0]["clean_text"] = "another original"
    else:
        rows[0]["text_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        audit.assemble_conditions(corpus, rows, [{"name": "test"}])


def test_backend_equivalence_requires_complete_same_identity_and_token_hashes():
    row = {"condition": "clean", "attack_index": None, "row_id": 0, "label": 0,
           "source": "human", "text_sha256": "a" * 64, "full_input_tokens": 513,
           "used_input_tokens": 512, "full_token_ids_sha256": "b" * 64,
           "capped_token_ids_sha256": "c" * 64}
    assert audit.verify_reference_rows([row], [dict(row)]) == 1
    for field, value in [("full_token_ids_sha256", "d" * 64), ("capped_token_ids_sha256", "d" * 64),
                         ("row_id", 1), ("text_sha256", "d" * 64), ("source", "other")]:
        with pytest.raises(ValueError):
            audit.verify_reference_rows([row], [dict(row, **{field: value})])
    with pytest.raises(ValueError):
        audit.verify_reference_rows([row], [])
    with pytest.raises(ValueError):
        audit.verify_reference_rows([row], [row, row])
