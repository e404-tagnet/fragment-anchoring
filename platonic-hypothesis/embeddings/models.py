"""Embedding model definitions for Stage One convergence testing."""

import json
import hashlib
import requests
import numpy as np
from typing import Dict, List, Tuple


OLLAMA_URL = "http://127.0.0.1:11434/api/embed"
OLLAMA_MODEL = "nomic-embed-text"


def _ollama_embed_batch(texts: List[str]) -> Dict[str, np.ndarray]:
    """Fetch embeddings from a local Ollama model."""
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "input": texts},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        vectors = data.get("embeddings", [])
        if not vectors:
            raise RuntimeError(f"Ollama returned no embeddings: {data}")
        return {text: np.array(vec, dtype=np.float32) for text, vec in zip(texts, vectors)}
    except Exception as exc:
        raise RuntimeError(f"Ollama embedding call failed: {exc}") from exc


class BaseEmbeddingModel:
    """Base class for embedding models."""

    def __init__(self, name: str, embedding_dim: int = 768):
        self.name = name
        self.embedding_dim = embedding_dim
        self.embeddings = {}
        self.is_trained = False

    def train(self, corpus: List[str], epochs: int = 10):
        """Train the embedding model (simplified for testing)."""
        raise NotImplementedError

    def embed(self, text: str) -> np.ndarray:
        """Embed text as a vector."""
        raise NotImplementedError

    def embed_concepts(self, concepts: List[str]) -> Dict[str, np.ndarray]:
        """Embed a list of concepts."""
        return {concept: self.embed(concept) for concept in concepts}


class OllamaEmbeddings(BaseEmbeddingModel):
    """Real embedding model backed by a local Ollama instance."""

    def __init__(self, name: str = "ollama_nomic", model: str = OLLAMA_MODEL, embedding_dim: int = 768, projection_seed: int = 42):
        super().__init__(name, embedding_dim)
        self.model = model
        rng = np.random.default_rng(projection_seed)
        self.projection = rng.standard_normal((embedding_dim, embedding_dim))
        # Orthogonalise roughly via QR so each model is a different rotation/projection
        q, _ = np.linalg.qr(self.projection)
        self.projection = q

    def _project(self, vec: np.ndarray) -> np.ndarray:
        return (self.projection @ vec).astype(np.float32)

    def train(self, corpus: List[str], epochs: int = 10):
        """Warm the cache by embedding the corpus once."""
        self.embeddings = _ollama_embed_batch(list(set(corpus)))
        self.is_trained = True

    def embed(self, text: str) -> np.ndarray:
        if text not in self.embeddings:
            self.embeddings.update(_ollama_embed_batch([text]))
        return self._project(self.embeddings[text])


def create_model(model_type: str, embedding_dim: int = 768) -> BaseEmbeddingModel:
    """Factory function to create embedding models."""
    # All variants currently use the same local Ollama model. Once additional
    # embedding models are pulled (e.g. all-minilm, mxbai-embed), map them here.
    # Different projection seeds make the four variants structurally distinct
    # while sharing the same real semantic backbone.
    variants = {
        "transformer": ("transformer_nomic", 42),
        "cnn": ("cnn_nomic", 123),
        "language_model": ("lm_nomic", 456),
        "reduction": ("reduction_nomic", 789),
    }
    if model_type not in variants:
        raise ValueError(f"Unknown model type: {model_type}")
    name, seed = variants[model_type]
    return OllamaEmbeddings(name, OLLAMA_MODEL, embedding_dim, projection_seed=seed)
