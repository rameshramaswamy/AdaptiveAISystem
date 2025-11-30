import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Psyche-OS Enterprise"
    VERSION: str = "0.1.0"
    
    # Inference Configuration
    INFERENCE_URL: str = os.getenv("INFERENCE_URL", "http://localhost:8080")
    USE_MOCK_INFERENCE: bool = os.getenv("USE_MOCK_INFERENCE", "True").lower() == "true"
    
    # Model Defaults
    DEFAULT_BASE_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.1"

    # Memory
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://admin:adminpassword@localhost:5432/psyche_db")
    
    # Embedding Model (Local CPU optimized)
    EMBEDDING_MODEL_NAME: str = "BAAI/bge-small-en-v1.5"
        
    class Config:
        env_file = ".env"

settings = Settings()