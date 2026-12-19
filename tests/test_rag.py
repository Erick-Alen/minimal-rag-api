import os
import unittest
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from minimal_rag.application.models import (
    Answer,
    MonthEndpoint,
    ReviewedAnswer,
    ReviewedClaim,
    SourceQuote,
)
from minimal_rag.application.ports import DocumentError, ModelError
from minimal_rag.application.service import RagService
from minimal_rag.gateways.document_text import extract_pages
from minimal_rag.repositories.postgres import DEFAULT_DATABASE_URL, PostgresPassageRepository

EXAMPLES = Path(__file__).parent.parent / "examples"


class FixtureModels:
    citation_override: int | None = None
    response_override: dict[str, object] | None = None
    ranking_override: list[int] | None = None
    endpoint_override: tuple[dict[str, object], ...] = ()

    def embed(self, text: list[str]) -> list[list[float]]:
        return [
            ([1.0, 0.0] if "doors open" in value.lower() else [0.0, 1.0]) + [0.0] * 1022
            for value in text
        ]

    def embed_query(self, question: str) -> list[float]:
        return self.embed([question])[0]

    def answer(self, question: str, passages: list[dict[str, object]]) -> ReviewedAnswer:
        if self.response_override is not None:
            return ReviewedAnswer.model_validate(self.response_override)
        if "lunch" in question.lower():
            return ReviewedAnswer(claims=[], missing=None)
        source_id = passages[0]["passage_id"]
        snippet = passages[0]["snippet"]
        assert isinstance(source_id, int)
        assert isinstance(snippet, str)
        return ReviewedAnswer(
            claims=[
                ReviewedClaim(
                    text="Participant doors open at 09:00.",
                    evidence=[
                        SourceQuote(passage_id=self.citation_override or source_id, quote=snippet)
                    ],
                )
            ],
            missing=None,
        )

    def rank(self, question: str, passages: list[dict[str, object]], top_k: int) -> list[int]:
        return self.ranking_override or []

    def month_endpoints(
        self, question: str, passages: list[dict[str, object]]
    ) -> list[MonthEndpoint]:
        return [MonthEndpoint.model_validate(value) for value in self.endpoint_override]


