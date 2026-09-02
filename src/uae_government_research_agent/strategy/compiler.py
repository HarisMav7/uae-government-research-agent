"""Compile a ResearchPlan into deterministic retrieval instructions."""

from __future__ import annotations

from uae_government_research_agent.chunking import STRATEGY_NAMES
from uae_government_research_agent.embeddings import PROVIDER_NAMES
from uae_government_research_agent.mcp.select import METHOD_MCP, select_retrieval_method
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.strategy.defaults import (
    DEFAULT_CHUNKING_STRATEGY,
    DEFAULT_EMBEDDING_PROVIDER,
    DEFAULT_K,
    DEFAULT_RETRIEVAL_METHOD,
    METHOD_VECTOR,
)
from uae_government_research_agent.strategy.errors import StrategyError
from uae_government_research_agent.strategy.plan import (
    RetrievalConfiguration,
    RetrievalInstruction,
    RetrievalPlan,
)


def default_retrieval_configuration() -> RetrievalConfiguration:
    """Section chunking + BGE + top-5 vector search from the 27-way experiment."""
    return RetrievalConfiguration(
        method=DEFAULT_RETRIEVAL_METHOD,
        chunking_strategy=DEFAULT_CHUNKING_STRATEGY,
        embedding_provider=DEFAULT_EMBEDDING_PROVIDER,
        k=DEFAULT_K,
    )


def create_retrieval_plan(
    research_plan: ResearchPlan,
    *,
    configuration: RetrievalConfiguration | None = None,
) -> RetrievalPlan:
    """Turn evidence requirements into retrieval instructions. No LLM calls."""
    if not isinstance(research_plan, ResearchPlan):
        raise StrategyError("A validated ResearchPlan is required.")
    objective = _require_text(research_plan.objective, "objective")
    requirements = _require_requirements(research_plan.evidence_requirements)
    config = configuration or default_retrieval_configuration()
    _validate_configuration(config)
    instructions = tuple(
        RetrievalInstruction(
            evidence_requirement=requirement,
            query=requirement,
            configuration=_instruction_configuration(requirement, config),
        )
        for requirement in requirements
    )
    return RetrievalPlan(
        objective=objective,
        instructions=instructions,
        configuration=config,
        planner_retrieval_strategy=_require_text(
            research_plan.retrieval_strategy,
            "retrieval_strategy",
        ),
    )


def _instruction_configuration(
    requirement: str,
    configuration: RetrievalConfiguration,
) -> RetrievalConfiguration:
    if configuration.method == METHOD_MCP:
        return configuration
    method = select_retrieval_method(requirement)
    if method == METHOD_MCP:
        return RetrievalConfiguration(
            method=METHOD_MCP,
            chunking_strategy=configuration.chunking_strategy,
            embedding_provider=configuration.embedding_provider,
            k=configuration.k,
        )
    return configuration


def _validate_configuration(configuration: RetrievalConfiguration) -> None:
    if configuration.method not in {METHOD_VECTOR, METHOD_MCP}:
        raise StrategyError(
            f"Unsupported retrieval method {configuration.method!r}. "
            f"Implemented methods: {METHOD_VECTOR!r}, {METHOD_MCP!r}."
        )
    if configuration.method == METHOD_VECTOR:
        if configuration.chunking_strategy not in STRATEGY_NAMES:
            raise StrategyError(
                f"Unknown chunking strategy {configuration.chunking_strategy!r}."
            )
        if configuration.embedding_provider not in PROVIDER_NAMES:
            raise StrategyError(
                f"Unknown embedding provider {configuration.embedding_provider!r}."
            )
    if configuration.k < 1:
        raise StrategyError("k must be >= 1.")


def _require_requirements(requirements: list[str]) -> tuple[str, ...]:
    if not isinstance(requirements, list) or not requirements:
        raise StrategyError("Research plan must contain evidence requirements.")
    cleaned: list[str] = []
    for item in requirements:
        if not isinstance(item, str):
            raise StrategyError("Evidence requirements must be strings.")
        text = " ".join(item.split())
        if text:
            cleaned.append(text)
    if not cleaned:
        raise StrategyError("Research plan must contain meaningful evidence requirements.")
    return tuple(cleaned)


def _require_text(value: str, name: str) -> str:
    if not isinstance(value, str):
        raise StrategyError(f"Research plan {name} must be a string.")
    text = " ".join(value.split())
    if not text:
        raise StrategyError(f"Research plan {name} must not be empty.")
    return text
