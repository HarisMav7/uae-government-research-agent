"""FAISS vector store (current backend; replaceable via VectorStore)."""

from uae_government_research_agent.vectorstore.errors import VectorStoreError
from uae_government_research_agent.vectorstore.faiss_store import FaissVectorStore
from uae_government_research_agent.vectorstore.hits import VectorHit

__all__ = [
    "FaissVectorStore",
    "VectorHit",
    "VectorStoreError",
]
