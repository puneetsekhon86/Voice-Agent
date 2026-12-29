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