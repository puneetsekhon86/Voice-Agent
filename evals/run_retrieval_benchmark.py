"""Day 3 Retrieval Benchmark: compare vector, hybrid, and hybrid_rerank on Recall@k, MRR, and latency."""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

from sqlalchemy.orm import Session

from app.model.rag import RetrievedChunk
from app.persistence.db import SessionLocal
from app.rag.service import (
    query_chunks,
    query_chunks_hybrid,
    query_chunks_hybrid_rerank,
)

# Spot on — with one tiny nuance for multi-target questions:

# MRR@k: always stops at the first hit (1 / rank).
# Recall@k:
    # Single-target QA (1 expected answer) → stops at the first hit (1/1 = hit, 0/1 = miss).
    # Multi-target QA (e.g. 3 expected docs) → checks all k chunks to count how many of the 3 targets matched (matched_targets / 3).
# Precision@k: always checks all k chunks, sums up every matching chunk, and divides by k (matching_chunks / k).NOTE


# Recall@k = coverage (how much of the answer key did you catch?)
# Precision@k = cleanliness (how much of your top-k basket is signal vs. noise?)
# MRR@k = ranking speed (how close to #1 was your first right chunk?)
# This file is used to evaluate the retrieval performance of the RAG system.
# It is used to compare the performance of different retrieval methods.
# The results are printed to the console and saved to a JSON file.

BENCHMARK_PATH = Path(__file__).resolve().parent / "retrieval_benchmark.json"
MODES = ["vector", "hybrid", "hybrid_rerank"]


