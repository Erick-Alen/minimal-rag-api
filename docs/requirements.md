# Minimal RAG API requirements

The API accepts document uploads and answers questions using retrieved passages. Each answer includes source snippets that users can check against the original document. The requirements below define the API behavior, how retrieval is evaluated, and what evidence is recorded for each capability.

## Requirements and verification

| Requirement | Evidence | Recorded result |
| --- | --- | --- |
| Document question answering with cited evidence | [Five captured queries](query-examples.md) | Includes requests, retrieved passages, responses, and citations. |
| At least ten baseline failures with a category and cause hypothesis | [Fictional baseline failure log](baseline-failures.md) | 15 observed failures from 20 probes. |
| Embedding creation and storage | [Schema and three stored records](embedding-evaluation.md#embedding-creation-and-storage) | Verified against PostgreSQL and pgvector. |
| Embedding retrieval behavior | [Eight vector searches](embedding-evaluation.md#eight-vector-searches) | Six related queries, two unrelated queries, top-three results, and four explained observations. |
| Embedding selection criteria | [One-page decision memo](embedding-decision.md) | Records the chosen model and its trade-offs. |
| Parameter evaluation and architecture decisions | [Benchmark](rag-parameter-benchmark.md), [runtime ADR](adr/001-keep-python-for-the-rag-api.md), [parameter ADR](adr/002-rag-indexing-and-retrieval-defaults.md) | Compares five chunking variants, three batch sizes, retrieval depth, and context budgets. |
| Compare fixed, overlapping, and paragraph-based chunking | [Chunking evaluation](chunking-evaluation.md) | Five documents with boundaries and full chunks, and 15 ranked query comparisons. |
| Define chunk metadata for retrieval and citations | [Chunk metadata contract](chunk-metadata.md) | JSON example and field rationale for source, section, timestamps, access labels, and lineage. |
| Defensive check for instructions in retrieved text | [Method, results, and limitations](document-instructions-check.md) | Two of four cases passed. Both variants failed to abstain when the requested location was unspecified. |

## Document question answering

- Load a PDF with extractable text or a UTF-8 text file.
- Retrieve passages relevant to the question. Use the optional `document_id` to restrict retrieval to a single upload.
- Generate an answer from the retrieved passages and return the cited source snippets. Each citation includes the filename, passage identifier, and PDF page when available.
- Return an empty answer when the model identifies insufficient evidence or retrieval returns no passages.

The [five captured queries](query-examples.md) show the input, retrieved passages, final answer, and source citations using the [fictional workshop guide](../examples/workshop-guide.pdf).

## Embedding storage and retrieval

- Generate and store embeddings with the passage text and source metadata. Record the schema and three stored examples. [Storage evidence](embedding-evaluation.md#embedding-creation-and-storage)
- Run eight vector searches covering related and unrelated questions. Record the top passages and explain at least three unexpected results. [Retrieval evidence](embedding-evaluation.md#eight-vector-searches)
- Record the chosen model and its tradeoffs for relevance, latency, cost, language fit, and operations. [Decision memo](embedding-decision.md)

## Instructions in retrieved documents

- Compare fictional documents that express the same facts in descriptive and imperative wording. Confirm the fixture reaches generation, verify the answer and citation against the question, and check abstention when evidence is missing. [Defensive check and observed results](document-instructions-check.md)

## Baseline failure log

Record at least ten observed failures with the query, primary category, observed result, and a hypothesis for the cause. The categories are retrieval miss, irrelevant context, unsupported answer, and citation weakness. Use fictional documents so the examples can be replayed from the repository. [Baseline failure log](baseline-failures.md)
