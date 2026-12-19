import hashlib
from itertools import batched

from minimal_rag.application.chunking import chunk_pages
from minimal_rag.application.models import IndexedDocument
from minimal_rag.application.ports import (
    DocumentError,
    ExtractPages,
    ModelGateway,
    PassageRepository,
)


def index_document(
    store: PassageRepository,
    models: ModelGateway,
    extract_pages: ExtractPages,
    filename: str,
    content: bytes,
) -> IndexedDocument:
    document_id = hashlib.sha256(content).hexdigest()
    indexed = store.get_document(document_id)
    if indexed is not None:
        return indexed

    passages = chunk_pages(extract_pages(filename, content))
    if not passages:
        raise DocumentError("The file contains no extractable text.")
    if len(passages) > 500:
        raise DocumentError("The file exceeds the 500-passage limit.")

    embeddings = [
        vector
        for batch in batched(passages, 8)
        for vector in models.embed([snippet for _, snippet in batch])
    ]
    return store.save_document(document_id, filename, passages, embeddings)
