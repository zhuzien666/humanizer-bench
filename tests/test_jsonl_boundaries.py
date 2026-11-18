"""Archive records end at physical LF, never at Unicode characters inside text."""
import hashlib
import json

import pytest

from humanizer_bench.attacks import NoiseAttack
from humanizer_bench.datasets import SavedCorpusDataset
from scripts import analyze_p3
from scripts.run_experiment import run_experiment


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("separator", ["\x85", "\u2028", "\u2029"])
def test_saved_corpus_preserves_unicode_and_only_physical_lf_bounds_records(tmp_path, separator):
    rows = [{"row_id": i, "pair_id": 0, "label": i, "source": f"source{separator}{i}",
             "text": f"Complete{separator}passage {i}.",
             "text_sha256": digest(f"Complete{separator}passage {i}.".encode())} for i in (0, 1)]
    for line_ending, trailing in (("\n", True), ("\r\n", True), ("\n", False)):
        lines = [json.dumps(row, ensure_ascii=False) for row in rows]
        text = line_ending.join(lines) + (line_ending if trailing else "")
        raw = text.encode()
        path = tmp_path / "source.jsonl"
        path.write_bytes(raw)
        actual = list(SavedCorpusDataset(str(path), digest(raw)))
        assert [(e.text, e.source, e.label) for e in actual] == [(r["text"], r["source"], r["label"]) for r in rows]
        assert [digest(e.text.encode()) for e in actual] == [r["text_sha256"] for r in rows]
        from humanizer_bench._jsonl import iter_jsonl
        for payload in (text, raw):
            assert list(iter_jsonl(payload)) == rows
        # Internal empty records and a second terminal LF are not skipped.
        for invalid in (lines[0] + "\n\n" + lines[1], text.rstrip("\r\n") + "\n\n"):
            for payload in (invalid, invalid.encode()):
                with pytest.raises(json.JSONDecodeError):
                    list(iter_jsonl(payload))
            path.write_bytes(invalid.encode())
            with pytest.raises(json.JSONDecodeError):
                list(SavedCorpusDataset(str(path), digest(invalid.encode())))


def test_raw_unicode_scores_rewrite_cache_and_archive_analysis_round_trip(tmp_path, monkeypatch):
    rows = []
    for pair in range(2):
        for label in (0, 1):
            text = f"A complete\x85passage {pair} with \u2028a second clause\u2029 and enough words."
            rows.append({"row_id": len(rows), "pair_id": pair, "label": label,
                         "source": f"original\x85source\u2028{label}", "text": text,
                         "text_sha256": digest(text.encode())})
    corpus = tmp_path / "input.jsonl"
    # Escaping just this initial input isolates archive/cache consumers in this test.
    corpus.write_text("".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows))
    config = {"dataset": {"name": "hf-matched", "params": {"path": str(corpus), "sha256": digest(corpus.read_bytes())}},
              "detectors": [{"name": "heuristic", "params": {}}, {"name": "heuristic", "params": {}}],
              "attacks": [{"name": "noise", "params": {"rate": 0, "seed": 0}}]}
    first = run_experiment(config, results_dir=tmp_path / "first")
    first_summary = json.loads(first.read_text())
    first_rewrites = first.parent / first_summary["rewrite_artifact"]["path"]
    assert b"\xc2\x85" in first_rewrites.read_bytes()
    monkeypatch.setattr(NoiseAttack, "transform", lambda *args: pytest.fail("cache reuse executed the attack"))
    reused = run_experiment(config | {"reuse_rewrites_from": {"path": str(first), "sha256": digest(first.read_bytes())}},
                            results_dir=tmp_path / "reused")
    summary = json.loads(reused.read_text())
    analyzed = analyze_p3.analyze(reused, results_dir=tmp_path / "analyzed", n_bootstrap=20, contrast_bootstrap=40)
    assert json.loads(analyzed.read_text())["status"] == "completed"
    from humanizer_bench._jsonl import iter_jsonl
    scores = list(iter_jsonl((reused.parent / summary["score_artifact"]["path"]).read_bytes()))
    rewrites = list(iter_jsonl((reused.parent / summary["rewrite_artifact"]["path"]).read_bytes()))
    assert len(scores) == 16 and len(rewrites) == 2
    for score in scores:
        original = rows[score["row_id"]]
        assert (score["text"], score["source"], score["text_sha256"]) == (original["text"], original["source"], original["text_sha256"])
    for rewrite in rewrites:
        original = rows[rewrite["row_id"]]
        assert rewrite["text"] == rewrite["clean_text"] == original["text"]
        assert rewrite["source"] == original["source"]
        assert rewrite["text_sha256"] == rewrite["clean_sha256"] == original["text_sha256"]
