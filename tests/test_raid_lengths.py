"""Length controls hold out source pairs and bootstrap fixed OOF pair blocks."""
import hashlib

import pytest

from scripts import audit_raid_lengths as audit


def cohort():
    rows = []
    for domain in ("news", "reviews"):
        for fold in range(5):
            pair = f"{domain}-{fold}"
            for label in (0, 1):
                text = "human text" if label == 0 else "machine has more words"
                rows.append({"row_id": len(rows), "pair_id": pair, "source_id": pair,
                             "domain": domain, "fold": fold, "label": label, "source": f"fixture:{domain}:{label}",
                             "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                             "word_count": len(text.split()), "char_count": len(text)})
    return rows


def test_pair_members_cannot_leak_into_different_folds_or_domains():
    rows = cohort()
    assert len(audit.pair_blocks(rows)) == 10
    rows[1] = rows[1] | {"fold": 1}
    with pytest.raises(ValueError, match="fold"):
        audit.pair_blocks(rows)
    rows = cohort()
    rows[1] = rows[1] | {"domain": "reviews"}
    with pytest.raises(ValueError, match="domain"):
        audit.pair_blocks(rows)


def test_test_lengths_do_not_enter_their_fold_fit_and_separable_classes_work():
    rows = cohort()
    first, predictions = audit.audit_subset(rows, "pooled", n_bootstrap=20)
    for feature in first["features"].values():
        for model in feature["models"].values():
            assert model["accuracy"] == model["auc"] == 1
            assert model["accuracy_ci_95"] == model["auc_ci_95"] == [1, 1]
    changed = [dict(row) for row in rows]
    changed[0]["text"] = "different " * 1000
    changed[0].update(word_count=1000, char_count=len(changed[0]["text"]),
                      text_sha256=hashlib.sha256(changed[0]["text"].encode()).hexdigest())
    second, _ = audit.audit_subset(changed, "pooled", n_bootstrap=20)
    for feature in first["features"]:
        for model in first["features"][feature]["models"]:
            assert first["features"][feature]["models"][model]["fold_fits"][0] == second["features"][feature]["models"][model]["fold_fits"][0]
    assert len(predictions) == len(rows) * 4


def test_bootstrap_receives_two_member_source_blocks_and_domain_strata(monkeypatch):
    original = audit.bootstrap_ci
    calls = []

    def checked(metric, truth, values, **kwargs):
        assert len(truth) == len(values) == len(kwargs["strata"]) == 10
        assert all(tuple(block) == (0, 1) for block in truth)
        assert all(len(block) == 2 for block in values)
        assert kwargs["strata"].count("news") == kwargs["strata"].count("reviews") == 5
        calls.append(metric)
        return original(metric, truth, values, **kwargs)

    monkeypatch.setattr(audit, "bootstrap_ci", checked)
    result, _ = audit.audit_subset(cohort(), "pooled", n_bootstrap=20)
    assert len(calls) == 8
    assert result["n_pairs"] == 10 and result["n"] == 20
