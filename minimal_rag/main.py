"""FastAPI application setup and lifecycle management."""

import os
import shutil
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from minimal_rag.application.ports import ModelError
from minimal_rag.application.service import RagService
from minimal_rag.gateways.document_text import extract_pages
from minimal_rag.gateways.llama_cpp import LlamaCppGateway
from minimal_rag.repositories.postgres import DEFAULT_DATABASE_URL, PostgresPassageRepository
from minimal_rag.routers.documents import router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize the RAG pipeline for the lifetime of the application.

    Validates the PDF extraction dependency, configures the local embedding
    and chat model endpoints, and connects the RAG pipeline to PostgreSQL.

    Args:
        app: FastAPI application whose state will receive the RAG pipeline.

    Yields:
        Control to the application while it is running.

    Raises:
        RuntimeError: If Poppler's ``pdftotext`` executable is unavailable.
    """
    if not shutil.which("pdftotext"):
        raise RuntimeError("Install pdftotext (poppler-utils) before starting the API.")
    models = LlamaCppGateway(
        os.getenv("RAG_EMBED_URL", "http://127.0.0.1:18081"),
        os.getenv("RAG_CHAT_URL", "http://127.0.0.1:18082"),
    )
    store = PostgresPassageRepository(os.getenv("RAG_DATABASE_URL") or DEFAULT_DATABASE_URL)
    app.state.rag = RagService(store, models, extract_pages)
    yield


app = FastAPI(title="Minimal RAG API", lifespan=lifespan)


@app.exception_handler(ModelError)
async def model_failure(request: Request, error: ModelError) -> JSONResponse:
    """Return a bad-gateway response when a local model request fails.

    Args:
        request: Request that triggered the model error.
        error: Model error containing a safe client-facing description.

    Returns:
        A 502 JSON response with the error detail.
    """
    return JSONResponse(status_code=502, content={"detail": str(error)})


app.include_router(router)
