"""Run the offline 27-way retrieval experiment from the command line.

    python -m uae_government_research_agent.experiments

Requires a local ingested corpus JSON. Does not fetch pages or call Groq.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from uae_government_research_agent.evaluation.dataset import load_evaluation_dataset
from uae_government_research_agent.experiments.corpus import DEFAULT_CORPUS_PATH, load_corpus
from uae_government_research_agent.experiments.runner import (
    DEFAULT_K,
    DEFAULT_RESULTS_DIR,
    run_experiment,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline 9 chunkers × 3 embeddings retrieval experiment."
    )
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH)
    parser.add_argument("--dataset", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--k", type=int, default=DEFAULT_K)
    parser.add_argument(
        "--strategies",
        nargs="+",
        default=None,
        help="Subset of chunking strategies. Default: all 9.",
    )
    parser.add_argument(
        "--providers",
        nargs="+",
        default=None,
        help="Subset of embedding providers. Default: all 3.",
    )
    args = parser.parse_args(argv)
    corpus = load_corpus(args.corpus)
    dataset = load_evaluation_dataset(args.dataset)
    run_experiment(
        corpus,
        dataset,
        k=args.k,
        strategies=args.strategies,
        providers=args.providers,
        output_dir=args.output_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
