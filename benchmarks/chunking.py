"""Compare exact vector retrieval for three chunking strategies on one fixture corpus."""

import argparse
import hashlib
import json
import os
from dataclasses import asdict
from datetime import UTC, datetime
from itertools import batched
from pathlib import Path

from benchmarks.run import (
    FIXTURE,
    Object,
    annotate_context_budgets,
    capture_retrieval,
    isolated_store,
)
from minimal_rag.application.chunking import STRATEGIES, segment_text
from minimal_rag.gateways.llama_cpp import LlamaCppGateway
from minimal_rag.repositories.postgres import DEFAULT_DATABASE_URL

EXTRA_QUERIES = Path(__file__).with_name("chunking-queries.json")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--embed-url", default=os.getenv("RAG_EMBED_URL", "http://127.0.0.1:18091"))
    parser.add_argument(
        "--database-url", default=os.getenv("RAG_DATABASE_URL", DEFAULT_DATABASE_URL)
    )
    options = parser.parse_args()
    fixture = json.loads(FIXTURE.read_text())
    cases = fixture["queries"] + json.loads(EXTRA_QUERIES.read_text())
    texts = {name: "\n\n".join(paragraphs) for name, paragraphs in fixture["documents"].items()}
    for case in cases:
        for evidence in case["evidence"]:
            source = " ".join(texts[evidence["document"]].split())
            if evidence["quote"] not in source:
                raise ValueError(f"Invalid evidence annotation for {case['id']}")

    models = LlamaCppGateway(options.embed_url, "")
    vectors = [models.embed_query(case["question"]) for case in cases]
    capture: Object = {
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "embedding_model": "Qwen3-Embedding-0.6B Q8_0",
        "queries": cases,
        "variants": {},
    }
    for strategy in STRATEGIES:
        chunks: list[Object] = []
        with isolated_store(options.database_url) as store:
            for name, text in texts.items():
                spans = segment_text(text, strategy)
                embeddings = [
                    vector
                    for batch in batched(spans, 8)
                    for vector in models.embed([span.snippet for span in batch])
                ]
                indexed = store.save_document(
                    hashlib.sha256(text.encode()).hexdigest(),
                    name,
                    [(None, span.snippet) for span in spans],
                    embeddings,
                )
                if indexed.passages != len(spans):
                    raise ValueError(f"Incomplete indexing for {strategy} and {name}")
                chunks.extend(
                    {
                        "id": f"{name.removesuffix('.txt')}:{number}",
                        "filename": name,
                        **asdict(span),
                    }
                    for number, span in enumerate(spans, 1)
                )
            retrieval = capture_retrieval(store, cases, vectors)
        for record, case in zip(retrieval, cases, strict=True):
            quotes = case["evidence"]
            record["intact_in_index"] = (
                all(
                    any(
                        chunk["filename"] == quote["document"]
                        and quote["quote"] in chunk["snippet"]
                        for chunk in chunks
                    )
                    for quote in quotes
                )
                if quotes
                else None
            )
        capture["variants"][strategy] = {"chunks": chunks, "retrieval": retrieval}
        print(f"{strategy}: {len(chunks)} chunks, {len(retrieval)} queries", flush=True)

    annotate_context_budgets(capture, models)
    for variant in capture["variants"].values():
        chunk_ids = {
            (chunk["filename"], chunk["snippet"]): chunk["id"] for chunk in variant["chunks"]
        }
        if len(chunk_ids) != len(variant["chunks"]):
            raise ValueError("The capture requires unique fixture chunks within a document.")
        for record in variant["retrieval"]:
            record["hits"] = [
                {"chunk_id": chunk_ids[hit["filename"], hit["snippet"]], "score": hit["score"]}
                for hit in record["hits"]
            ]
    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_text(json.dumps(capture, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
