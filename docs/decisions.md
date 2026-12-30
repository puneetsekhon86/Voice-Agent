# Architectural Decisions Log

## ADR-001: Default RAG Retrieval Strategy (Day 3 Benchmark)

- **Date:** 2026-12-30
- **Status:** Accepted
- **Scope:** Tenant-scoped RAG retrieval over PostgreSQL (`pgvector` + FTS)

### Context

We evaluated three retrieval strategies over **2,658 indexed chunks** from `https://www.micromine.com/page-sitemap.xml` (`tenant_id = "micromine"`, `EMBEDDING_DIMENSIONS = 768`) using a 16-question ground-truth benchmark ([evals/retrieval_benchmark.json](../evals/retrieval_benchmark.json)) spanning three categories:
- `exact_keyword` (`q01`–`q06`): exact course codes, proper nouns, versions, and dates
- `paraphrase` (`q07`–`q11`): semantic paraphrases avoiding exact page phrasing
- `confusable_similar` (`q12`–`q16`): closely related product and training pages

### Benchmark Results (`top_k = 5`, `candidate_k = 20`, `rrf_k = 60`, `reranker = "gemini"`)

| Mode | Recall@5 | MRR@5 | Avg Latency (ms) | p95 Latency (ms) | Misses |
|---|---:|---:|---:|---:|---|
| `vector` | 0.8750 | 0.8438 | 368.2 | 491.6 | q03, q13 |
| `hybrid` | 0.8750 | 0.8438 | 465.9 | 525.9 | q03, q13 |
| `hybrid_rerank` | **0.9375** | **0.8958** | 4386.6 | 4775.2 | q12 |

### Key Findings

1. **Reranking delivered a measurable accuracy lift (`+6.25%` Recall@5, `+5.20%` MRR@5):**
   - `hybrid_rerank` rescued both `q03` (*"Ambroise Nanquette"*, rare proper noun) and `q13` (*"weighted mean, variance, standard deviation, coefficient of variation"*, confusable training page) from ranks `#6–#20` into the top 5.
2. **Non-monotonic behavior (`q12` regression):**
   - `hybrid_rerank` demoted `q12` (which `vector` and `hybrid` both caught), confirming why every retrieval upgrade must be gated on a repeatable regression set.
3. **10× latency penalty on LLM reranking (`4.39 s` vs. `0.47 s`):**
   - `hybrid` adds only `+98 ms` over `vector` (and can drop to `~5 ms` FTS overhead with a Postgres GIN index on `to_tsvector`), while `hybrid_rerank` with `backend="gemini"` reaches `4,775 ms` p95 — too slow for a real-time voice agent's latency budget.

### Decision

- **Default for real-time voice & interactive latency-sensitive paths:** **`hybrid`** (Vector + Postgres FTS + RRF) — strong baseline (`0.875` Recall@5, `0.8438` MRR@5) at `466 ms` average latency with zero extra LLM cost.
- **Opt-in / high-precision text path:** **`hybrid_rerank`** (`0.9375` Recall@5, `0.8958` MRR@5) when accuracy outweighs latency.
- **Planned upgrade:** Swap `backend="gemini"` (`~4.4 s`) for a fast dedicated cross-encoder (`backend="local"` `cross-encoder/ms-marco-MiniLM-L-6-v2` or Vertex AI Ranking API at `~100–200 ms`) + add a Postgres GIN index on `tsvector` so `hybrid_rerank` becomes fast enough to be the universal default.

### How to Reproduce

```bash
.venv/bin/python -m evals.run_retrieval_benchmark
```
