"""Reproduce the retrieval and embedding batch comparisons with local services."""

import argparse
import hashlib
import json
import os
from contextlib import contextmanager
from datetime import UTC, datetime
from itertools import accumulate, batched
from pathlib import Path
from time import perf_counter
from typing import Any
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from pydantic import TypeAdapter

from minimal_rag.application.chunking import chunk_pages, segment_text
from minimal_rag.application.models import SearchHit
from minimal_rag.application.ports import ModelError
from minimal_rag.application.service import RagService
from minimal_rag.gateways.document_text import extract_pages
from minimal_rag.gateways.llama_cpp import LlamaCppGateway
from minimal_rag.repositories.postgres import DEFAULT_DATABASE_URL, PostgresPassageRepository

FIXTURE = Path(__file__).with_name("corpus.json")
VARIANTS = ("words-100-overlap-25", "words-100-overlap-0", "tokens-128", "tokens-256", "tokens-512")
BATCHES = (4, 8, 16)
DEPTHS = (2, 4, 8)
TOKEN_BUDGETS = (256, 512)
ANSWER_CASES = {"Q1", "Q7", "Q9"}
Object = dict[str, Any]
TOKEN_LIST = TypeAdapter(list[int])


@contextmanager
def isolated_store(database_url: str):
    schema = f"rag_bench_{uuid4().hex}"
    with psycopg.connect(database_url) as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    try:
        yield PostgresPassageRepository(
            make_conninfo(database_url, options=f"-c search_path={schema},public")
        )
    finally:
        with psycopg.connect(database_url) as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def tokenize(models: LlamaCppGateway, text: str) -> list[int]:
    response = models._post(
        models.embedding_url, "/tokenize", {"content": text, "add_special": False}
    )
    return TOKEN_LIST.validate_python(response["tokens"], strict=True)


def chunks_for(models: LlamaCppGateway, text: str, variant: str) -> list[str]:
    if variant == VARIANTS[0]:
        return [chunk for _, chunk in chunk_pages([(None, text)])]
    if variant == VARIANTS[1]:
        return [chunk.snippet for chunk in segment_text(text, "fixed")]
    size = int(variant.removeprefix("tokens-"))
    chunks = [
        models._post(models.embedding_url, "/detokenize", {"tokens": tokens})["content"]
        for tokens in batched(tokenize(models, text), size)
    ]
    if "".join(chunks) != text:
        raise ValueError("Token chunk decoding changed the source text.")
    return [" ".join(chunk.split()) for chunk in chunks if chunk.strip()]


def batch_trials(models: LlamaCppGateway, texts: list[str]) -> list[Object]:
    counts = [len(tokenize(models, chunk)) for chunk in texts]
    models.embed(texts[:2])
    results: list[Object] = []
    for repeat in range(5):
        offset = repeat % len(BATCHES)
        for size in BATCHES[offset:] + BATCHES[:offset]:
            trial: Object = {
                "batch": size,
                "repeat": repeat + 1,
                "chunks_requested": len(texts),
                "chunks_embedded": 0,
                "calls": 0,
                "input_tokens": sum(counts),
                "max_tokens_per_call": max(map(sum, batched(counts, size))),
            }
            started = perf_counter()
            try:
                for group in batched(texts, size):
                    trial["calls"] += 1
                    trial["chunks_embedded"] += len(models.embed(list(group)))
            except ModelError as exc:
                trial["error"] = str(exc)
            trial["seconds"] = round(perf_counter() - started, 4)
            results.append(trial)
            print("batch", trial, flush=True)
    return results


def rank_evidence(case: Object, hits: list[SearchHit]) -> list[Object]:
    return [
        {
            **evidence,
            "ranks": [
                rank
                for rank, hit in enumerate(hits, 1)
                if hit.filename == evidence["document"] and evidence["quote"] in hit.snippet
            ],
        }
        for evidence in case["evidence"]
    ]


def complete_evidence_at(evidence: list[Object], depth: int) -> bool | None:
    if not evidence:
        return None
    return all(any(rank <= depth for rank in row["ranks"]) for row in evidence)


def capture_retrieval(
    store: PostgresPassageRepository, cases: list[Object], vectors: list[list[float]]
) -> list[Object]:
    records = []
    for case, vector in zip(cases, vectors, strict=True):
        hits = store.find_nearest(vector, max(DEPTHS), None)
        evidence = rank_evidence(case, hits)
        records.append(
            {
                "id": case["id"],
                "hits": [hit.model_dump() for hit in hits],
                "evidence": evidence,
                "complete_at": {depth: complete_evidence_at(evidence, depth) for depth in DEPTHS}
                if evidence
                else None,
            }
        )
    return records


