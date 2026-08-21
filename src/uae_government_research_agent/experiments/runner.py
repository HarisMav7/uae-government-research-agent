"""Offline 9 chunkers × 3 embeddings retrieval experiment.

Every configuration uses the same corpus, evaluation questions, K, and
the existing evaluator. Metrics are not reimplemented here.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable, Sequence

from uae_government_research_agent.chunking import STRATEGY_NAMES, chunk_document
from uae_government_research_agent.chunking.errors import ChunkingError
from uae_government_research_agent.embeddings import PROVIDER_NAMES, embed_chunks, get_embedding_provider
from uae_government_research_agent.embeddings.errors import EmbeddingError
from uae_government_research_agent.embeddings.providers import BaseEmbeddingProvider
from uae_government_research_agent.evaluation.dataset import EvaluationDataset
from uae_government_research_agent.evaluation.evaluator import EvaluationReport, evaluate_retriever
from uae_government_research_agent.evaluation.errors import EvaluationError
from uae_government_research_agent.experiments.corpus import CorpusDocument
from uae_government_research_agent.experiments.errors import ExperimentError
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.vectorstore.faiss_store import FaissVectorStore

EXPERIMENT_ID = "chunking-x-embedding-27"
DEFAULT_K = 5
DEFAULT_RESULTS_DIR = (
    Path(__file__).resolve().parents[3] / "experiments" / "results"
)

ProviderFactory = Callable[[str], BaseEmbeddingProvider]


@dataclass(frozen=True)
class ExperimentConfig:
    chunking_strategy: str
    embedding_provider: str


@dataclass(frozen=True)
class ConfigurationResult:
    config: ExperimentConfig
    model_id: str
    chunk_count: int
    report: EvaluationReport


@dataclass(frozen=True)
class ExperimentRun:
    experiment_id: str
    k: int
    dataset_id: str
    dataset_version: str
    corpus_urls: tuple[str, ...]
    results: tuple[ConfigurationResult, ...]


def list_configurations(
    strategies: Sequence[str] = STRATEGY_NAMES,
    providers: Sequence[str] = PROVIDER_NAMES,
) -> tuple[ExperimentConfig, ...]:
    """Return the Cartesian product of chunking strategies and embedding providers."""
    if not strategies or not providers:
        raise ExperimentError("At least one chunking strategy and embedding provider are required.")
    configs = tuple(
        ExperimentConfig(chunking_strategy=strategy, embedding_provider=provider)
        for strategy in strategies
        for provider in providers
    )
    if len(set(configs)) != len(configs):
        raise ExperimentError("Configuration list contains duplicates.")
    return configs


def run_experiment(
    corpus: Sequence[CorpusDocument],
    dataset: EvaluationDataset,
    *,
    k: int = DEFAULT_K,
    strategies: Sequence[str] | None = None,
    providers: Sequence[str] | None = None,
    provider_factory: ProviderFactory | None = None,
    output_dir: Path | None = None,
) -> ExperimentRun:
    """Run selected configurations. Defaults to all 27. Does not fetch or call APIs."""
    if k < 1:
        raise ExperimentError("k must be >= 1.")
    if not corpus:
        raise ExperimentError("Experiment corpus is empty.")
    if not dataset.questions:
        raise ExperimentError("Evaluation dataset has no questions.")
    factory = provider_factory or _offline_provider
    configs = list_configurations(
        STRATEGY_NAMES if strategies is None else strategies,
        PROVIDER_NAMES if providers is None else providers,
    )
    results = tuple(
        _run_one(config, corpus, dataset, k, factory) for config in configs
    )
    run = ExperimentRun(
        experiment_id=EXPERIMENT_ID,
        k=k,
        dataset_id=dataset.dataset_id,
        dataset_version=dataset.version,
        corpus_urls=tuple(item.document.metadata.url for item in corpus),
        results=results,
    )
    if output_dir is not None:
        save_experiment_results(run, output_dir)
    return run


def save_experiment_results(run: ExperimentRun, output_dir: Path) -> tuple[Path, Path]:
    """Write one JSON (full) and one CSV (summary) file for the run."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{EXPERIMENT_ID}.json"
    csv_path = output_dir / f"{EXPERIMENT_ID}.csv"
    json_path.write_text(
        json.dumps(_run_to_dict(run), indent=2),
        encoding="utf-8",
    )
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_CSV_FIELDS)
        writer.writeheader()
        for item in run.results:
            writer.writerow(_result_to_csv_row(run, item))
    return json_path, csv_path


