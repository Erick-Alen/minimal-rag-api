# RAG parameter benchmark

The November 29, 2026 run used the project’s local Qwen3-Embedding-0.6B Q8_0 model with six CPU threads, a single llama.cpp slot, and the server prompt cache disabled. Candidate search used exact cosine similarity in PostgreSQL 18.6 with pgvector 0.8.1. Qwen3.5-4B Q4_K_M ran on the integrated GPU for answer checks. The embedding host has an Intel Core i5-13420H and 12 logical CPUs.

## Method

- **Ingestion batch size.** Send the same 16 passages and 1,760 input tokens at batch sizes 4, 8, and 16. Run each size five times after warmup and rotate their order. Time calls to the local embedding endpoint, including response validation. Record the number of embeddings returned and any errors.
- **Chunking and vector retrieval.** Reindex the same five fictional text documents for each variant in a separate PostgreSQL schema. Compare the current 100-word windows with 25-word overlap, 100-word windows with zero overlap, and zero-overlap windows of 128, 256, and 512 tokens. Use the embedding model’s tokenizer. Reuse each query embedding across variants.
- **Candidate depth and context budget.** Take the first 2, 4, or 8 hits from the same cosine order. Complete evidence requires every annotated quote to appear intact in a retrieved passage from its expected document. For the 256- and 512-token budgets, include the longest prefix of hits that fits, counting source tokens only. Keep questions without evidence out of the retrieval denominator.
- **Answers and citations.** Run three probes through the production query pipeline for each 100-word variant with `top_k: 4`, including its reranker. The probes cover evidence crossing the split (Q1), dates in two documents (Q7), and a question whose answer is absent (Q9). Check required answer values and cited evidence, and check for an empty response on Q9. Each probe runs once per variant.

The [fixture](../benchmarks/corpus.json) has eight answerable questions, including two that need multiple passages, and two unsupported questions. The fixture deliberately has a complete sentence crossing the 100-word boundary for one question. It exercises short factual and cross-document queries in English and Portuguese.

## Embedding batches

| Chunks per call | Calls per run | Median time | Range | Valid outputs |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 4 | 9.98 s | 9.78–10.27 s | 80 of 80 |
| 8 | 2 | 9.80 s | 9.69–10.38 s | 80 of 80 |
| 16 | 1 | 10.17 s | 9.64–10.28 s | 80 of 80 |

All 15 trials completed without an embedding error. The ranges overlap, and the observed differences between medians are small relative to the variation. The single-slot run shows no clear throughput benefit from increasing the application batch size on this workload.

A separate full ingestion of a 14-passage text took 10.10 s with the current batch size. Model calls accounted for 10.08 s. The llama.cpp server processed requests in one slot, and `pidstat` showed active CPU use around 334% to 395% over sampled one-second intervals during ingestion. This points to local encoding as the main cost for the tested upload. The ingestion service also rejected a 501-passage input before sending an embedding request or writing the document. We measured the guard at 501 and one ordinary ingest at 14 passages. The run leaves the wait time at 500 passages undetermined.

## Retrieval and source context

Scores count answerable questions with complete evidence. Source tokens at depth four are the median across those eight questions.

| Variant | Stored chunks | First 2 | First 4 | First 8 | Within 256 tokens | Within 512 tokens | Source tokens at depth 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 words, 25 overlap | 15 | 7/8 | 8/8 | 8/8 | 7/8 | 8/8 | 504 |
| 100 words, zero overlap | 14 | 7/8 | 7/8 | 7/8 | 6/8 | 7/8 | 451 |
| 128 tokens | 13 | 4/8 | 4/8 | 5/8 | 4/8 | 4/8 | 484 |
| 256 tokens | 8 | 7/8 | 7/8 | 7/8 | 5/8 | 7/8 | 854 |
| 512 tokens | 5 | 8/8 | 8/8 | 8/8 | 1/8 | 7/8 | 1,167 |

- The Q1 sentence spans words 96 to 107. Overlap put that sentence in the first hit. The zero-overlap version split the sentence across consecutive chunks. Retrieving eight chunks still did not surface one intact copy.
- With the current chunking, Q8 needed evidence at ranks 1 and 3. Increasing depth from two to four recovered it. Depth eight added no complete evidence on this set.
- The 512-token variant reached eight out of eight at depth four with more source text per request. Under the same 512-token budget it missed one question. Its five chunks also make depth eight equivalent to reading the entire corpus.

## Answer and citation checks

| Case | 25-word overlap | Zero overlap |
| --- | --- | --- |
| Q1. Emergency radio channel | Returned channel 47 and cited the complete evidence sentence. | Returned channel 47 and cited the phrase with the channel. The citation starts partway through the sentence, so the strict full-quote check failed. |
| Q7. Months between two end dates | Returned nine months and cited both documents. | Returned nine months and cited both documents. |
| Q9. Dashboard deployment hospital | Returned an empty answer and no citations. | Returned an empty answer and no citations. |

The strict check passed three of three cases with overlap and two of three without it. The values and abstention were the same in both variants. The difference was citation completeness. These three outcome checks are a small diagnostic, and the five source documents are fictional text. Diverse PDF layouts and larger corpora remain outside this run.

## Reproduce

Start the embedding and chat servers and a PostgreSQL database with pgvector. Pass the local service addresses and a database URL to the runner. The role needs permission to create the extension and temporary schemas in the selected benchmark database.

~~~bash
RAG_EMBED_URL=http://127.0.0.1:18091 \
RAG_CHAT_URL=http://127.0.0.1:18092 \
RAG_DATABASE_URL=postgresql://rag:rag@127.0.0.1:15432/rag \
  uv run --locked python -m benchmarks.run --output .data/rag-parameter-benchmark.json
~~~

The runner writes timing, complete ranked passages, annotated evidence ranks, and generation results to the capture and drops the temporary schemas. Start from the [embedding setup](embedding-decision.md) for the model and normalization details.

To repeat the ingestion check, concatenate the five fixture documents and time a fresh `RagService.ingest()` call, also timing its calls to `LlamaCppGateway.embed()`. For the limit check, pass `"record " * (100 + 75 * 500)` as a fresh TXT upload and verify that it raises `DocumentError` before calling the model. The local captures for this run are `.data/rag-parameter-benchmark-2026-11-29.json` and `.data/rag-parameter-followup-2026-11-29.json`.
