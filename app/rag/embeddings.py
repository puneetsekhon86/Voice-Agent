"""Generate normalized Gemini embeddings for document chunks and search queries."""

from __future__ import annotations

import math
from dataclasses import dataclass

import httpx
from google import genai
from google.genai import types

from app.config import settings
from app.persistence.models import EMBEDDING_DIMENSIONS
from app.llm.gemini_adapter import GeminiAdapter, LLMProviderError, LLMTimeoutError



DEFAULT_BATCH_SIZE = 100


@dataclass
class EmbeddingResult:
    """Embedding vector paired with the model and dimension used to produce it."""

    vector: list[float]
    model: str
    dimensions: int


def _get_client() -> genai.Client:
    """Create a configured Google Gen AI client using app settings.

    c
    TODO:
    1. Convert `settings.REQUEST_TIMEOUT_SECONDS` to milliseconds (`int(... * 1000)`).
    2. Return `genai.Client(api_key=settings.GEMINI_API_KEY, http_options=types.HttpOptions(timeout=timeout_ms))`.
    """
    gemini_client = GeminiAdapter().client
    return gemini_client
    




def l2_normalize(vector: list[float]) -> list[float]:
    """Normalize a vector to unit length (required when truncating via output_dimensionality).

    TODO:
    1. Compute the Euclidean norm: `norm = math.sqrt(sum(x * x for x in vector))`.
    2. If `norm == 0.0`, raise `ValueError("Cannot normalize a zero vector")`.
    3. Return `[x / norm for x in vector]`.
    """
    norm = math.sqrt(sum(x * x for x in vector))
    # when you divide dot product by norm you get similarity. 

    if norm == 0.0:
        # This check prevents a division-by-zero error when calculating the L2 normalization of a vector made entirely of zeros
        raise ValueError("Cannot normalize a zero vector")
    #  This is basic storing the norm along with the vector would make cosine similarity calc easier
    return [x / norm for x in vector] 


def embed_chunks(
    chunks: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> list[list[float]]:
    """Generate L2-normalized embeddings for a list of texts in batches.

    TODO:
    1. If `not chunks`, return `[]`.
    2. Validate `batch_size > 0` (raise `ValueError` otherwise).
    3. Create `client = _get_client()` and `model = settings.GEMINI_EMBEDDING_MODEL`.
    4. Loop over `chunks` in slices of `batch_size`:
       `for start in range(0, len(texts), batch_size): batch = texts[start : start + batch_size]`
       a. Call:
          ```python
          response = client.models.embed_content(
              model=model,
              contents=batch,
              config=types.EmbedContentConfig(
                  task_type=task_type,
                  output_dimensionality=EMBEDDING_DIMENSIONS,
              ),
          )
          ```
       b. Extract vectors from `response.embeddings` (each item has `.values`).
       c. Verify `len(values) == EMBEDDING_DIMENSIONS` (raise `ValueError` on mismatch).
       d. Append `l2_normalize(list(values))` to `vectors`.
    5. Verify `len(vectors) == len(chunks)` and return `vectors`.
    """
    if not chunks:
        return []
    if batch_size < 1:
        raise ValueError("Batch size must be greater than 0")

    client = _get_client()
    model = settings.GEMINI_EMBEDDING_MODEL
    vectors: list[list[float]] = []

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        try:
            response = client.models.embed_content(
                model=model,
                contents=batch,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=EMBEDDING_DIMENSIONS,
                ),
            )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise LLMTimeoutError("Gemini embedding request timed out") from exc
        except Exception as exc:
            code = getattr(exc, "code", None)
            msg = getattr(exc, "message", None)
            raise LLMProviderError(
                f"Gemini embedding request failed: {type(exc).__name__} (code={code}, message={msg})"
            ) from exc

        for embedding in response.embeddings:
            values = list(embedding.values)
            if len(values) != EMBEDDING_DIMENSIONS:
                raise ValueError(
                    f"Embedding dimension mismatch: expected {EMBEDDING_DIMENSIONS}, got {len(values)}"
                )
            vectors.append(l2_normalize(values))

    if len(vectors) != len(chunks):
        raise ValueError(
            f"Embedding count mismatch: expected {len(chunks)}, got {len(vectors)}"
        )
    return vectors


def embed_query(query: str) -> list[float]:
    """Embed a single user search query using RETRIEVAL_QUERY task type.

    TODO:
    1. Strip whitespace; if empty, raise `ValueError("Query must not be empty")`.
    2. Call `embed_chunks([cleaned], task_type="RETRIEVAL_QUERY")[0]` and return it.
    """
    
    clean_query = query.strip()
    if not clean_query:
        raise ValueError("Query must not be empty")

    return embed_chunks([clean_query], task_type="RETRIEVAL_QUERY")[0]


def _main() -> None:
    """Manual smoke test: embed two sample strings + a query and check cosine similarity."""
    docs = [
        "Maximum hydraulic oil temperature for SH-101 is 85 degrees Celsius.",
        "Micromine Pitram improves fleet management and underground dispatch.",
    ]
    doc_vectors = embed_chunks(docs, task_type="RETRIEVAL_DOCUMENT")
    query_vector = embed_query("What is Micromine?")

    print(f"Model      : {settings.GEMINI_EMBEDDING_MODEL}")
    print(f"Dimensions : {len(query_vector)} (expected {EMBEDDING_DIMENSIONS})")
    print(f"Norm       : {math.sqrt(sum(x * x for x in query_vector)):.4f}")
    for idx, vec in enumerate(doc_vectors):
        # For L2-normalized vectors, dot product == cosine similarity.
        sim = sum(a * b for a, b in zip(query_vector, vec))
        print(f"Cosine sim with doc[{idx}]: {sim:.4f}")


if __name__ == "__main__":
    _main()
