from typing import Any
import uuid
from qdrant_client import QdrantClient, models

VECTOR_DIM = 384


class VectorStore:
    """Qdrant vector store wrapper for the rag_docs collection."""

    def __init__(self, url: str, collection_name: str) -> None:
        self.client = QdrantClient(url=url)
        self.collection_name = collection_name

    def ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=VECTOR_DIM,
                    distance=models.Distance.COSINE,
                ),
            )

    def delete_by_file_path(self, file_path: str) -> None:
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="file_path",
                            match=models.MatchValue(value=file_path),
                        )
                    ]
                )
            ),
        )

    def upsert_chunks(
        self,
        file_path: str,
        chunks: list[str],
        vectors: list[list[float]],
    ) -> None:
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{file_path}:{idx}")),
                vector=vector,
                payload={
                    "file_path": file_path,
                    "chunk_index": idx,
                    "text": chunk,
                },
            )
            for idx, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]
        if points:
            self.client.upsert(collection_name=self.collection_name, points=points)

    def search(self, query_vector: list[float], limit: int = 4) -> list[dict[str, Any]]:
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=True,
        )
        results = []
        for point in response.points:
            payload = point.payload or {}
            results.append(
                {
                    "file_path": payload.get("file_path", ""),
                    "chunk_index": payload.get("chunk_index", 0),
                    "text": payload.get("text", ""),
                    "score": point.score,
                }
            )
        return results
