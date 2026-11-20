import torch
from langchain_huggingface import HuggingFaceEmbeddings

class EmbedderEngine:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"[*] Initializing BAAI/bge-small-en-v1.5 on {self.device.upper()}...")

        self.embeddings = HuggingFaceEmbeddings(
            model_name="BAAI/bge-small-en-v1.5",
            model_kwargs={'device': self.device},
            encode_kwargs={'normalize_embeddings': True}
        )
        print("[*] Model loaded successfully.")

    def embed_single(self, text: str) -> list[float]:
        return self.embeddings.embed_query(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return self.embeddings.embed_documents(texts)