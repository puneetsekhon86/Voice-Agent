"""Reciprocal Rank Fusion (RRF) for combining vector and keyword search rankings."""

from __future__ import annotations

from app.model.rag import RetrievedChunk

DEFAULT_RRF_K = 60


def reciprocal_rank_fusion(
    ranked_lists: list[list[RetrievedChunk]],
    *,
    k: int = DEFAULT_RRF_K,
    top_k: int | None = None,
) -> list[RetrievedChunk]:
    """Fuse multiple ranked lists of RetrievedChunk using Reciprocal Rank Fusion.

    Formula:
        rrf_score(chunk) = sum(1 / (k + rank))  for each list where chunk appears
        (where `rank` is 1-based: 1, 2, 3, ...)

    TODO:
    1. Validate `k > 0` (raise `ValueError` otherwise).
    2. Initialize two dicts keyed by `chunk_id`:
       - `scores: dict[str, float] = {}`
       - `merged: dict[str, RetrievedChunk] = {}`
    3. For each `ranked` list in `ranked_lists`:
       - For `rank, chunk` in `enumerate(ranked, start=1)`:
         a. Add `1.0 / (k + rank)` to `scores[chunk.chunk_id]`.
         b. If `chunk.chunk_id` is not yet in `merged`, store `chunk.model_copy()`.
         c. Otherwise, preserve any score fields populated by the other retriever
            (e.g., if `merged[cid].fts_score is None and chunk.fts_score is not None`,
            copy `fts_score`; same for `cosine_distance`, `cosine_similarity`, `euclidean_distance`).
    4. Sort unique `chunk_id`s by `scores[cid]` descending (tie-break deterministically by `cid`).
    5. Build the final list with `rrf_score=round(scores[cid], 6)` set on each chunk.
    6. If `top_k is not None`, slice `[:top_k]`, and return the list.
    """
    if k <=0:
        raise ValueError('k  must be > 0')
    scores: dict[str, float] = {}
    merged: dict[str, RetrievedChunk] = {}

    # This is an important step.  Do a dry run 

    for ranked in ranked_lists:
        for rank, chunk in enumerate(ranked, start=1):
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + 1.0 / (k + rank)
            if chunk.chunk_id not in merged:
                merged[chunk.chunk_id] = chunk.model_copy()
            else:
                # keep any scores that the other retriever populated
                if chunk.fts_score is not None and merged[chunk.chunk_id].fts_score is None:
                    merged[chunk.chunk_id].fts_score = chunk.fts_score
                if chunk.cosine_distance is not None and merged[chunk.chunk_id].cosine_distance is None:
                    merged[chunk.chunk_id].cosine_distance = chunk.cosine_distance
                if chunk.cosine_similarity is not None and merged[chunk.chunk_id].cosine_similarity is None:
                    merged[chunk.chunk_id].cosine_similarity = chunk.cosine_similarity
                if chunk.euclidean_distance is not None and merged[chunk.chunk_id].euclidean_distance is None:
                    merged[chunk.chunk_id].euclidean_distance = chunk.euclidean_distance

    # Sort unique chunk_ids by scores[cid] descending (tie-break deterministically by cid)
    print('scores is : ', scores.keys())
    sorted_cids = sorted(
        scores.keys(),
        key=lambda cid: (scores[cid], cid),
        reverse=True,
    )
    print('sorted_cids is : ', sorted_cids)
    if top_k is not None:
        sorted_cids = sorted_cids[:top_k]
    # sorted_cids = ["B", "A", "C", "D"] (chunk IDs sorted highest RRF score → lowest)  
    # merged = {"A": ChunkA, "B": ChunkB, "C": ChunkC, "D": ChunkD} (dict lookup by ID)
    # [merged[cid] for cid in sorted_cids] → [ChunkB, ChunkA, ChunkC, ChunkD]

    results: list[RetrievedChunk] = []
    for cid in sorted_cids:
        chunk = merged[cid]
        # Round it to 6 decimal coz k =60 linears the curve and all the rankings are too close. 
        chunk.rrf_score = round(scores[cid], 6)
        results.append(chunk)
    return results  


def _main() -> None:
    """Quick smoke test: verify a chunk appearing in BOTH lists outranks single-list hits."""
    def _make(cid: str, **kwargs) -> RetrievedChunk:
        return RetrievedChunk(
            chunk_id=cid,
            document_id="d1",
            chunk_index=0,
            source_url="https://example.com",
            section="Specs",
            language="en",
            content=f"Chunk {cid}",
            **kwargs,
        )

    vector_hits = [
        _make("A", cosine_similarity=0.92, cosine_distance=0.08, euclidean_distance=0.40),
        _make("B", cosine_similarity=0.88, cosine_distance=0.12, euclidean_distance=0.49),
        _make("C", cosine_similarity=0.80, cosine_distance=0.20, euclidean_distance=0.63),
    ]
    fts_hits = [
        _make("B", fts_score=0.75),
        _make("D", fts_score=0.60),
        _make("A", fts_score=0.40),
    ]

    fused = reciprocal_rank_fusion([vector_hits, fts_hits], k=60)
    for rank, item in enumerate(fused, start=1):
        print(
            f"#{rank} {item.chunk_id} | rrf={item.rrf_score} "
            f"| cos={item.cosine_similarity} | fts={item.fts_score}"
        )


if __name__ == "__main__":
    _main()
