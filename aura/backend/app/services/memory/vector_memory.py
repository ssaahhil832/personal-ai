import json
import numpy as np
from pathlib import Path
from typing import Optional, Any

from app.config import config
from app.utils.logger import aura_logger


class VectorMemory:
    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self.index_path = config.data_dir / "memory" / "vectors"
        self.index_path.mkdir(parents=True, exist_ok=True)
        self._encoder = None
        self._index: list[dict] = []
        self.logger = aura_logger
        self._load_index()

    async def _get_encoder(self):
        if self._encoder is not None:
            return self._encoder
        try:
            from sentence_transformers import SentenceTransformer
            self._encoder = SentenceTransformer(f"all-MiniLM-L{self.dimension}-v2" if self.dimension <= 384 else "all-mpnet-base-v2")
            self.logger.info("Vector encoder loaded")
        except ImportError:
            self.logger.warning("sentence-transformers not installed, using simple hash embeddings")
            self._encoder = "simple"
        return self._encoder

    async def _embed(self, text: str) -> np.ndarray:
        encoder = await self._get_encoder()
        if encoder == "simple":
            rng = np.random.RandomState(hash(text) % (2**31))
            return rng.randn(self.dimension).astype(np.float32)

        return encoder.encode(text, normalize_embeddings=True)

    async def store(self, key: str, value: Any, metadata: Optional[dict] = None):
        embedding = await self._embed(str(value))
        entry = {
            "key": key,
            "value": value,
            "metadata": metadata or {},
            "embedding": embedding.tolist(),
        }
        self._index.append(entry)
        self._save_index()

    async def search(self, query: str, top_k: int = 5) -> list[dict]:
        if not self._index:
            return []

        query_emb = await self._embed(query)
        scores = []
        for entry in self._index:
            entry_emb = np.array(entry["embedding"])
            score = np.dot(query_emb, entry_emb) / (np.linalg.norm(query_emb) * np.linalg.norm(entry_emb) + 1e-8)
            scores.append(score)

        top_indices = np.argsort(scores)[-top_k:][::-1]
        results = []
        for idx in top_indices:
            entry = self._index[idx].copy()
            entry["score"] = float(scores[idx])
            entry.pop("embedding", None)
            results.append(entry)

        return results

    async def forget(self, key: str) -> bool:
        initial_len = len(self._index)
        self._index = [e for e in self._index if e["key"] != key]
        if len(self._index) < initial_len:
            self._save_index()
            return True
        return False

    def _save_index(self):
        save_data = []
        for entry in self._index:
            e = entry.copy()
            if isinstance(e.get("embedding"), np.ndarray):
                e["embedding"] = e["embedding"].tolist()
            save_data.append(e)

        index_file = self.index_path / "index.json"
        index_file.write_text(json.dumps(save_data, default=str), encoding="utf-8")

    def _load_index(self):
        index_file = self.index_path / "index.json"
        if index_file.exists():
            try:
                data = json.loads(index_file.read_text(encoding="utf-8"))
                for entry in data:
                    if "embedding" in entry and isinstance(entry["embedding"], list):
                        entry["embedding"] = np.array(entry["embedding"], dtype=np.float32)
                self._index = data
            except Exception as e:
                self.logger.error(f"Failed to load vector index: {e}")
