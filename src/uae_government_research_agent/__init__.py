"""UAE Government Research Agent."""

from uae_government_research_agent.ingestion import (
    VISIT_VISA_URL,
    CleanDocument,
    DocumentMetadata,
    FetchError,
    RawResponse,
    fetch_url,
    ingest,
    parse_html,
    preserve_raw,
)
from uae_government_research_agent.planner import (
    PlanningError,
    ResearchPlan,
    create_plan,
)
from uae_government_research_agent.chunking import (
    STRATEGY_NAMES,
    Chunk,
    ChunkingError,
    chunk_document,
)
from uae_government_research_agent.embeddings import (
    PROVIDER_NAMES,
    BGEEmbeddingProvider,
    E5EmbeddingProvider,
    EmbeddedChunk,
    EmbeddingError,
    MiniLMEmbeddingProvider,
    embed_chunks,
    get_embedding_provider,
)
from uae_government_research_agent.vectorstore import (
    FaissVectorStore,
    VectorHit,
    VectorStoreError,
)
from uae_government_research_agent.retrieval import (
    RetrievalError,
    RetrievedEvidence,
    Retriever,
)
from uae_government_research_agent.evaluation import (
    EvaluationDataset,
    EvaluationError,
    EvaluationQuestion,
    EvaluationReport,
    evaluate_retriever,
    load_evaluation_dataset,
    score_question,
)
from uae_government_research_agent.experiments import (
    ExperimentError,
    list_configurations,
    run_experiment,
)

__version__ = "0.0.0"

__all__ = [
    "VISIT_VISA_URL",
    "CleanDocument",
    "DocumentMetadata",
    "FetchError",
    "RawResponse",
    "fetch_url",
    "ingest",
    "parse_html",
    "preserve_raw",
    "PlanningError",
    "ResearchPlan",
    "create_plan",
    "STRATEGY_NAMES",
    "Chunk",
    "ChunkingError",
    "chunk_document",
    "PROVIDER_NAMES",
    "BGEEmbeddingProvider",
    "E5EmbeddingProvider",
    "EmbeddedChunk",
    "EmbeddingError",
    "MiniLMEmbeddingProvider",
    "embed_chunks",
    "get_embedding_provider",
    "FaissVectorStore",
    "VectorHit",
    "VectorStoreError",
    "RetrievalError",
    "RetrievedEvidence",
    "Retriever",
    "EvaluationDataset",
    "EvaluationError",
    "EvaluationQuestion",
    "EvaluationReport",
    "evaluate_retriever",
    "load_evaluation_dataset",
    "score_question",
    "ExperimentError",
    "list_configurations",
    "run_experiment",
]
