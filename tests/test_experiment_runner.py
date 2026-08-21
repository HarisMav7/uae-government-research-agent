"""Experiment runner tests. Fake embedding backends only; no model downloads."""

from __future__ import annotations

import csv
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from uae_government_research_agent.chunking import STRATEGY_NAMES
from uae_government_research_agent.embeddings import PROVIDER_NAMES, get_embedding_provider
from uae_government_research_agent.evaluation.dataset import (
    EvaluationDataset,
    EvaluationQuestion,
    EvidenceLocator,
)
from uae_government_research_agent.experiments import (
    EXPERIMENT_ID,
    CorpusDocument,
    ExperimentError,
    list_configurations,
    load_corpus,
    run_experiment,
)
from uae_government_research_agent.ingestion.document import CleanDocument, DocumentMetadata

ACCESS = datetime(2026, 8, 21, 12, 0, tzinfo=timezone.utc)
QUOTE = "GCC citizens do not need a visa to enter the UAE"
SOURCE = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Visa-information/do-you-need-an-entry-permit-or-a-visa-to-enter-the-uae"
)
QUESTION = "Do GCC citizens need a visa to enter the UAE?"


class QuoteAwareBackend:
    """Fake vectors: quote/question text is near; other text is far. No models."""

    def __init__(self, dimension: int = 4) -> None:
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        near = [1.0] + [0.0] * (self.dimension - 1)
        far = [0.0, 0.0, 1.0] + [0.0] * (self.dimension - 3)
        return [near if _is_relevant_text(text) else far for text in texts]


_PREFIXES = (
    "query: ",
    "passage: ",
    "Represent this sentence for searching relevant passages: ",
)


def _is_relevant_text(text: str) -> bool:
    raw = text
    for prefix in _PREFIXES:
        if raw.startswith(prefix):
            raw = raw[len(prefix) :]
            break
    lowered = raw.casefold()
    return QUOTE.casefold() in lowered or QUESTION.casefold() in lowered


def _factory(_name: str):
    return get_embedding_provider(_name, backend=QuoteAwareBackend())


def _corpus_document() -> CorpusDocument:
    text = (
        "Check if you need a visa to enter the UAE. "
        f"{QUOTE}. Some of the other nationalities can obtain a visa on arrival."
    )
    return CorpusDocument(
        document=CleanDocument(
            text=text,
            metadata=DocumentMetadata(
                source="The Official Platform of the UAE Government",
                title="Check if you need a visa to enter the UAE",
                url=SOURCE,
                access_time=ACCESS,
            ),
        )
    )


def _dataset() -> EvaluationDataset:
    question = EvaluationQuestion(
        question_id="Q01",
        question=QUESTION,
        category="direct_factual",
        source_url=SOURCE,
        source_title="Check if you need a visa to enter the UAE",
        source_publisher="The Official Platform of the UAE Government",
        relevant_section="Check if you need a visa to enter the UAE",
        relevant_evidence=QUOTE,
        evidence_locator=EvidenceLocator(
            kind="section_quote",
            section="Check if you need a visa to enter the UAE",
            quote=QUOTE,
        ),
    )
    return EvaluationDataset(
        dataset_id="uae-visit-visa-eval-v1",
        version="1.0",
        questions=(question,),
    )


class ConfigurationGridTests(unittest.TestCase):
    def test_default_grid_is_nine_by_three(self) -> None:
        configs = list_configurations()
        self.assertEqual(len(configs), 27)
        self.assertEqual(len(STRATEGY_NAMES), 9)
        self.assertEqual(len(PROVIDER_NAMES), 3)
        pairs = {(item.chunking_strategy, item.embedding_provider) for item in configs}
        self.assertEqual(len(pairs), 27)
        for strategy in STRATEGY_NAMES:
            for provider in PROVIDER_NAMES:
                self.assertIn((strategy, provider), pairs)


class ExperimentRunnerTests(unittest.TestCase):
    def test_subset_run_uses_evaluator_and_writes_json_csv(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            run = run_experiment(
                [_corpus_document()],
                _dataset(),
                k=3,
                strategies=("paragraph",),
                providers=("minilm",),
                provider_factory=_factory,
                output_dir=output,
            )
            self.assertEqual(len(run.results), 1)
            self.assertEqual(run.k, 3)
            self.assertEqual(run.results[0].config.chunking_strategy, "paragraph")
            self.assertEqual(run.results[0].config.embedding_provider, "minilm")
            self.assertGreater(run.results[0].chunk_count, 0)
            self.assertEqual(run.results[0].report.hit_at_k, 1.0)
            self.assertEqual(run.results[0].report.mrr, 1.0)
            json_path = output / f"{EXPERIMENT_ID}.json"
            csv_path = output / f"{EXPERIMENT_ID}.csv"
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["configuration_count"], 1)
            self.assertEqual(payload["configurations"][0]["hit_at_k"], 1.0)
            with csv_path.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["chunking_strategy"], "paragraph")
            self.assertEqual(rows[0]["embedding_provider"], "minilm")

    def test_same_inputs_produce_the_same_metrics(self) -> None:
        kwargs = {
            "corpus": [_corpus_document()],
            "dataset": _dataset(),
            "k": 2,
            "strategies": ("sentence",),
            "providers": ("e5",),
            "provider_factory": _factory,
        }
        first = run_experiment(**kwargs)
        second = run_experiment(**kwargs)
        self.assertEqual(first.results[0].report, second.results[0].report)
        self.assertEqual(first.results[0].chunk_count, second.results[0].chunk_count)

    def test_two_configs_each_get_a_fresh_index(self) -> None:
        run = run_experiment(
            [_corpus_document()],
            _dataset(),
            k=2,
            strategies=("paragraph", "sentence"),
            providers=("bge",),
            provider_factory=_factory,
        )
        self.assertEqual(len(run.results), 2)
        self.assertEqual(
            [item.config.chunking_strategy for item in run.results],
            ["paragraph", "sentence"],
        )
        self.assertEqual(
            {item.config.embedding_provider for item in run.results},
            {"bge"},
        )

    def test_empty_corpus_and_invalid_k_are_rejected(self) -> None:
        with self.assertRaises(ExperimentError):
            run_experiment([], _dataset(), strategies=("paragraph",), providers=("minilm",))
        with self.assertRaises(ExperimentError):
            run_experiment(
                [_corpus_document()],
                _dataset(),
                k=0,
                strategies=("paragraph",),
                providers=("minilm",),
            )

    def test_load_corpus_from_local_json(self) -> None:
        payload = {
            "documents": [
                {
                    "source": "The Official Platform of the UAE Government",
                    "title": "Check if you need a visa to enter the UAE",
                    "url": SOURCE,
                    "access_time": ACCESS.isoformat(),
                    "text": f"{QUOTE}.",
                }
            ]
        }
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "eval_corpus.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            corpus = load_corpus(path)
        self.assertEqual(len(corpus), 1)
        self.assertEqual(corpus[0].document.metadata.url, SOURCE)
        self.assertIn(QUOTE, corpus[0].document.text)


if __name__ == "__main__":
    unittest.main()
