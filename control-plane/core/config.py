from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    embedding_service_url: str = os.getenv("EMBEDDING_SERVICE_URL", "http://10.10.10.1:8001").rstrip("/")
    llm_service_url: str = os.getenv("LLM_SERVICE_URL", "http://192.168.10.12:11434").rstrip("/")
    qdrant_url: str = os.getenv("QDRANT_URL", "http://127.0.0.1:6333").rstrip("/")
    qdrant_collection: str = os.getenv("QDRANT_COLLECTION", "rag_docs")
    minio_endpoint: str = os.getenv("MINIO_ENDPOINT", "127.0.0.1:9000")
    minio_access_key: str = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
    minio_secret_key: str = os.getenv("MINIO_SECRET_KEY", "minioadmin")
    minio_bucket: str = os.getenv("MINIO_BUCKET", "rag-docs")
    minio_secure: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
    sqlite_db_path: str = os.getenv("SQLITE_DB_PATH", "manifest.db")


settings = Settings()
