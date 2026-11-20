"""Call-local constructors for the essay workflow; no CLI/registry mutation."""

from humanizer_bench._deps import require
from humanizer_bench.datasets.saved import SavedCorpusDataset
from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector
from humanizer_bench.detectors.hc3_roberta import HC3RobertaDetector
from humanizer_bench.detectors.fulltext import FullTextDetector


def _token_counter(model_id, revision):
    tokenizer = None

    def count(text):
        nonlocal tokenizer
        if tokenizer is None:
            tokenizer = require("transformers").AutoTokenizer.from_pretrained(
                model_id, revision=revision, trust_remote_code=False)
        return len(tokenizer.encode(text, add_special_tokens=True, verbose=False))

    return count


def fast_fulltext(model_name="distilbert/distilgpt2", revision="2290a62682d06624634c1f46a6ad5be0f47f38aa",
                  criterion_threshold=0.0, max_tokens=512, precision_audit=False):
    detector = FastDetectGPTDetector(model_name=model_name, revision=revision,
                                      criterion_threshold=criterion_threshold,
                                      max_length=max_tokens, precision_audit=precision_audit)
    return FullTextDetector(detector, _token_counter(model_name, revision), max_tokens=max_tokens)


def hc3_fulltext(revision="d2b342c61775d5dd0221808a79983ed3b86ffd86", max_tokens=512):
    detector = HC3RobertaDetector(revision=revision, max_tokens=max_tokens)
    return FullTextDetector(detector, _token_counter(detector.model_name, revision), max_tokens=max_tokens)


def component_factories():
    return {"dataset": {"essay-task": SavedCorpusDataset},
            "detectors": {"fast_detect_gpt_fulltext_charmean": fast_fulltext,
                          "hc3_roberta_fulltext_charmean": hc3_fulltext}}
