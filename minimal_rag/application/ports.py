from collections.abc import Callable
from typing import Protocol

from minimal_rag.application.models import IndexedDocument, MonthEndpoint, ReviewedAnswer, SearchHit


class PassageRepository(Protocol):
    def get_document(self, document_id: str) -> IndexedDocument | None: ...

    def save_document(
        self,
        document_id: str,
        filename: str,
        passages: list[tuple[int | None, str]],
        embeddings: list[list[float]],
    ) -> IndexedDocument: ...

    def has_passages(self, document_id: str | None) -> bool: ...

    def find_nearest(
        self, query_vector: list[float], limit: int, document_id: str | None
    ) -> list[SearchHit]: ...


class DocumentError(ValueError):
    pass


class ModelError(Exception):
    pass


ExtractPages = Callable[[str, bytes], list[tuple[int | None, str]]]


class ModelGateway(Protocol):
    def embed(self, text: list[str]) -> list[list[float]]: ...

    def embed_query(self, question: str) -> list[float]: ...

    def rank(self, question: str, passages: list[dict[str, object]], top_k: int) -> list[int]: ...

    def answer(self, question: str, passages: list[dict[str, object]]) -> ReviewedAnswer: ...

    def month_endpoints(
        self, question: str, passages: list[dict[str, object]]
    ) -> list[MonthEndpoint]: ...
