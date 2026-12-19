# Embedding selection decision

**Decision.** Use Qwen3-Embedding-0.6B in Q8_0 GGUF format on a local CPU through llama.cpp. Use last-token pooling and 1,024 L2-normalized dimensions. PostgreSQL stores these vectors in pgvector and retrieves candidates by exact cosine similarity. The same embedding model encodes both chunks and queries. The query includes a short retrieval instruction. [Model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) · [Measured retrieval results](embedding-evaluation.md)

| Criterion | Evidence and tradeoff |
| --- | --- |
| Relevance | The top three contained the intended topic for all six related probes. The timeline needed two passages, and the dashboard passage left the requested hospital unspecified despite a high score. Judge future models by whether the necessary evidence appears in the same top-`k` window, including the correct subject and facts for multi-part questions. |
| Latency | Eight sequential, warmed `/search` calls on the development machine took 94 to 185 ms, with a median of 106 ms. This includes query embedding and the PostgreSQL search over ten passages. Generation and reranking were outside the measurement. Four PDF passages took 2.20 s to ingest in one fresh run. Measure ingestion and query latency separately on a larger corpus before changing models for performance. |
| Cost | Embedding requests go to a local server with no per-request provider charge. The GGUF file occupies about 610 MiB. CPU, memory, and electricity are local costs. A hosted alternative would need to justify usage fees and the handling of document text outside the machine. |
| Language fit | The model supports multilingual retrieval. Two Portuguese queries found the intended English passage at rank one in this run. A replacement should be checked on both Portuguese and English documents and queries, including paraphrases. [Model capabilities](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B#model-overview) |
| Operational simplicity | The API uses one local embedding endpoint and a fixed-width PostgreSQL column. Records currently lack a per-row model version. A model or dimension change requires rebuilding the index from a consistent set of embeddings. |

**Tradeoff accepted.** Keep the existing local model for the prototype. This run exercised one model on a small fictional corpus. A controlled comparison with a replacement should hold the chunks, queries, and candidate budget fixed, then compare evidence at top `k`, latency, and operating cost.
