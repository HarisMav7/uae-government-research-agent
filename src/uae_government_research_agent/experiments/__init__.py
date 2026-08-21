"""Offline chunking × embedding retrieval experiment."""

from uae_government_research_agent.experiments.corpus import (
    DEFAULT_CORPUS_PATH,
    CorpusDocument,
    load_corpus,
)
from uae_government_research_agent.experiments.errors import ExperimentError
from uae_government_research_agent.experiments.eval_corpus import (
    build_eval_corpus,
    unique_evaluation_sources,
    validate_eval_corpus,
    write_eval_corpus,
)
from uae_government_research_agent.experiments.runner import (
    DEFAULT_K,
    DEFAULT_RESULTS_DIR,
    EXPERIMENT_ID,
    ConfigurationResult,
    ExperimentConfig,
    ExperimentRun,
    list_configurations,
    run_experiment,
    save_experiment_results,
)

__all__ = [
    "DEFAULT_CORPUS_PATH",
    "DEFAULT_K",
    "DEFAULT_RESULTS_DIR",
    "EXPERIMENT_ID",
    "ConfigurationResult",
    "CorpusDocument",
    "ExperimentConfig",
    "ExperimentError",
    "ExperimentRun",
    "list_configurations",
    "load_corpus",
    "build_eval_corpus",
    "unique_evaluation_sources",
    "validate_eval_corpus",
    "write_eval_corpus",
    "run_experiment",
    "save_experiment_results",
]
