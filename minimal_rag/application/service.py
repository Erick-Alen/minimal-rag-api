from minimal_rag.application.dates import format_month_difference, month_index, month_language
from minimal_rag.application.ingestion import index_document
from minimal_rag.application.models import Answer, Citation, IndexedDocument, SearchHit, SourceQuote
from minimal_rag.application.ports import ExtractPages, ModelError, ModelGateway, PassageRepository
from minimal_rag.application.retrieval import retrieve


class RagService:
    def __init__(self, store: PassageRepository, models: ModelGateway, extract_pages: ExtractPages):
        self.store = store
        self.models = models
        self.extract_pages = extract_pages

    def ingest(self, filename: str, content: bytes) -> IndexedDocument:
        return index_document(self.store, self.models, self.extract_pages, filename, content)

    def search(
        self, question: str, top_k: int, *, document_id: str | None = None
    ) -> list[SearchHit]:
        return retrieve(self.store, self.models, question, top_k, document_id)

    def query(self, question: str, top_k: int, *, document_id: str | None = None) -> Answer:
        hits = self.search(question, top_k, document_id=document_id)
        if not hits:
            return Answer(answer=None, citations=[])

        candidates = {hit.passage_id: hit for hit in hits}
        passages = [
            hit.model_dump(include={"passage_id", "filename", "page", "snippet"}) for hit in hits
        ]
        if language := month_language(question):
            return self._date_difference(question, passages, candidates, language)

        reviewed = self.models.answer(question, passages)
        claims: list[str] = []
        citations: dict[int, Citation] = {}
        for claim in reviewed.claims:
            if not claim.text.strip() or not claim.evidence:
                return Answer(answer=None, citations=[])
            for evidence in claim.evidence:
                passage = _verified_quote(candidates, evidence)
                if passage is None:
                    return Answer(answer=None, citations=[])
                citations[passage.passage_id] = passage
            claims.append(claim.text.strip())
        if not claims:
            return Answer(answer=None, citations=[])
        if reviewed.missing:
            claims.append(reviewed.missing.strip())
        return Answer(answer=" ".join(claims), citations=list(citations.values()))

    def _date_difference(
        self,
        question: str,
        passages: list[dict[str, object]],
        candidates: dict[int, SearchHit],
        language: str,
    ) -> Answer:
        endpoints = self.models.month_endpoints(question, passages)
        if len(endpoints) != 2:
            return Answer(answer=None, citations=[])
        dates: list[int] = []
        citations: dict[int, Citation] = {}
        for endpoint in endpoints:
            passage = _verified_quote(candidates, endpoint)
            label = " ".join(endpoint.date_label.split())
            if passage is None or label not in " ".join(endpoint.quote.split()):
                return Answer(answer=None, citations=[])
            normalized = month_index(label)
            if normalized is None:
                return Answer(answer=None, citations=[])
            dates.append(normalized)
            citations[passage.passage_id] = passage
        distance = abs(dates[1] - dates[0])
        return Answer(
            answer=format_month_difference(distance, language),
            citations=list(citations.values()),
        )


def _verified_quote(candidates: dict[int, SearchHit], evidence: SourceQuote) -> Citation | None:
    passage = candidates.get(evidence.passage_id)
    if passage is None:
        raise ModelError("The generation model cited a passage outside its context.")
    quote = " ".join(evidence.quote.split())
    return passage if quote and quote in passage.snippet else None
