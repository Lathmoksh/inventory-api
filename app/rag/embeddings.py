"""Embedding generation using local SentenceTransformers (no API key needed)."""
from typing import List
import numpy as np
from app.core.logging import logger


class EmbeddingManager:
    """Manages text embeddings using a local SentenceTransformer model."""

    MODEL_NAME = "all-MiniLM-L6-v2"  # Fast, lightweight, 384-dim, runs fully offline

    def __init__(self):
        self._model = None

    @property
    def model(self):
        """Lazy-load the model on first use."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.MODEL_NAME)
                logger.info("Loaded local embedding model: %s", self.MODEL_NAME)
            except ImportError:
                logger.error("sentence-transformers not installed — run: pip install sentence-transformers")
                raise
        return self._model

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text string."""
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error("Embedding failed: %s", e)
            return list(np.random.randn(384))  # fallback matches MiniLM dim

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True, batch_size=32)
            return [emb.tolist() for emb in embeddings]
        except Exception as e:
            logger.error("Batch embedding failed: %s", e)
            return [list(np.random.randn(384)) for _ in texts]

    def cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Cosine similarity between two embedding vectors."""
        a = np.array(a)
        b = np.array(b)
        denom = np.linalg.norm(a) * np.linalg.norm(b)
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)
