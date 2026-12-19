from pathlib import Path
from typing import Annotated

from fastapi import Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field, StringConstraints

from minimal_rag.application.models import Answer, IndexedDocument, SearchHit
from minimal_rag.application.ports import DocumentError
from minimal_rag.application.service import RagService

MAX_FILE_BYTES = 10 * 1024 * 1024


class Query(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    top_k: int = Field(default=4, ge=1, le=8)
    document_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")] | None = None


def get_rag(request: Request) -> RagService:
    rag: object = request.app.state.rag
    if not isinstance(rag, RagService):
        raise RuntimeError("The document index has not been initialized.")
    return rag


RagDependency = Annotated[RagService, Depends(get_rag)]


def upload_document(rag: RagDependency, file: Annotated[UploadFile, File()]) -> IndexedDocument:
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "The file exceeds 10 MiB.")
    filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    if Path(filename).suffix.lower() not in {".pdf", ".txt"}:
        raise HTTPException(415, "Upload a PDF or TXT file.")
    try:
        return rag.ingest(filename, content)
    except DocumentError as error:
        raise HTTPException(422, str(error)) from error


def search(rag: RagDependency, query: Query) -> list[SearchHit]:
    return rag.search(query.question, query.top_k, document_id=query.document_id)


def query_document(rag: RagDependency, query: Query) -> Answer:
    return rag.query(query.question, query.top_k, document_id=query.document_id)
