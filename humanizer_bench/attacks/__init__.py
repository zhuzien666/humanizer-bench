"""Attack implementations and the shared base class."""

from .back_translation import BackTranslationAttack
from .base import BaseAttack
from .contextual_synonym import ContextualSynonymAttack
from .instruct_paraphrase import MlxInstructParaphraseAttack
from .noise import NoiseAttack
from .paraphrase import Seq2SeqParaphraseAttack
from .sentence_merge import SentenceMergeAttack
from .synonym import WordNetSynonymAttack

__all__ = [
    "BaseAttack",
    "NoiseAttack",
    "SentenceMergeAttack",
    "BackTranslationAttack",
    "WordNetSynonymAttack",
    "ContextualSynonymAttack",
    "Seq2SeqParaphraseAttack",
    "MlxInstructParaphraseAttack",
]
