import time
import httpx
from google import genai
from google.genai import types

from app.config import settings
from app.model.chat import StructuredAnswer, TokenUsage

class LLMTimeoutError(Exception):
    pass


class LLMProviderError(Exception):
    pass


class GeminiAdapter:
    """Simple wrapper around the Google Gen AI SDK."""

    def __init__(self) -> None:
        timeout_ms = int(settings.REQUEST_TIMEOUT_SECONDS * 1000)
        self.model = settings.GEMINI_MODEL
        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY,         
            http_options=types.HttpOptions(timeout=timeout_ms),
        )

    def generate(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> tuple[StructuredAnswer, float, TokenUsage | None]:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction or "Answer concisely and accurately.",
            temperature=0.1,
            response_mime_type="application/json",
            response_schema=StructuredAnswer,
        )

        start = time.perf_counter()
        try:
            response = self.client.models.generate_content(
                model=self.model if self.model  else "gemini-2.5-flash",
                contents=prompt,
                config=config,
            )
        except (TimeoutError, httpx.TimeoutException) as exc:
            code = getattr(exc, "code", None)
            msg = getattr(exc, "message", None)
            raise LLMTimeoutError(f"Gemini request timed out {exc} (code={code}, message={msg})") from exc
        except Exception as exc:
            code = getattr(exc, "code", None)
            msg = getattr(exc, "message", None)
            raise LLMProviderError(f"Gemini request failed: {type(exc).__name__} (code={code}, message={msg})") from exc

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        structured = StructuredAnswer.model_validate_json(response.text)

        usage = None
        if response.usage_metadata:
            usage = TokenUsage(
                input_tokens=response.usage_metadata.prompt_token_count,
                output_tokens=response.usage_metadata.candidates_token_count,
                total_tokens=response.usage_metadata.total_token_count,
            )

        return structured, latency_ms, usage

    def generate_stream(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ):
        """Yield incremental text chunks, then a final (latency_ms, usage) metadata event."""
        config = types.GenerateContentConfig(
            system_instruction=system_instruction or "Answer concisely and accurately.",
            temperature=0.9,
            thinking_config=types.ThinkingConfig(thinking_level="minimal"),
            max_output_tokens=1024,
        )

        start = time.perf_counter()
        usage: TokenUsage | None = None
        try:
            stream = self.client.models.generate_content_stream(
                model=self.model,
                contents=prompt,
                config=config,
            )
            for chunk in stream:
                if getattr(chunk, "text", None):
                    yield {"type": "delta", "text": chunk.text}
                if getattr(chunk, "usage_metadata", None):
                    usage = TokenUsage(
                        input_tokens=chunk.usage_metadata.prompt_token_count,
                        output_tokens=chunk.usage_metadata.candidates_token_count,
                        total_tokens=chunk.usage_metadata.total_token_count,
                    )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise LLMTimeoutError("Gemini stream timed out") from exc
        except Exception as exc:
            code = getattr(exc, "code", None)
            msg = getattr(exc, "message", None)
            raise LLMProviderError(
                f"Gemini stream failed: {type(exc).__name__} (code={code}, message={msg})"
            ) from exc

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        yield {
            "type": "done",
            "latency_ms": latency_ms,
            "usage": usage.model_dump() if usage else None,
        }

# LLM Configuration: model, timeout, temperature, max output tokens
# Structured output via JSON schema (Pydantic model) → StructuredAnswer
# Streaming: yield delta chunks + final metadata
# Error handling: custom exceptions for timeout / provider failures
# Auto-selection: fallback to “gemini-2.5-flash” if env var is missing