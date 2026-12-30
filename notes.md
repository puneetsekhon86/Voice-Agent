Pydantic

Field(...)	Required
Field(default=None)	Optional
Field(default=10)	Default value
Field(min_length=1)	Minimum length
Field(max_length=100)	Maximum length
Field(ge=0)	Greater than or equal to
Field(le=100)	Less than or equal to
Field(gt=0)	Greater than
Field(lt=100)	Less than
Field(default_factory=list)	New empty list
"Field(description=""..."")"	Documentation

model_dump()	Convert to dictionary
model_dump_json()	Convert to JSON
model_validate()	Validate dictionary
model_validate_json()	Validate JSON string
model_json_schema()	Generate JSON schema


open -a Docker
docker compose up -d
docker compose ps

.venv/bin/python -m app.persistence.db
docker compose exec postgres psql -U postgres -d voice_agent -c "\dt"

.venv/bin/python -m app.rag.extract

uvicorn app.main:app --port 8081 --reload

curl -s -X POST http://127.0.0.1:8081/documents \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{}'


# 1. Register the sitemap URL
curl -s -X POST http://127.0.0.1:8081/documents \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{"source_url": "https://www.micromine.com/page-sitemap.xml", "language": "en"}'

# 2. Ingest it (reuses 1 Chromium instance across up to 10 English pages)
curl -s -X POST http://127.0.0.1:8081/documents/<DOC_ID>/ingest \
  -H "X-Tenant-ID: micromine"

# 3. Query across all ingested pages
curl -s -X POST http://127.0.0.1:8081/rag/query \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{"query": "What mining solutions does Micromine offer?", "top_k": 5}' | jq '.results[5:10] | {chunk_index, section, source_url, cosine_similarity, cosine_distance, euclidean_distance}'


curl -s -X POST http://localhost:8081/rag/answer \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{"query": "What mining solutions does Micromine offer?", "top_k": 5}'


  curl -s -X POST http://127.0.0.1:8081/rag/answer \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{"query": "What mining solutions does Micromine offer?", "top_k": 5,"mode":"hybrid"}' | jq '{answer, abstained, latency_ms, usage, citations, retrieved_count: (.retrieved_chunks | length)}'


  curl -s -X POST http://127.0.0.1:8081/rag/answer \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: micromine" \
  -d '{"query": "What does Micromine Pitram do?", "top_k": 5, "mode": "hybrid_rerank", "reranker": "gemini"}'




  | Benchmark Type | Answer Key | Top-5 Returned | Recall@5 (found / key) | Precision@5 (found / 5) | MRR@5 (1 / first hit rank) |
| --- | --- | --- | --- | --- | --- |
| Single-Target | `{A}` (1) | `[A, X, X, X, X]` | `1/1` = 1.00 | `1/5` = 0.20 | `1/1` = 1.00 |
| Single-Target | `{A}` (1) | `[X, X, A, X, X]` | `1/1` = 1.00 | `1/5` = 0.20 | `1/3` = 0.333 |
| Single-Target | `{A}` (1) | `[X, X, X, X, X]` | `0/1` = 0.00 | `0/5` = 0.00 | 0.00 |
| Multi-Target | `{A, B, C}` (3) | `[A, B, C, X, X]` | `3/3` = 1.00 | `3/5` = 0.60 | `1/1` = 1.00 |
| Multi-Target | `{A, B, C}` (3) | `[X, X, A, B, C]` | `3/3` = 1.00 | `3/5` = 0.60 | `1/3` = 0.333 |
| Multi-Target | `{A, B, C}` (3) | `[A, X, X, X, X]` | `1/3` = 0.333 | `1/5` = 0.20 | `1/1` = 1.00 |
| Multi-Target | `{A, B, C}` (3) | `[X, A, X, B, X]` | `2/3` = 0.667 | `2/5` = 0.40 | `1/2` = 0.50 |


.venv/bin/python -m evals.run_retrieval_benchmark4ec4f-6756-


| Mode | Recall@5 | MRR@5 | Avg Latency (ms) | p95 Latency (ms) | Misses |
|---|---:|---:|---:|---:|---|
| vector | 0.875 | 0.8438 | 368.2 | 491.6 | q03, q13 |
| hybrid | 0.875 | 0.8438 | 465.9 | 525.9 | q03, q13 |
| hybrid_rerank | 0.9375 | 0.8958 | 4386.6 | 4775.2 | q12 |