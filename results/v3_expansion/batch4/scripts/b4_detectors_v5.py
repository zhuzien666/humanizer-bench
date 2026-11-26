"""Desklib v5 lifecycle compatibility; unchanged published score/head/weights."""
from b4_common import AREA
from b4_detectors import masked_mean
from b4_detectors_metadata import SerializablePublishedClassifier, build_detector as metadata_builder
from humanizer_bench._deps import require
from humanizer_bench.detectors.fulltext import FullTextDetector


def desklib_model_class(transformers, torch):
    class DesklibAIDetectionModel(transformers.PreTrainedModel):
        config_class = transformers.AutoConfig

        def __init__(self, config):
            super().__init__(config)
            self.model = transformers.AutoModel.from_config(config)
            self.classifier = torch.nn.Linear(config.hidden_size, 1)
            # v5 establishes tied-weight/loading bookkeeping here, in addition
            # to the initialization performed by the author's older init_weights.
            self.post_init()

        def forward(self, input_ids, attention_mask=None):
            hidden = self.model(input_ids, attention_mask=attention_mask)[0]
            return {'logits': self.classifier(masked_mean(hidden, attention_mask))}
    return DesklibAIDetectionModel


class Transformers5Desklib(SerializablePublishedClassifier):
    def _load(self):
        if self._model is not None:
            return
        torch, transformers = require('torch'), require('transformers')
        directory = AREA / 'models/desklib'
        tokenizer = transformers.AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
        cls = desklib_model_class(transformers, torch)
        model, info = cls.from_pretrained(directory, use_safetensors=True, local_files_only=True,
                                         trust_remote_code=False, dtype=torch.float32,
                                         output_loading_info=True, weights_only=True)
        if any(info.get(key) for key in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs')):
            raise ValueError('Desklib must load all published weights with no missing/unexpected/mismatched key')
        model.eval().to('cpu')
        self._model, self._tokenizer, self._torch, self.loading_info = model, tokenizer, torch, info


def build_detector(key, specifications):
    if key != 'desklib':
        return metadata_builder(key, specifications)
    native = Transformers5Desklib(key, specifications[key])
    def count(text):
        native._load()
        return len(native._tokenizer.encode(text, add_special_tokens=True, verbose=False))
    return FullTextDetector(native, count, max_tokens=512)
