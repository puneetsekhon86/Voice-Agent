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