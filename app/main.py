import json
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from app.config import settings
from app.llm.gemini_adapter import GeminiAdapter, LLMProviderError, LLMTimeoutError
from app.model.chat import ChatRequest, ChatResponse

app = FastAPI(title="Enterprise AI Agent", version="1.0.0")


def get_llm_adapter() -> GeminiAdapter:
    return GeminiAdapter()


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "gemini_key_loaded": bool(settings.GEMINI_API_KEY),
        "gemini_model": settings.GEMINI_MODEL,
        "port": 8081,
        "env": settings.environment,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    adapter: GeminiAdapter = Depends(get_llm_adapter),
) -> ChatResponse:
    request_id = str(uuid4())
    try:
        structured, latency_ms, usage = adapter.generate(
            prompt=request.message,
            system_instruction=request.system_instruction,
        )
        return ChatResponse(
            request_id=request_id,
            answer=structured.answer,
            citations=structured.citations,
            latency_ms=latency_ms,
            usage=usage,
        )
    except LLMTimeoutError:
        raise HTTPException(
            status_code=504,
            detail={"error": "LLM request timed out", "request_id": request_id},
        )
    except LLMProviderError:
        raise HTTPException(
            status_code=502,
            detail={"error": "Upstream LLM provider error", "request_id": request_id},
        )


@app.post("/chat/stream")
def chat_stream(
    request: ChatRequest,
    adapter: GeminiAdapter = Depends(get_llm_adapter),
) -> StreamingResponse:
    request_id = str(uuid4())

    def event_generator():
        try:
            for event in adapter.generate_stream(
                prompt=request.message,
                system_instruction=request.system_instruction,
            ):
                event["request_id"] = request_id
                yield f"data: {json.dumps(event)}\n\n"
        except LLMTimeoutError:
            error_event = {
                "type": "error",
                "error": "LLM stream timed out",
                "request_id": request_id,
            }
            yield f"data: {json.dumps(error_event)}\n\n"
        except LLMProviderError:
            error_event = {
                "type": "error",
                "error": "Upstream LLM provider error",
                "request_id": request_id,
            }
            yield f"data: {json.dumps(error_event)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


from app.api.rag import router as rag_router
app.include_router(rag_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8081)
