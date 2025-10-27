

from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL_NAME

class Embedder:
    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME):
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts (chunks)."""
        return self.model.encode(texts, convert_to_numpy=True).tolist()

    def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a user query."""
        return self.model.encode([query], convert_to_numpy=True)[0].tolist()
