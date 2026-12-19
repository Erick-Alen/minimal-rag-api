from minimal_rag.application.models import SearchHit
from minimal_rag.application.ports import ModelError, ModelGateway, PassageRepository

_RANK_CANDIDATES = 8


def retrieve(
    store: PassageRepository,
    models: ModelGateway,
    question: str,
    top_k: int,
    document_id: str | None,
) -> list[SearchHit]:
    if not store.has_passages(document_id):
        return []
    query_vector = models.embed_query(question)
    hits = store.find_nearest(query_vector, max(top_k, _RANK_CANDIDATES), document_id)
    if top_k >= _RANK_CANDIDATES or len(hits) <= top_k:
        return hits[:top_k]
    candidates = {hit.passage_id: hit for hit in hits[:_RANK_CANDIDATES]}
    passages: list[dict[str, object]] = [
        {"passage_id": key, "snippet": candidates[key].snippet} for key in sorted(candidates)
    ]
    ranked = models.rank(question, passages, top_k)
    if any(key not in candidates for key in ranked):
        raise ModelError("The ranking model returned a passage outside its candidates.")
    neighbors = [
        neighbor
        for key in ranked
        for neighbor in (key - 1, key + 1)
        if neighbor in candidates
        and candidates[neighbor].document_id == candidates[key].document_id
    ]
    ordered = dict.fromkeys([*ranked, *neighbors, *candidates])
    return [candidates[key] for key in ordered][:top_k]
