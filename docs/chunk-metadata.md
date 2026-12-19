# Chunk metadata contract

The proposed record lets retrieval trace a result back to its source, filter
eligible passages, and cite the original location. This example describes a
paragraph from the fictional clinic guide in the chunking benchmark. The
timestamps and access labels illustrate the contract.

~~~json
{
  "chunk_id": "clinic-guide:v1:paragraph-v1:002",
  "text": "The emergency contact for the Sunday backup window is radio channel 47. The Sunday backup runs from the equipment room while the appointment desk is closed. An incident that affects patient records needs a written note describing when it started and which terminal showed the problem. Staff should avoid copying record contents into those notes. When a new paper schedule arrives, the shift lead removes the old copy so volunteers have a consistent list of bookings.",
  "source": {
    "document_id": "f4edc0c5ab38cdc4803b7e8a40f4356a98ff07e679e247f896c9f4fce7b5ff9a",
    "filename": "clinic-guide.txt",
    "media_type": "text/plain",
    "page": null,
    "section_path": [],
    "modified_at": null
  },
  "indexed_at": "2026-12-14T17:00:00Z",
  "access_labels": ["operations"],
  "lineage": {
    "extractor_version": "utf8-v1",
    "chunker_version": "paragraph-v1",
    "ordinal": 2,
    "start_word": 95,
    "end_word": 171
  }
}
~~~

| Field | Use |
| --- | --- |
| `chunk_id` | Gives retrieval and citations a stable reference within one source revision and chunker version. Derive it from the document ID, extraction and chunker versions, and ordinal. The example uses a readable ID. |
| `text` | Provides the input for embeddings, reranking, and verbatim citation snippets. |
| `source.document_id`, `filename`, `media_type` | Identify the source revision, label the citation, and retain the source format. The document ID is the SHA-256 of the original bytes. |
| `source.page`, `section_path` | Locate the passage for citation and enable section filters. PDF pages are one-based. Use a null page for text and an empty path when headings are unavailable. |
| `source.modified_at`, `indexed_at` | Keep the source revision time separate from ingestion time. These support freshness filters and reindexing audits. Source modification time is nullable. Store known times in UTC. |
| `access_labels` | Describe principals or groups allowed to retrieve a passage. In a deployment with access control, obtain labels from trusted source policy and enforce them before ranking or context assembly. |
| `lineage` | Reconstruct the segmentation with versioned extraction, a one-based document ordinal, and zero-based, end-exclusive word offsets in the extracted page or whole text. Whitespace normalization makes offsets independent of visual line wrapping. |

The current PostgreSQL schema persists the source document ID, filename,
passage ID, page, snippet, and embedding. The benchmark capture adds word
offsets and strategy-specific IDs. Section paths, timestamps, production
lineage, and access labels are proposed fields. The current API supports
document filtering using `document_id`. [Current schema](../minimal_rag/repositories/schema.py) · [Captured chunks](evidence/chunking-capture.json)
