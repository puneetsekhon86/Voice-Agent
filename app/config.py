from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    GEMINI_API_KEY: str
    GEMINI_MODEL: str
    REQUEST_TIMEOUT_SECONDS: float = 30.0
    GEMINI_EMBEDDING_MODEL:str
    INGEST_LANGUAGE:str
    INGEST_SOURCE_URL:str
    DATABASE_URL:str
    environment: str = "dev"
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

settings = Settings()

    