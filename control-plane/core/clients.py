import httpx
from minio import Minio

from core.config import settings


class MinIOClient:
    """Wrapper around MinIO S3 client for downloading objects."""

    def __init__(self) -> None:
        self.client = Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )

    def download_object(self, bucket: str, object_name: str) -> bytes:
        response = self.client.get_object(bucket, object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()


async def embed_single(text: str) -> list[float]:
    """Call Node 2 /embed for a single query string."""
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{settings.embedding_service_url}/embed",
            json={"text": text},
        )
        resp.raise_for_status()
        return resp.json()["vector"]


async def embed_batch(texts: list[str]) -> list[list[float]]:
    """Call Node 2 /embed for a batch of text chunks."""
    if not texts:
        return []
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{settings.embedding_service_url}/embed",
            json={"text": texts},
        )
        resp.raise_for_status()
        return resp.json()["vectors"]


async def generate_answer(prompt: str) -> str:
    """Call Node 3 Ollama /api/generate (non-streaming) to produce a grounded answer."""
    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(
            f"{settings.llm_service_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
            },
        )
        resp.raise_for_status()
        return resp.json()["response"]
