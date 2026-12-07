from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from core.embedder import EmbedderEngine
import uvicorn

app = FastAPI(title="Precision 7530 Embedding Service")
engine = EmbedderEngine()

class EmbedRequest(BaseModel):
    text: str | list[str]

@app.post("/embed")
def generate_embedding(request: EmbedRequest):
    if not request.text:
        raise HTTPException(status_code=400, detail="Input text cannot be empty")
    try:
        if isinstance(request.text, str):
            vector = engine.embed_single(request.text)
            return {"vector": vector, "dimension": len(vector)}
        else:
            vectors = engine.embed_batch(request.text)
            return {"vectors": vectors, "dimension": len(vectors[0]), "batch_size": len(request.text)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "online", "gpu_acceleration": engine.device == "cuda"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)