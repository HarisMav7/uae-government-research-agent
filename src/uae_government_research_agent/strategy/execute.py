"""Execute compiled retrieval instructions with Vector RAG or MCP."""

from __future__ import annotations

from datetime import datetime

import httpx

from uae_government_research_agent.mcp.execute import execute_mcp_instruction
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy.defaults import METHOD_MCP, METHOD_VECTOR
from uae_government_research_agent.strategy.errors import StrategyError
from uae_government_research_agent.strategy.plan import RetrievalInstruction, RetrievalPlan


def execute_instruction(
    retriever: Retriever,
    instruction: RetrievalInstruction,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> list[RetrievedEvidence]:
    """Retrieve for one evidence requirement via Vector RAG or MCP."""
    if not isinstance(instruction, RetrievalInstruction):
        raise StrategyError("A RetrievalInstruction is required.")
    method = instruction.configuration.method
    if method == METHOD_MCP:
        return execute_mcp_instruction(
            instruction,
            client=client,
            retrieved_at=retrieved_at,
        )
    if method != METHOD_VECTOR:
        raise StrategyError(f"Unsupported retrieval method {method!r}.")
    return retriever.retrieve(instruction.query, k=instruction.configuration.k)


def execute_retrieval_plan(
    retriever: Retriever,
    retrieval_plan: RetrievalPlan,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> list[tuple[RetrievalInstruction, list[RetrievedEvidence]]]:
    """Run each instruction in order against Vector RAG or MCP."""
    if not isinstance(retrieval_plan, RetrievalPlan):
        raise StrategyError("A RetrievalPlan is required.")
    return [
        (
            instruction,
            execute_instruction(
                retriever,
                instruction,
                client=client,
                retrieved_at=retrieved_at,
            ),
        )
        for instruction in retrieval_plan.instructions
    ]
