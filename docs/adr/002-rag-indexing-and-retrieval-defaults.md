# ADR-002. Indexing and retrieval defaults

- **Date** 2026-11-29
- **Status** Accepted for this prototype

## Context

The original prototype chose chunk size, overlap, embedding batch size, and candidate depth as working defaults. The first evaluation used ten passages from short documents, so it could show retrieval behavior but could not exercise the 100-word boundary or a full embedding batch. The parameter benchmark uses longer English and Portuguese texts, a deliberately split evidence sentence, and questions with evidence in several places. [First evaluation](../embedding-evaluation.md) · [Parameter benchmark](../rag-parameter-benchmark.md)

The published studies support testing the interaction between chunk size and the task, comparing overlap against zero, and measuring answer quality separately from retrieval coverage. The measurements are specific to each study’s corpus, retriever, and generator. [Chunk size across datasets](https://arxiv.org/html/2505.21700) · [Overlap and context budget](https://arxiv.org/html/2601.14123) · [Retrieved context and answer quality](https://aclanthology.org/2024.tacl-1.9/)

## Options

| Setting | Options evaluated |
| --- | --- |
| Chunking | 100 words with 25 words of overlap, 100 words with zero overlap, and fixed windows of 128, 256, and 512 tokens with zero overlap |
| Embedding batch size | 4, 8, and 16 chunks per call with the same input |
| Evidence depth | First 2, 4, or 8 cosine hits, and two fixed source-token budgets |
| Upload cap | A separate rejection check at 501 passages, with one normal ingestion timed for context |

## Decision and consequences

Keep 100-word chunks with 25 words of overlap for the prototype. This variant kept eight of eight evidence sets within the first four hits and within 512 source tokens. Removing overlap reduced the index from 15 to 14 chunks and split one annotated citation. Both variants gave the same answers in the three end-to-end probes, with a more complete citation for the boundary case when overlap was enabled.

Keep a default of four returned passages. Two missed one part of a multi-evidence question, and eight added no complete evidence on this fixture. Keep the eight-candidate pool for reranking. The benchmark varied retrieval depth, while the end-to-end checks used the current pool.

Keep batches of eight. All three batch sizes completed every trial, with overlapping timing ranges. The current setting stays between the smaller and larger request payloads tested here.

Keep 500 passages as an operational upload guard. A 501-passage input was rejected before embedding, and one ingestion of 14 passages took 10.10 s. Calibrate the limit against measured ingest time, representative document sizes, and the time users can wait for a synchronous upload. Revisit the chunking defaults when the evaluation includes longer documents, PDF layout variation, and more questions that span boundaries.
