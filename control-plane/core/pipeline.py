import hashlib
import logging
from pathlib import Path
from typing import Any
from urllib.parse import unquote_plus

from core.clients import MinIOClient, embed_batch, embed_single, generate_answer
from core.config import settings
from core.manifest import ManifestStore
from core.parser import SUPPORTED_EXTENSIONS, chunk_text, extract_text
from core.vector_store import VectorStore

logger = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 32

manifest_store = ManifestStore(settings.sqlite_db_path)
vector_store = VectorStore(settings.qdrant_url, settings.qdrant_collection)
minio_client = MinIOClient()


async def handle_minio_event(payload: dict[str, Any]) -> dict[str, Any]:
    """Process MinIO S3 ObjectCreated and ObjectRemoved webhook records."""
    records = payload.get("Records") or []
    processed = []

    for record in records:
        event_name = record.get("eventName", "")
        s3_info = record.get("s3", {})
        bucket = s3_info.get("bucket", {}).get("name", settings.minio_bucket)
        raw_key = s3_info.get("object", {}).get("key", "")
        file_path = unquote_plus(raw_key)
        if not file_path:
            continue

        if event_name.startswith("s3:ObjectCreated:"):
            status = await _ingest_object(bucket, file_path)
            processed.append({"file_path": file_path, "action": status})
        elif event_name.startswith("s3:ObjectRemoved:"):
            vector_store.delete_by_file_path(file_path)
            manifest_store.delete_entry(file_path)
            processed.append({"file_path": file_path, "action": "deleted"})

    return {"processed": processed}


async def _ingest_object(bucket: str, file_path: str) -> str:
    if Path(file_path).suffix.lower() not in SUPPORTED_EXTENSIONS:
        logger.info("Skipping unsupported file type: %s", file_path)
        return "skipped_unsupported"

    data = minio_client.download_object(bucket, file_path)
    sha256_hash = hashlib.sha256(data).hexdigest()
    existing_hash = manifest_store.get_hash(file_path)

    if existing_hash == sha256_hash:
        return "unchanged"

    if existing_hash is not None:
        vector_store.delete_by_file_path(file_path)

    text = extract_text(file_path, data)
    chunks = chunk_text(text)

    if chunks:
        vectors: list[list[float]] = []
        for i in range(0, len(chunks), EMBED_BATCH_SIZE):
            batch = chunks[i : i + EMBED_BATCH_SIZE]
            vectors.extend(await embed_batch(batch))
        vector_store.upsert_chunks(file_path, chunks, vectors)

    manifest_store.upsert_hash(file_path, sha256_hash)
    return "reingested" if existing_hash is not None else "ingested"


async def answer_query(question: str, top_k: int = 4) -> dict[str, Any]:
    """Embed question, retrieve top chunks from Qdrant, and generate a grounded answer."""
    query_vector = await embed_single(question)
    hits = vector_store.search(query_vector, limit=top_k)

    if hits:
        context_blocks = [
            f"[{idx + 1}] (Source: {hit['file_path']})\n{hit['text']}"
            for idx, hit in enumerate(hits)
        ]
        context = "\n\n".join(context_blocks)
    else:
        context = "No relevant document excerpts were found."

    prompt = (
        "You are a helpful assistant. Answer the user's question using ONLY the provided "
        "document excerpts. If the excerpts do not contain enough information to answer, "
        "state that clearly. Cite sources using [number].\n\n"
        f"Document Excerpts:\n{context}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )

    answer = await generate_answer(prompt)
    return {
        "answer": answer.strip(),
        "sources": [
            {
                "file_path": hit["file_path"],
                "chunk_index": hit["chunk_index"],
                "score": hit["score"],
                "text": hit["text"],
            }
            for hit in hits
        ],
    }