def _offline_provider(name: str) -> BaseEmbeddingProvider:
    return get_embedding_provider(name, local_files_only=True)


def _run_one(
    config: ExperimentConfig,
    corpus: Sequence[CorpusDocument],
    dataset: EvaluationDataset,
    k: int,
    provider_factory: ProviderFactory,
) -> ConfigurationResult:
    chunks = []
    try:
        for item in corpus:
            chunks.extend(
                chunk_document(
                    item.document,
                    strategy=config.chunking_strategy,
                    html=item.html,
                )
            )
    except ChunkingError as exc:
        raise ExperimentError(
            f"Chunking failed for strategy {config.chunking_strategy!r}."
        ) from exc
    if not chunks:
        raise ExperimentError(
            f"Strategy {config.chunking_strategy!r} produced no chunks."
        )
    try:
        provider = provider_factory(config.embedding_provider)
        embedded = embed_chunks(chunks, provider)
    except EmbeddingError as exc:
        raise ExperimentError(
            f"Embedding failed for provider {config.embedding_provider!r}."
        ) from exc
    store = FaissVectorStore(provider.dimension)
    store.add(embedded)
    retriever = Retriever(store, provider)
    try:
        report = evaluate_retriever(retriever, dataset, k=k)
    except EvaluationError as exc:
        raise ExperimentError("Existing evaluator failed for this configuration.") from exc
    return ConfigurationResult(
        config=config,
        model_id=provider.model_id,
        chunk_count=len(chunks),
        report=report,
    )


_CSV_FIELDS = (
    "experiment_id",
    "chunking_strategy",
    "embedding_provider",
    "model_id",
    "chunk_count",
    "k",
    "dataset_id",
    "dataset_version",
    "question_count",
    "hit_at_k",
    "recall_at_k",
    "precision_at_k",
    "mrr",
    "coverage",
)


def _result_to_csv_row(run: ExperimentRun, item: ConfigurationResult) -> dict[str, object]:
    report = item.report
    return {
        "experiment_id": run.experiment_id,
        "chunking_strategy": item.config.chunking_strategy,
        "embedding_provider": item.config.embedding_provider,
        "model_id": item.model_id,
        "chunk_count": item.chunk_count,
        "k": run.k,
        "dataset_id": run.dataset_id,
        "dataset_version": run.dataset_version,
        "question_count": report.question_count,
        "hit_at_k": report.hit_at_k,
        "recall_at_k": report.recall_at_k,
        "precision_at_k": report.precision_at_k,
        "mrr": report.mrr,
        "coverage": report.coverage,
    }


def _run_to_dict(run: ExperimentRun) -> dict[str, object]:
    return {
        "experiment_id": run.experiment_id,
        "k": run.k,
        "dataset_id": run.dataset_id,
        "dataset_version": run.dataset_version,
        "corpus_urls": list(run.corpus_urls),
        "configuration_count": len(run.results),
        "configurations": [_configuration_to_dict(item) for item in run.results],
    }


def _configuration_to_dict(item: ConfigurationResult) -> dict[str, object]:
    report = item.report
    return {
        "chunking_strategy": item.config.chunking_strategy,
        "embedding_provider": item.config.embedding_provider,
        "model_id": item.model_id,
        "chunk_count": item.chunk_count,
        "hit_at_k": report.hit_at_k,
        "recall_at_k": report.recall_at_k,
        "precision_at_k": report.precision_at_k,
        "mrr": report.mrr,
        "coverage": report.coverage,
        "question_count": report.question_count,
        "k": report.k,
        "dataset_id": report.dataset_id,
        "questions": [
            {
                "question_id": result.question_id,
                "hit_at_k": result.hit_at_k,
                "recall_at_k": result.recall_at_k,
                "precision_at_k": result.precision_at_k,
                "reciprocal_rank": result.reciprocal_rank,
                "first_relevant_rank": result.first_relevant_rank,
                "relevant_in_k": result.relevant_in_k,
                "retrieved_count": result.retrieved_count,
            }
            for result in report.results
        ],
    }
