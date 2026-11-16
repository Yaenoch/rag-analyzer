import torch
from langchain_huggingface import HuggingFaceEmbeddings

# Force model onto the Quadro P2000
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Loading embedding model onto: {device.upper()}")

# Initialize the BGE embedding model
model_name = "BAAI/bge-small-en-v1.5"
model_kwargs = {'device': device}
encode_kwargs = {'normalize_embeddings': True} # Required for cosine similarity

try:
    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs
    )
    
    # Test the embedding engine
    sample_text = "This is a test document for our local RAG capstone project."
    vector = embeddings.embed_query(sample_text)
    
    print(f"\nSuccess! Generated a vector of dimension size: {len(vector)}")
    print(f"First 5 float values: {vector[:5]}")
except Exception as e:
    print(f"\nError: {e}")