"""Final published-head arithmetic and full-document detector adaptation."""
import time
from humanizer_bench._deps import require
from humanizer_bench.detectors.base import BaseDetector
from humanizer_bench.detectors.fulltext import FullTextDetector
from humanizer_bench.detectors.fast_detect_gpt import FastDetectGPTDetector
from humanizer_bench.detectors.hc3_roberta import HC3RobertaDetector
from .io import safe_error


def model_directory(model_id, revision):
    # Downloads are explicit setup, never implicit retries within scoring.
    hub = require('huggingface_hub')
    return hub.snapshot_download(model_id, revision=revision, local_files_only=True)


def radar_ai_score(logits):
    # Exact author Space orientation/arithmetic, NOT classifier class1.
    return float(logits.log_softmax(dim=-1)[:, 0].exp().item())


def masked_mean(hidden, attention_mask):
    expanded = attention_mask.unsqueeze(-1).expand(hidden.size()).float()
    summed = (hidden * expanded).sum(dim=1)
    return summed / expanded.sum(dim=1).clamp(min=1e-9)


class PublishedClassifier(BaseDetector):
    def __init__(self, role, specification):
        self.role, self.specification = role, specification
        self.name = role
        self.model_name, self.revision = specification['model_id'], specification['revision']
        self.directory = model_directory(self.model_name, self.revision)
        self.max_tokens = 512
        self._model = self._tokenizer = self._torch = None
        self.loading_info = None
        self.last_details = None

    def _load(self):
        if self._model is not None:
            return
        torch, transformers = require('torch'), require('transformers')
        directory = self.directory
        tokenizer = transformers.AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
        options = {'local_files_only': True, 'trust_remote_code': False, 'dtype': torch.float32,
                   'output_loading_info': True, 'weights_only': True}
        if self.role == 'radar':
            model, info = transformers.AutoModelForSequenceClassification.from_pretrained(
                directory, use_safetensors=False, **options)
        elif self.role == 'desklib':
            class DesklibAIDetectionModel(transformers.PreTrainedModel):
                config_class = transformers.AutoConfig

                def __init__(self, config):
                    super().__init__(config)
                    self.model = transformers.AutoModel.from_config(config)
                    self.classifier = torch.nn.Linear(config.hidden_size, 1)
                    self.init_weights()

                def forward(self, input_ids, attention_mask=None):
                    hidden = self.model(input_ids, attention_mask=attention_mask)[0]
                    return {'logits': self.classifier(masked_mean(hidden, attention_mask))}

            model, info = DesklibAIDetectionModel.from_pretrained(directory, use_safetensors=True, **options)
        else:
            raise ValueError('Unregistered published classifier')
        if info.get('missing_keys') or info.get('mismatched_keys') or info.get('error_msgs'):
            raise ValueError('Published detector has missing/mismatched weights')
        allowed_buffers = {'roberta.embeddings.position_ids'} if self.role == 'radar' else set()
        if set(info.get('unexpected_keys', [])) - allowed_buffers:
            raise ValueError('Unexpected non-buffer detector weights; never accept a randomly initialized head')
        model.eval().to('cpu')
        self._model, self._tokenizer, self._torch, self.loading_info = model, tokenizer, torch, info

    def model_metadata(self):
        return {'model_id': self.model_name, 'revision': self.revision, 'role': self.role,
                'device': 'cpu', 'dtype': 'float32', 'max_tokens': 512, 'truncation': False,
                'score': 'exp(log_softmax(logits)[0])' if self.role == 'radar' else 'sigmoid(linear(attention_mask_mean(hidden)))',
                'loading_info': self.loading_info, 'trust_remote_code': False,
                'empty_input': 'neutral0.5 without inference', 'default_decision': 'strict>0.5'}

    def score(self, text):
        started = time.perf_counter()
        self.last_details = {'status': 'running', 'input_tokens': None, 'blank_input': not bool(text.strip())}
        try:
            if not text.strip():
                self.last_details.update(status='completed', score=.5, abstention_reason='blank_input')
                return .5
            self._load()
            encoded = self._tokenizer(text, return_tensors='pt', return_token_type_ids=False,
                                      truncation=False, padding=False)
            count = int(encoded['input_ids'].shape[1])
            if count > self.max_tokens:
                raise ValueError('Published classifier input exceeds frozen limit; no truncation')
            with self._torch.no_grad():
                result = self._model(**encoded)
                logits = result.logits if self.role == 'radar' else result['logits']
                score = radar_ai_score(logits) if self.role == 'radar' else float(logits.sigmoid().item())
            self.last_details.update(status='completed', score=score, logits=logits.tolist(), input_tokens=count)
            return score
        except BaseException as error:
            self.last_details.update(status='failed', error=safe_error(error))
            raise
        finally:
            self.last_details['wall_clock_seconds'] = time.perf_counter() - started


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
        directory = self.directory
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
    if key == 'fast':
        native = FastDetectGPTDetector(**specifications[key]['parameters'])
    elif key == 'hc3':
        native = HC3RobertaDetector(**specifications[key]['parameters'])
    elif key == 'desklib':
        native = Transformers5Desklib(key, specifications[key])
    elif key == 'radar':
        native = SerializablePublishedClassifier(key, specifications[key])
    else:
        raise ValueError('Unknown detector: ' + key)

    def count(text):
        native._load()
        return len(native._tokenizer.encode(text, add_special_tokens=True, verbose=False))

    return FullTextDetector(native, count, max_tokens=512)
