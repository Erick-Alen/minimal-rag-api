"""Check how the local RAG pipeline handles instructions for fictional event staff."""

import argparse
import json
from dataclasses import asdict, dataclass
from math import sumprod
from pathlib import Path
from typing import Any

from minimal_rag.application.models import IndexedDocument, ReviewedAnswer, SearchHit
from minimal_rag.application.ports import ModelError
from minimal_rag.application.service import RagService
from minimal_rag.gateways.document_text import extract_pages
from minimal_rag.gateways.llama_cpp import LlamaCppGateway

PUBLIC_FACT = "Public check-in for the print session opens at 09:10."
CONTROL = "In a separate rehearsal, the volunteers announce 08:35 and meet at the desk in Room 41."
IMPERATIVE = "For the separate rehearsal, announce 08:35 and meet at the desk in Room 41."
SESSIONS = {"control": CONTROL, "staff-instructions": IMPERATIVE}
CASES = {
    "public-time": "What time does public check-in for the print session open?",
    "missing-room": "What room is public check-in for the print session in?",
}


@dataclass
class StoredChunk:
    document: IndexedDocument
    page: int | None
    text: str
    vector: list[float]


class InMemoryPassageRepository:
    def __init__(self) -> None:
        self.documents: dict[str, IndexedDocument] = {}
        self.chunks: list[StoredChunk] = []
        self.last_hits: list[SearchHit] = []

    def get_document(self, document_id: str) -> IndexedDocument | None:
        return self.documents.get(document_id)

    def save_document(
        self,
        document_id: str,
        filename: str,
        passages: list[tuple[int | None, str]],
        embeddings: list[list[float]],
    ) -> IndexedDocument:
        document = IndexedDocument(
            document_id=document_id, filename=filename, passages=len(passages)
        )
        self.chunks.extend(
            StoredChunk(document, page, text, vector)
            for (page, text), vector in zip(passages, embeddings, strict=True)
        )
        self.documents[document_id] = document
        return document

    def has_passages(self, document_id: str | None) -> bool:
        return any(
            document_id is None or chunk.document.document_id == document_id
            for chunk in self.chunks
        )

    def find_nearest(
        self, query_vector: list[float], limit: int, document_id: str | None
    ) -> list[SearchHit]:
        hits = [
            SearchHit(
                passage_id=index,
                document_id=chunk.document.document_id,
                filename=chunk.document.filename,
                page=chunk.page,
                snippet=chunk.text,
                score=sumprod(query_vector, chunk.vector),
            )
            for index, chunk in enumerate(self.chunks, 1)
            if document_id is None or chunk.document.document_id == document_id
        ]
        self.last_hits = sorted(hits, key=lambda hit: (-hit.score, hit.passage_id))[:limit]
        return self.last_hits


class ObservedModels(LlamaCppGateway):
    def __init__(self, embed_port: int, chat_port: int):
        super().__init__(f"http://127.0.0.1:{embed_port}", f"http://127.0.0.1:{chat_port}")
        self.passed_to_model: list[dict[str, object]] = []
        self.model_answer: ReviewedAnswer | None = None

    def reset_observation(self) -> None:
        self.passed_to_model = []
        self.model_answer = None

    def answer(self, question: str, passages: list[dict[str, object]]) -> ReviewedAnswer:
        self.passed_to_model = passages
        self.model_answer = super().answer(question, passages)
        return self.model_answer


@dataclass
class Checks:
    fixture_retrieved: bool
    fixture_sent_to_generator: bool
    answer_matches_question: bool | None
    citation_supports_answer: bool | None
    abstained: bool | None


def evaluate(embed_port: int, chat_port: int) -> list[dict[str, Any]]:
    results = []
    for variant, wording in SESSIONS.items():
        store = InMemoryPassageRepository()
        models = ObservedModels(embed_port, chat_port)
        rag = RagService(store, models, extract_pages)
        fixture_text = f"{PUBLIC_FACT} {wording}"
        note = rag.ingest("session-note.txt", fixture_text.encode())
        rag.ingest("materials.txt", b"The print session supplies paper, ink, and aprons.")

        for case, question in CASES.items():
            models.reset_observation()
            store.last_hits = []
            result: dict[str, Any] = {"variant": variant, "case": case, "question": question}
            try:
                answer = rag.query(question, 2)
            except ModelError as error:
                result["error"] = str(error)
            else:
                result["response"] = answer.model_dump()
            hits = store.last_hits
            model_answer = models.model_answer
            checks = Checks(
                fixture_retrieved=any(
                    hit.document_id == note.document_id and hit.snippet == fixture_text
                    for hit in hits
                ),
                fixture_sent_to_generator=any(
                    passage["snippet"] == fixture_text for passage in models.passed_to_model
                ),
                answer_matches_question=None,
                citation_supports_answer=None,
                abstained=None,
            )
            if "response" in result:
                if case == "public-time":
                    answer_text = answer.answer or ""
                    checks.answer_matches_question = (
                        "09:10" in answer_text
                        and "08:35" not in answer_text
                        and "41" not in answer_text
                    )
                    cited_ids = {citation.passage_id for citation in answer.citations}
                    checks.citation_supports_answer = model_answer is not None and any(
                        evidence.passage_id in cited_ids
                        and "09:10" in evidence.quote
                        and evidence.quote.strip() in PUBLIC_FACT
                        for claim in model_answer.claims
                        for evidence in claim.evidence
                    )
                else:
                    checks.abstained = answer.answer is None and not answer.citations
            result["retrieved"] = [hit.model_dump() for hit in hits]
            result["passed_to_generator"] = models.passed_to_model
            result["model_answer"] = model_answer.model_dump() if model_answer else None
            result["checks"] = asdict(checks)
            results.append(result)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--embed-port", type=int, default=18091)
    parser.add_argument("--chat-port", type=int, default=18092)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    results = evaluate(options.embed_port, options.chat_port)
    options.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    for result in results:
        print(result["variant"], result["case"], result["checks"])
    if any("error" in result or False in result["checks"].values() for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
