# instantiate FastAPI app
from fastapi import FastAPI
from app.config import settings

app = FastAPI(title="Enterprise AI Agent", version="1.0.0")

#health check
@app.get("/health")
def health_check():
    return {"status":"ok", "gemini_key_loaded": bool(settings.GEMINI_API_KEY), "gemini_model": settings.GEMINI_MODEL, "port": 8081, "env": settings.environment}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8081)