def load_benchmark_cases(path: Path = BENCHMARK_PATH) -> list[dict]:
    """Load the JSON benchmark questions from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


def is_hit(
    chunk: RetrievedChunk,
    expected_url_contains: str,
    expected_terms: list[str],
) -> bool:
    """Return True if `chunk` matches the ground-truth URL and all expected terms.

    TODO:
    1. Check that `expected_url_contains.lower()` is in `(chunk.source_url or "").lower()`.
       If not, return `False`.
    2. Build searchable text combining section + content:
       `haystack = f"{chunk.section or ''} {chunk.content}".lower()`
    3. Return `all(term.lower() in haystack for term in expected_terms)`.
    """
    if not chunk.source_url or not chunk.content:
        return False

    url_matches = expected_url_contains.lower() in (chunk.source_url or "").lower()
    text_matches = all(
        term.lower() in (chunk.section or "").lower() + (chunk.content or "").lower() for term in expected_terms
    )
    # Returns boolean for chunk if it matches the ground truth URL and all expected terms
    return url_matches and text_matches


def evaluate_query_results(
    results: list[RetrievedChunk],
    expected_url_contains: str,
    expected_terms: list[str],
) -> tuple[bool, float]:
    """Compute (hit_at_k, reciprocal_rank) for a single query's top-k results.

    TODO:
    1. Loop through `for rank, chunk in enumerate(results, start=1):`
       - If `is_hit(chunk, expected_url_contains, expected_terms)`:
         return `(True, 1.0 / rank)`  (first matching rank determines MRR!)
    2. If no chunk in `results` matched, return `(False, 0.0)`.
    """
    for rank, chunk in enumerate(results, start = 1):
        if is_hit(chunk, expected_url_contains, expected_terms):
            return (True, 1.0/rank)
    return (False, 0.0)


def run_single_mode(
    db: Session,
    cases: list[dict],
    mode: str,
    *,
    top_k: int = 5,
    reranker: str = "gemini",
) -> dict:
    """Run all benchmark cases for one retrieval mode and aggregate metrics.

    TODO:
    1. Track `hits = 0`, `reciprocal_ranks: list[float] = []`, `latencies_ms: list[float] = []`,
       and `misses: list[str] = []`.
    2. For each `case` in `cases`:
       a. Record `start = time.perf_counter()`.
       b. Dispatch by `mode`:
          - `"vector"`        -> `query_chunks(db, case["tenant_id"], case["query"], top_k=top_k)`
          - `"hybrid"`        -> `query_chunks_hybrid(db, case["tenant_id"], case["query"], top_k=top_k)`
          - `"hybrid_rerank"` -> `query_chunks_hybrid_rerank(db, case["tenant_id"], case["query"], top_k=top_k, reranker=reranker)`
       c. Compute `elapsed_ms = (time.perf_counter() - start) * 1000` and append to `latencies_ms`.
       d. Call `hit, rr = evaluate_query_results(results, case["expected_url_contains"], case["expected_terms"])`.
       e. If `hit`, increment `hits += 1`; else append `case["id"]` to `misses`.
       f. Append `rr` to `reciprocal_ranks`.
    3. Compute summary metrics:
       - `total = len(cases)`
       - `recall_at_k = round(hits / total, 4)`
       - `mrr = round(sum(reciprocal_ranks) / total, 4)`
       - `avg_ms = round(statistics.mean(latencies_ms), 1)`
       - `p95_ms = round(sorted(latencies_ms)[max(0, int(0.95 * total) - 1)], 1)`
    4. Return a dict with `mode`, `top_k`, `total`, `hits`, `recall_at_k`, `mrr`, `avg_ms`, `p95_ms`, `misses`.
    """
    hits = 0
    reciprocal_rank : list[float] = []
    latencies_ms:list[float] = []
    misses:list[str] = []

    for case in cases:
        start_time = time.perf_counter()
        if mode == "vector":
            results = query_chunks(db, case["tenant_id"], case["query"], top_k=top_k)
        elif mode == "hybrid":
            # fts + vector + RRF
            results = query_chunks_hybrid(db, case["tenant_id"], case["query"], top_k=top_k)
        elif mode == "hybrid_rerank":
            results = query_chunks_hybrid_rerank(db, case["tenant_id"], case["query"], top_k=top_k, reranker=reranker)
        else:
            raise ValueError(f"Unknown mode: {mode}")
        latencies_ms.append((time.perf_counter() - start_time) * 1000)
        # hit and rerank 1/position
        hit,rr = evaluate_query_results(results, case["expected_url_contains"], case["expected_terms"])
        if hit:
            # if ground truth is true and 
            hits += 1
            reciprocal_rank.append(rr)
            
        else:
            misses.append(case["id"])
            #put 0.0 in both cases if we dont find any
            reciprocal_rank.append(0.0)
    total = len(cases)
    recall_at_k = round(hits / total, 4)    
    mrr = round(sum(reciprocal_rank) / total, 4)
    avg_ms = round(statistics.mean(latencies_ms), 1)
    p95_ms = round(sorted(latencies_ms)[max(0, int(0.95 * total) - 1)], 1)
    return {
        "mode": mode, "top_k": top_k, "total": total, "hits": hits,
        "recall_at_k": recall_at_k, "mrr": mrr, "avg_ms": avg_ms,
        "p95_ms": p95_ms, "misses": misses,
    }


def format_markdown_table(summaries: list[dict]) -> str:
    """Format benchmark results as a Markdown table ready for docs/decisions.md.

    TODO:
    1. Build header rows:
       `| Mode | Recall@5 | MRR@5 | Avg Latency (ms) | p95 Latency (ms) | Misses |`
       `|---|---:|---:|---:|---:|---|`
    2. For each `s` in `summaries`, append a formatted row showing:
       `s['mode']`, `s['recall_at_k']`, `s['mrr']`, `s['avg_ms']`, `s['p95_ms']`, and `", ".join(s["misses"]) or "None"`.
    3. Join lines with `"\\n"` and return the string.
    """
    modes = [s["mode"] for s in summaries]
    recall = [s["recall_at_k"] for s in summaries]
    mrr = [s["mrr"] for s in summaries]
    avg_ms = [s["avg_ms"] for s in summaries]
    p95_ms = [s["p95_ms"] for s in summaries]
    misses = [", ".join(s["misses"]) or "None" for s in summaries]
    return "\n".join(
        [
            "| Mode | Recall@5 | MRR@5 | Avg Latency (ms) | p95 Latency (ms) | Misses |",
            "|---|---:|---:|---:|---:|---|",
        ]
        + [
            f"| {m} | {r} | {mr} | {a} | {p} | {ms} |"
            for m, r, mr, a, p, ms in zip(modes, recall, mrr, avg_ms, p95_ms, misses)
        ]
    )


def main() -> None:
    cases = load_benchmark_cases()
    print(f"Loaded {len(cases)} benchmark questions from {BENCHMARK_PATH.name}\n")

    db = SessionLocal()
    try:
        summaries: list[dict] = []
        for mode in MODES:
            print(f"Running mode: {mode} ...")
            summary = run_single_mode(db, cases, mode, top_k=5, reranker="gemini")
            summaries.append(summary)
    finally:
        db.close()

    print("\n## Retrieval Benchmark Results\n")
    print(format_markdown_table(summaries))


if __name__ == "__main__":
    main()


