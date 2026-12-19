# ADR-001. Python for the RAG API

- **Date** 2026-11-29
- **Status** Accepted for this prototype

## Context

The original brief asked for a small Python API that could ingest documents, retrieve passages, and return answers with citations. The application delegates PDF extraction to Poppler, embeddings and generation to llama.cpp over HTTP, and similarity search to PostgreSQL with pgvector. The choice of API language leaves those services available from either runtime. [API startup](../../minimal_rag/main.py) · [Model client](../../minimal_rag/gateways/llama_cpp.py) · [PostgreSQL queries](../../minimal_rag/repositories/postgres.py)

## Options

| Option | Benefits | Costs |
| --- | --- | --- |
| Keep Python with FastAPI | Reuse the working routes, request validation, OpenAPI documentation, typed citation records, and test suite. Keep evaluation scripts in the same language as the pipeline they exercise. | Maintain a Python environment in projects whose other services may use TypeScript. The synchronous HTTP and database clients still need explicit timeouts and appropriate worker capacity. |
| Build the API in Node.js with TypeScript | Invoke the existing model endpoints with `fetch`, run parameterized pgvector queries with a PostgreSQL driver, and share validation or API conventions with a TypeScript application where that integration is useful. | Port the upload, ingestion, date handling, citation verification, and tests. Pick equivalents for runtime validation and OpenAPI generation. |

The relevant capabilities are available in both ecosystems. [FastAPI request bodies](https://fastapi.tiangolo.com/tutorial/body/) · [Node.js fetch](https://nodejs.org/api/globals.html#fetch) · [Node PostgreSQL queries](https://node-postgres.com/features/queries)

I sent the same one-element input to the running Qwen `/v1/embeddings` endpoint using Node.js v24.11.0 and the existing Python client. After L2 normalization, both returned the same 1,024 components. The probe verifies client compatibility for one embedding request. A framework performance comparison would require full API implementations.

## Decision and consequences

Keep Python with FastAPI. The initial language requirement, the existing implementation, and the ability to exercise the actual pipeline from the evaluation runner justify the choice at the current scope. Reconsider when an existing TypeScript service needs to own the RAG workload or when shared tooling offers a concrete maintenance benefit.

An API rewrite would primarily change the orchestration layer. Model weights, embedding dimensions, vector distance, and persisted passages can stay in the same services if the port preserves their input and output contracts. A comparison of API runtimes would need equivalent implementations and the same document workload, concurrency, model endpoints, and database.