def annotate_context_budgets(capture: Object, models: LlamaCppGateway) -> None:
    counts: dict[str, int] = {}
    for variant in capture["variants"].values():
        for record in variant["retrieval"]:
            chunks: list[str] = [hit["snippet"] for hit in record["hits"]]
            for snippet in chunks:
                if snippet not in counts:
                    counts[snippet] = len(tokenize(models, snippet))
            totals = list(accumulate(counts[chunk] for chunk in chunks))
            record["tokens_at_4"] = sum(counts[chunk] for chunk in chunks[:4])
            record["complete_within_tokens"] = {
                budget: complete_evidence_at(
                    record["evidence"], sum(total <= budget for total in totals)
                )
                for budget in TOKEN_BUDGETS
            }


def capture_answers(rag: RagService, cases: list[Object]) -> list[Object]:
    records = []
    for case in cases:
        started = perf_counter()
        record: Object = {"id": case["id"]}
        try:
            result = rag.query(case["question"], 4)
        except ModelError as exc:
            record.update(error=str(exc), passed=False)
        else:
            answer = result.answer
            citations = result.citations
            if case["evidence"]:
                passed = bool(answer) and all(
                    term.casefold() in (answer or "").casefold() for term in case["answer_terms"]
                )
                passed &= all(
                    any(
                        source.filename == evidence["document"]
                        and evidence["quote"] in source.snippet
                        for source in citations
                    )
                    for evidence in case["evidence"]
                )
            else:
                passed = answer is None and not citations
            record.update(**result.model_dump(), passed=passed)
        record["seconds"] = round(perf_counter() - started, 4)
        records.append(record)
        print("answer", record["id"], record["passed"], record["seconds"], flush=True)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url", default=os.getenv("RAG_DATABASE_URL", DEFAULT_DATABASE_URL)
    )
    parser.add_argument("--embed-url", default=os.getenv("RAG_EMBED_URL", "http://127.0.0.1:18091"))
    parser.add_argument("--chat-url", default=os.getenv("RAG_CHAT_URL", "http://127.0.0.1:18092"))
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    fixture = json.loads(FIXTURE.read_text())
    texts = {name: " ".join(paragraphs) for name, paragraphs in fixture["documents"].items()}
    cases = fixture["queries"]
    models = LlamaCppGateway(options.embed_url, options.chat_url)
    result: Object = {
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "variants": {},
        "answers": {},
    }

    def save() -> None:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")

    baseline_chunks = [
        chunk for text in texts.values() for chunk in chunks_for(models, text, VARIANTS[0])
    ]
    batch_input = [*baseline_chunks, cases[0]["evidence"][0]["quote"]]
    result["batch_trials"] = batch_trials(models, batch_input)
    save()
    vectors = [models.embed_query(case["question"]) for case in cases]
    baseline, no_overlap, *_ = VARIANTS
    for variant in VARIANTS:
        with isolated_store(options.database_url) as store:
            chunk_counts = {}
            for name, text in texts.items():
                if variant == baseline:
                    receipt = RagService(store, models, extract_pages).ingest(name, text.encode())
                else:
                    chunks = chunks_for(models, text, variant)
                    embeddings = [
                        vector
                        for group in batched(chunks, 8)
                        for vector in models.embed(list(group))
                    ]
                    receipt = store.save_document(
                        hashlib.sha256(text.encode()).hexdigest(),
                        name,
                        [(None, chunk) for chunk in chunks],
                        embeddings,
                    )
                chunk_counts[name] = receipt.passages
            variant_result = {
                "chunk_counts": chunk_counts,
                "retrieval": capture_retrieval(store, cases, vectors),
            }
            result["variants"][variant] = variant_result
            print("retrieval", variant, sum(chunk_counts.values()), flush=True)
            save()
            if variant in (baseline, no_overlap):
                answer_cases = [case for case in cases if case["id"] in ANSWER_CASES]
                result["answers"][variant] = capture_answers(
                    RagService(store, models, extract_pages), answer_cases
                )
                save()
    annotate_context_budgets(result, models)
    save()


if __name__ == "__main__":
    main()
