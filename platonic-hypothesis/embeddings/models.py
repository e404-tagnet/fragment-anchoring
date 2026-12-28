"""Embedding models for Stage One.

These are genuinely different models: different architectures, parameter counts,
embedding dimensions and training data. No random projections, no rotation
tricks, no fake "train()" calls.

Requires a local Ollama server with the models pulled:
    ollama pull all-minilm
    ollama pull nomic-embed-text
    ollama pull snowflake-arctic-embed
    ollama pull mxbai-embed-large
"""

from __future__ import annotations

import os
from typing import Dict, List

import numpy as np
import requests

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


class OllamaEmbeddingModel:
    """An embedding model served by Ollama. Stateless apart from its cache."""

    def __init__(self, name: str, model: str, timeout: int = 120):
        self.name = name
        self.model = model
        self.timeout = timeout
        self._cache: Dict[str, np.ndarray] = {}
        self.dim: int | None = None

    def embed_batch(self, texts: List[str]) -> np.ndarray:
        missing = [t for t in dict.fromkeys(texts) if t not in self._cache]
        if missing:
            try:
                resp = requests.post(
                    f"{OLLAMA_URL}/api/embed",
                    json={"model": self.model, "input": missing},
                    timeout=self.timeout,
                )
                resp.raise_for_status()
            except requests.RequestException as exc:
                raise RuntimeError(f"{self.name} ({self.model}): ollama call failed: {exc}") from exc
            vectors = resp.json().get("embeddings") or []
            if len(vectors) != len(missing):
                raise RuntimeError(
                    f"{self.name} ({self.model}): expected {len(missing)} vectors, got {len(vectors)}"
                )
            for text, vec in zip(missing, vectors):
                self._cache[text] = np.asarray(vec, dtype=np.float64)
        if self.dim is None:
            self.dim = len(next(iter(self._cache.values())))
        return np.vstack([self._cache[t] for t in texts])

    def embed(self, text: str) -> np.ndarray:
        return self.embed_batch([text])[0]

    def __repr__(self) -> str:
        return f"OllamaEmbeddingModel({self.name!r}, {self.model!r}, dim={self.dim})"


def build_models(specs: Dict[str, dict]) -> Dict[str, OllamaEmbeddingModel]:
    """Build models from config. Specs map a label to {"model": "<ollama name>"}."""
    models = {}
    for label, spec in specs.items():
        if spec.get("enabled", True) is False:
            continue
        models[label] = OllamaEmbeddingModel(label, spec["model"])
    if len(models) < 2:
        raise RuntimeError("need at least two models to test convergence")
    return models


def available_models() -> List[str]:
    """Names of embedding models currently served by Ollama."""
    resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
    resp.raise_for_status()
    names = [m["name"] for m in resp.json().get("models", [])]
    return [n for n in names if any(k in n for k in ("embed", "minilm", "bge", "e5", "gte"))]
