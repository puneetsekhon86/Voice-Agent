from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    system_instruction: str | None = None


class StructuredAnswer(BaseModel):
    """Schema requested from and validated against the LLM output."""

    answer: str = Field(..., min_length=1)
    citations: list[str] = Field(default_factory=list)


class TokenUsage(BaseModel):
    """Provider-reported token counts (never estimated)."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class ChatResponse(BaseModel):
    """Public API response returned by POST /chat."""

    request_id: str
    answer: str
    citations: list[str] = Field(default_factory=list)
    latency_ms: float
    usage: TokenUsage | None = None
