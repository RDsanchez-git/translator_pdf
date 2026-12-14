"""Explicit translation provider configuration, outside the domain."""
from dataclasses import dataclass
from enum import Enum

from infra.adapters.index_translate_runtime import IndexTranslateResources


class TranslationProviderId(str, Enum):
    INDEX_TRANSLATE = "index-translate"


@dataclass(frozen=True, slots=True)
class DocumentTranslationConfiguration:
    provider_id: TranslationProviderId
    profile: str
    resources: IndexTranslateResources
