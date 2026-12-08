"""Local ONNX embedding and reranking models (fastembed). No API key needed."""

from functools import lru_cache

import numpy as np

from app.config import get_settings


@lru_cache
def _embedder():
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=get_settings().embedding_model)


@lru_cache
def _reranker():
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(model_name=get_settings().reranker_model)


def embed_documents(texts: list[str]) -> np.ndarray:
    vectors = np.array(list(_embedder().passage_embed(texts)), dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def embed_query(text: str) -> np.ndarray:
    vector = np.array(list(_embedder().query_embed([text]))[0], dtype=np.float32)
    return vector / np.linalg.norm(vector)


def rerank_scores(query: str, passages: list[str]) -> list[float]:
    if not passages:
        return []
    return [float(s) for s in _reranker().rerank(query, passages)]
