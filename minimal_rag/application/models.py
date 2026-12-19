from pydantic import BaseModel


class IndexedDocument(BaseModel):
    document_id: str
    filename: str
    passages: int


class Citation(BaseModel):
    passage_id: int
    document_id: str
    filename: str
    page: int | None
    snippet: str


class SearchHit(Citation):
    score: float


class Answer(BaseModel):
    answer: str | None
    citations: list[Citation]


class SourceQuote(BaseModel):
    passage_id: int
    quote: str


class MonthEndpoint(SourceQuote):
    date_label: str


class ReviewedClaim(BaseModel):
    evidence: list[SourceQuote]
    text: str


class ReviewedAnswer(BaseModel):
    claims: list[ReviewedClaim]
    missing: str | None
