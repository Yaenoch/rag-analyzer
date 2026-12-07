from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import uvicorn

from core.pipeline import answer_query, handle_minio_event, manifest_store, vector_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    manifest_store.init_db()
    vector_store.ensure_collection()
    yield


app = FastAPI(title="RAG Analyzer Control Plane", lifespan=lifespan)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: int = Field(default=4, ge=1, le=10)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/internal/minio-webhook")
async def minio_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        return await handle_minio_event(payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/query")
async def query(request: QueryRequest) -> dict[str, Any]:
    try:
        return await answer_query(request.question, top_k=request.top_k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000)
