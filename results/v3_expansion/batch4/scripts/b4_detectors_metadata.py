"""Only loading-info JSON representation changes; weight/score methods inherited."""
from b4_detectors import PublishedClassifier, build_detector as original_builder
from humanizer_bench.detectors.fulltext import FullTextDetector


def jsonable(value):
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, set):
        return sorted(jsonable(item) for item in value)
    return value


class SerializablePublishedClassifier(PublishedClassifier):
    def model_metadata(self):
        return jsonable(super().model_metadata())


def build_detector(key, specifications):
    if key in ('fast', 'hc3'):
        return original_builder(key, specifications)
    native = SerializablePublishedClassifier(key, specifications[key])
    def count(text):
        native._load()
        return len(native._tokenizer.encode(text, add_special_tokens=True, verbose=False))
    return FullTextDetector(native, count, max_tokens=512)
