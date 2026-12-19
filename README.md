# Minimal RAG API

A local Python prototype for asking questions about documents. Upload a PDF with extractable text or a UTF-8 text file, ask a question, and get an answer with citations to the source passages. Each PDF citation includes the filename, the page number, and a snippet.

## Try it

1. Start the API and model servers using the instructions below.
2. Open [Swagger UI](http://127.0.0.1:18080/docs) and upload your file with `POST /documents`. You can use the [fictional workshop guide](examples/workshop-guide.pdf).
3. Send a question to `POST /query`. To restrict the question to the uploaded file, include the `document_id` from the upload response.

The same flow with curl:

~~~bash
curl --fail-with-body -sS http://127.0.0.1:18080/documents \
  -F 'file=@examples/workshop-guide.pdf'

curl --fail-with-body -sS http://127.0.0.1:18080/query \
  -H 'Content-Type: application/json' \
  -d '{"question":"What time do the participant doors open?"}'
~~~

Send the same query body to `POST /search` to inspect the retrieved passages. `top_k` accepts 1 to 8 and defaults to 4. When there are more matches than requested and `top_k` is below 8, the local model reranks up to eight cosine matches. The reported scores are cosine similarities. A query without `document_id` searches all indexed documents.

Before returning a claim, the API checks that its quoted evidence occurs in the retrieved passage. Check the cited snippet when the answer depends on a relationship, such as which project used a technology. A partial answer can identify facts the sources leave unspecified. If generation yields no usable evidence, the API returns `"answer": null` and an empty `citations` list.

For supported English and Portuguese questions about the difference in months between two dates, the API extracts and cites both dates, then subtracts their calendar months. The calculation uses month and year.

## Start the local models

The API uses PostgreSQL with pgvector and the local [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server). Download the two GGUF files into `.models/`. Use the Q8_0 embedding model and the Q4_K_M chat model. [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF) · [Qwen3.5-4B](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF)

From the repository root, start each model in its own terminal.

~~~bash
llama-server -m .models/Qwen3-Embedding-0.6B-Q8_0.gguf \
  --alias qwen3-embedding-0.6b-q8 --embedding --pooling last \
  --host 127.0.0.1 --port 18081 -np 1 -c 4096
~~~

~~~bash
llama-server -m .models/Qwen3.5-4B-Q4_K_M.gguf \
  --alias qwen3.5-4b --reasoning off \
  --host 127.0.0.1 --port 18082 -np 1 -c 4096
~~~

### Run the API on the host

Install Python 3.12 or newer, [uv](https://docs.astral.sh/uv/getting-started/installation/), and Poppler's `pdftotext`. Start the database and API from the repository root.

~~~bash
docker compose up -d --wait db
uv sync --locked
uv run --locked uvicorn minimal_rag.main:app --host 127.0.0.1 --port 18080 --reload
~~~

The API defaults to the local Compose database on port `15432`. Set `RAG_DATABASE_URL` to use a different PostgreSQL database or port. If the containerized API is already running, choose another host API port, such as `18085`.

### Run the API and PostgreSQL in Docker

Start Docker Engine on Linux and install Docker Compose. The API container uses host networking so it can reach the models on the host's loopback address. PostgreSQL runs in its own container and publishes port `15432` on the host's loopback address. [Docker host networking](https://docs.docker.com/engine/network/drivers/host/)

~~~bash
docker compose up --build -d --wait
~~~

The API opens on [Swagger UI](http://127.0.0.1:18080/docs). PostgreSQL stores embeddings as `vector(1024)` and ranks candidates by exact cosine similarity. The `postgres_data` volume retains the index across container recreation and `docker compose down`. The host and containerized API use the same index by default. [pgvector distance operators](https://github.com/pgvector/pgvector#querying)

Set `RAG_API_PORT` or `RAG_POSTGRES_PORT` before starting Compose if those ports are busy. Set `RAG_EMBED_URL` and `RAG_CHAT_URL` in either mode to use other model server addresses.

### Reload the containerized API on code changes

Start the stack with the development override.

~~~bash
docker compose -f compose.yaml -f compose.dev.yaml up --build -d --wait
~~~

The override mounts `minimal_rag/` read-only from the host. Uvicorn reloads the API when Python files in that directory change. If you change `pyproject.toml`, `uv.lock`, or the Dockerfile, run the command again to rebuild the image.

### Inspect the PostgreSQL index

Inspect the PostgreSQL index with the bundled client:

~~~bash
docker compose exec db psql -U rag -d rag
~~~

~~~sql
SELECT id, filename FROM documents ORDER BY filename;

SELECT id, document_id, page, left(snippet, 250) AS preview,
       vector_dims(embedding) AS embedding_dimensions
FROM passages
ORDER BY id
LIMIT 10;
~~~

## Project layout

Start at [`minimal_rag/main.py`](minimal_rag/main.py). It builds the FastAPI application,
registers the routes, and supplies the concrete dependencies to the RAG service.
The Uvicorn entry point is `minimal_rag.main:app`.

~~~text
minimal_rag/
  main.py                  # FastAPI entry point and dependency wiring
  routers/
    documents.py           # HTTP methods, paths, and controller bindings
  controllers/
    documents.py           # Request validation and calls to the RAG service
  application/
    service.py             # RAG use cases, answer assembly, and citation checks
    chunking.py            # Word windows, overlap, and paragraph segmentation
    ingestion.py           # Ingestion limits, batching, and indexing
    retrieval.py           # Vector retrieval and reranking policy
    dates.py               # Date parsing and calendar month arithmetic
    models.py              # Records shared across the application
    ports.py               # Contracts for repository, model, and text extraction
  repositories/
    postgres.py            # PostgreSQL transactions, SQL queries, and row mapping
    schema.py              # PostgreSQL tables, pgvector extension, and index
  gateways/
    llama_cpp.py           # Model endpoints, prompts, and response validation
    document_text.py       # PDF extraction with Poppler and UTF-8 text decoding
tests/                     # Regression tests
benchmarks/                # Reproducible evaluation scripts
examples/                  # Fictional PDF and text files
docs/                      # Requirements, examples, and evaluation reports
~~~

For uploads, the controller passes the filename and bytes to the service.
Ingestion extracts text through the document gateway, splits it into passages,
embeds them through the model gateway, and saves them through the repository.
For questions, retrieval embeds the question, searches pgvector, and reranks
candidates when needed. The service then verifies the generated citations
against the retrieved passages before the controller returns the response.

Define HTTP methods and paths in the router. Handle requests in the controller.
Change RAG behavior in the application,
storage queries and tables in the repository, and model-specific instructions
and payloads in the model gateway. `application/models.py` contains records such
as answers and citations. The PostgreSQL schema lives in `repositories/schema.py`.

The original `app:app` entry point forwards to `minimal_rag.main:app`.

## Evaluation and validation

The [chunking evaluation](docs/chunking-evaluation.md) compares three segmentation strategies on the same five documents. The [metadata contract](docs/chunk-metadata.md) describes source, access, and lineage fields.

The [parameter benchmark](docs/rag-parameter-benchmark.md) compares chunking, retrieval depth, and embedding batches. See the ADRs for [the API runtime](docs/adr/001-keep-python-for-the-rag-api.md) and [indexing and retrieval defaults](docs/adr/002-rag-indexing-and-retrieval-defaults.md).

See the [requirements](docs/requirements.md), [five captured queries](docs/query-examples.md), and [fictional baseline failure log](docs/baseline-failures.md). The [real-data failure log](docs/real-data-failure-log.md) records the earlier résumé run as a separate case study. The [repair plan](docs/fix-plan.md) defines how to verify each group of failures, and the [repair report](docs/fix-report.md) records the results. The tests use deterministic model stubs and a temporary schema per test in PostgreSQL. Start the database before running them.

~~~bash
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked ty check
docker compose up -d --wait db
uv run --locked python -m unittest -v
~~~

Set `RAG_TEST_DATABASE_URL` to use a different PostgreSQL instance for the tests.