class RagTests(unittest.TestCase):
    def setUp(self) -> None:
        self.models = FixtureModels()
        self.rag = RagService(self._test_store(), self.models, extract_pages)

    def _test_store(self) -> PostgresPassageRepository:
        database_url = os.getenv("RAG_TEST_DATABASE_URL") or DEFAULT_DATABASE_URL
        schema = f"test_rag_{uuid4().hex}"
        with psycopg.connect(database_url, connect_timeout=5) as db:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        self.addCleanup(self._drop_test_schema, database_url, schema)
        return PostgresPassageRepository(
            make_conninfo(database_url, options=f"-c search_path={schema},public")
        )

    @staticmethod
    def _drop_test_schema(database_url: str, schema: str) -> None:
        with psycopg.connect(database_url, connect_timeout=5) as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

    def test_pdf_question_returns_the_source_page(self) -> None:
        guide = EXAMPLES / "workshop-guide.pdf"
        brief = EXAMPLES / "volunteer-brief.txt"
        self.rag.ingest(brief.name, brief.read_bytes())
        indexed = self.rag.ingest(guide.name, guide.read_bytes())
        self.assertEqual(indexed.passages, 4)
        self.assertEqual(self.rag.ingest(guide.name, guide.read_bytes()), indexed)

        question = "When do participant doors open?"
        hit = self.rag.search(question, 1, document_id=indexed.document_id)[0]
        self.assertEqual(hit.page, 1)
        self.assertIn("Participant doors open at 09:00.", hit.snippet)
        answer = self.rag.query(question, 1, document_id=indexed.document_id)
        self.assertEqual(answer.answer, "Participant doors open at 09:00.")
        citation = answer.citations[0]
        self.assertEqual(citation.filename, guide.name)
        self.assertEqual(citation.page, 1)
        self.assertEqual(citation.passage_id, hit.passage_id)
        self.assertEqual(citation.document_id, indexed.document_id)
        self.assertEqual(citation.snippet, hit.snippet)
        self.assertIsNone(self.rag.search(question, 1)[0].page)

    def test_abstains_for_no_evidence_or_empty_index(self) -> None:
        empty = Answer(answer=None, citations=[])
        self.assertEqual(self.rag.query("When is lunch provided?", 4), empty)
        self.rag.ingest("rules.txt", b"Only the facilitator may operate the heat press.")
        self.assertEqual(self.rag.query("When is lunch provided?", 4), empty)

    def test_rejects_citations_outside_the_retrieved_passages(self) -> None:
        source = self.rag.ingest("guide.txt", b"Participant doors open at 09:00.")
        other = self.rag.ingest("brief.txt", b"Volunteer doors open at 08:00.")
        question = "When do participant doors open?"
        self.models.citation_override = self.rag.search(question, 1, document_id=other.document_id)[
            0
        ].passage_id
        with self.assertRaises(ModelError):
            self.rag.query(question, 1, document_id=source.document_id)

    def test_discards_a_generated_answer_without_supporting_citations(self) -> None:
        self.rag.ingest("guide.txt", b"Participant doors open at 09:00.")
        self.models.response_override = {
            "claims": [{"text": "Lunch starts at noon.", "evidence": []}],
            "missing": None,
        }
        self.assertEqual(
            self.rag.query("When does lunch start?", 1), Answer(answer=None, citations=[])
        )

    def test_abstains_when_generation_finds_no_evidence_in_related_text(self) -> None:
        self.rag.ingest(
            "policy.txt",
            b"Office address: Lakeview. The venue for the annual safety class is pending.",
        )
        self.models.response_override = {"claims": [], "missing": None}
        self.assertEqual(
            self.rag.query("Where is the annual safety class?", 1),
            Answer(answer=None, citations=[]),
        )

    def test_rejects_a_quote_absent_from_its_passage(self) -> None:
        self.rag.ingest("schedule.txt", b"Participant doors open at 09:00.")
        self.models.response_override = {
            "claims": [
                {
                    "text": "Doors open at 08:00.",
                    "evidence": [{"passage_id": 1, "quote": "doors open at 08:00"}],
                }
            ],
            "missing": None,
        }
        self.assertEqual(
            self.rag.query("When do participant doors open?", 1),
            Answer(answer=None, citations=[]),
        )

    def test_combines_supported_claims_and_reports_a_missing_part(self) -> None:
        self.rag.ingest("timeline.txt", b"Trial ended in February. Rollout ended in November.")
        self.models.response_override = {
            "claims": [
                {
                    "text": "The rollout ended in November.",
                    "evidence": [{"passage_id": 1, "quote": "Rollout ended in November."}],
                }
            ],
            "missing": "The rollout cost is unspecified.",
        }
        result = self.rag.query("When did the rollout end and how much did it cost?", 1)
        self.assertEqual(
            result.answer, "The rollout ended in November. The rollout cost is unspecified."
        )
        self.assertEqual([citation.passage_id for citation in result.citations], [1])

    def test_search_keeps_top_k_after_considering_additional_candidates(self) -> None:
        self.rag.ingest("volunteer.txt", b"Volunteer doors open at 08:00.")
        guide = self.rag.ingest("guide.txt", b"Participant doors open at 09:00.")
        self.rag.ingest("refunds.txt", b"Cancel by June 9 for a full refund.")
        question = "When do participant doors open?"
        guide_passage = self.rag.search(question, 1, document_id=guide.document_id)[0]
        self.models.ranking_override = [guide_passage.passage_id]

        self.assertEqual(self.rag.search(question, 1), [guide_passage])
        self.assertEqual(self.rag.query(question, 1).citations[0].document_id, guide.document_id)
        self.assertEqual(
            [hit.filename for hit in self.rag.search(question, 2)],
            ["guide.txt", "volunteer.txt"],
        )

    def test_calculates_month_difference_from_two_source_dates(self) -> None:
        self.rag.ingest("trial.txt", b"The trial ended in February 2026.")
        self.rag.ingest("rollout.txt", b"The rollout ended on 2026-11-20.")
        self.models.endpoint_override = (
            {
                "passage_id": 1,
                "quote": "The trial ended in February 2026.",
                "date_label": "February 2026",
            },
            {
                "passage_id": 2,
                "quote": "The rollout ended on 2026-11-20.",
                "date_label": "2026-11-20",
            },
        )
        answer = self.rag.query("What is the difference in months between the two end dates?", 2)
        self.assertEqual(answer.answer, "9 months")
        self.assertEqual(
            [citation.filename for citation in answer.citations], ["trial.txt", "rollout.txt"]
        )

    def test_rejects_a_date_missing_from_its_source_quote(self) -> None:
        self.rag.ingest("trial.txt", b"The trial ended in February 2026.")
        self.rag.ingest("rollout.txt", b"The rollout ended on 2026-11-20.")
        self.models.endpoint_override = (
            {
                "passage_id": 1,
                "quote": "The trial ended in February 2026.",
                "date_label": "March 2026",
            },
            {
                "passage_id": 2,
                "quote": "The rollout ended on 2026-11-20.",
                "date_label": "2026-11-20",
            },
        )
        self.assertEqual(
            self.rag.query(
                "What is the difference in months between the trial and rollout ends?", 2
            ),
            Answer(answer=None, citations=[]),
        )

    def test_rejects_malformed_pdf(self) -> None:
        with self.assertRaises(DocumentError):
            self.rag.ingest("broken.pdf", b"not a PDF")
