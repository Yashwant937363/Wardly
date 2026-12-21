import time
from typing import TYPE_CHECKING, Any


if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer


_qwen_embedding_model: "SentenceTransformer | None" = None


def _load_qwen_embedding_model() -> Any:
    """
    Load Qwen3-Embedding-0.6B lazily through SentenceTransformers.

    The model is loaded only once and reused for subsequent embedding
    requests. This avoids loading the model repeatedly for every request.
    """
    global _qwen_embedding_model

    if _qwen_embedding_model is None:
        from sentence_transformers import SentenceTransformer

        _qwen_embedding_model = SentenceTransformer(
            "Qwen/Qwen3-Embedding-0.6B"
        )

    return _qwen_embedding_model


RETRIEVAL_INSTRUCTION = (
    "Given a user's fashion request, retrieve relevant clothing "
    "items from their wardrobe."
)


def generate_embedding(text: str) -> list[float]:
    """
    Generate a normalized embedding for a wardrobe item's description.

    The generated embedding can be stored in MongoDB Atlas Vector Search
    and compared against query embeddings.
    """
    t0 = time.time()

    model = _load_qwen_embedding_model()

    embedding = model.encode(
        text,
        normalize_embeddings=True,
    )

    print(f"text embeddings: {time.time() - t0:.2f}s")

    return embedding.tolist()


def embed_query(query: str) -> list[float]:
    """
    Generate a normalized embedding for a user's fashion query.

    Uses a retrieval instruction recommended for Qwen3-Embedding models.
    """
    t0 = time.time()

    model = _load_qwen_embedding_model()

    query_text = (
        f"Instruct: {RETRIEVAL_INSTRUCTION}\n"
        f"Query: {query}"
    )

    embedding = model.encode(
        query_text,
        normalize_embeddings=True,
    )

    print(f"query embeddings: {time.time() - t0:.2f}s")

    return embedding.tolist()