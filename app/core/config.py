"""Application configuration and settings."""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API
    APP_NAME: str = "ERP Intelligence Layer"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Security
    JWT_SECRET: str = "erp-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    API_KEY_HEADER: str = "X-API-Key"

    # LLM Provider — set to "groq" or "openai"
    LLM_PROVIDER: str = "groq"

    # Groq
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama3-8b-8192"

    # OpenAI (fallback)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    EMBEDDING_MODEL: str = "text-embedding-3-large"

    # Infrastructure
    REDIS_URL: str = "redis://localhost:6379"
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION: str = "erp_docs"

    # Performance
    CACHE_TTL_SECONDS: int = 300
    MAX_CONCURRENT_REQUESTS: int = 10
    REQUEST_TIMEOUT_SECONDS: int = 5

    # RAG
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    RERANK_THRESHOLD: float = 0.7

    # Forecasting
    FORECAST_HORIZON_DAYS: int = 7
    FORECAST_CONFIDENCE_LEVEL: float = 0.95
    ANOMALY_Z_THRESHOLD: float = 3.0

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
