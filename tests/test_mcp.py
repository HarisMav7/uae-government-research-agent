"""MCP v1 tests. HTTP is mocked; no Groq, no model downloads, no 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

import httpx

from uae_government_research_agent.evidence import collect_evidence, to_evidence
from uae_government_research_agent.ingestion.source import VISIT_VISA_URL
from uae_government_research_agent.mcp import (
    IMPLEMENTED_TOOLS,
    MCP_STRATEGY,
    McpError,
    call_tool,
    execute_mcp_instruction,
    select_mcp_tool,
    select_retrieval_method,
    to_retrieved_evidence,
)
from uae_government_research_agent.mcp.select import (
    METHOD_MCP,
    METHOD_VECTOR,
    TOOL_COMPARE,
    TOOL_RETRIEVE,
    TOOL_STRUCTURED,
)
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.strategy import (
    RetrievalConfiguration,
    StrategyError,
    create_retrieval_plan,
    execute_instruction,
)
from uae_government_research_agent.sufficiency import assess_sufficiency

ACCESS = datetime(2026, 8, 23, 18, 0, tzinfo=timezone.utc)

VISIT_VISA_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Visit visa | The Official Platform of the UAE Government</title>
</head>
<body>
    <main class="head-services">
        <h2>Visit visa</h2>
    </main>
    <main id="mainContentContainer">
        <p>This official UAE visit visa page publishes current information about visit visa types.</p>
        <p>Tourist visit visas may be issued for 30 or 60 days.</p>
        <p>Some visit visas allow a stay of 90 days.</p>
        <p>A jobseeker visit visa is listed on this official page.</p>
        <h6>Visit visa to explore investment opportunities</h6>
        <h6>Jobseeker visit visa</h6>
    </main>
</body>
</html>
"""


def _client_for(status_code: int = 200, html: str = VISIT_VISA_HTML) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code,
            text=html,
            headers={"content-type": "text/html; charset=utf-8"},
            request=request,
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


class FailIfCalledRetriever:
    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]:
        raise AssertionError(f"Vector retriever should not run for MCP: {query}")


def _plan(requirements: list[str]) -> ResearchPlan:
    return ResearchPlan(
        objective="Establish official UAE visit visa facts.",
        evidence_requirements=requirements,
        retrieval_strategy="vector or mcp",
    )


class SelectionTests(unittest.TestCase):
    def test_vector_remains_default_for_indexed_evidence_requirements(self) -> None:
        requirement = (
            "Whether official sources list documents associated with a UAE visit visa"
        )
        self.assertEqual(select_retrieval_method(requirement), METHOD_VECTOR)
        self.assertEqual(select_mcp_tool(requirement), TOOL_RETRIEVE)

    def test_mcp_is_selected_for_live_structured_and_calculation_needs(self) -> None:
        live = "current information from the official UAE visit visa page"
        structured = "extract values and structured values for visit visa durations"
        calculation = "compare 90 days and 30 days"
        self.assertEqual(select_retrieval_method(live), METHOD_MCP)
        self.assertEqual(select_retrieval_method(structured), METHOD_MCP)
        self.assertEqual(select_retrieval_method(calculation), METHOD_MCP)
        self.assertEqual(select_mcp_tool(live), TOOL_RETRIEVE)
        self.assertEqual(select_mcp_tool(structured), TOOL_STRUCTURED)
        self.assertEqual(select_mcp_tool(calculation), TOOL_COMPARE)

    def test_implemented_tools_are_the_phase1_set(self) -> None:
        self.assertEqual(
            IMPLEMENTED_TOOLS,
            (TOOL_RETRIEVE, TOOL_STRUCTURED, TOOL_COMPARE),
        )


class CompilerRoutingTests(unittest.TestCase):
    def test_retrieval_plan_can_mix_vector_and_mcp_instructions(self) -> None:
        vector_req = "Whether official sources list documents associated with a UAE visit visa"
        mcp_req = "current information from the official UAE visit visa page"
        plan = create_retrieval_plan(_plan([vector_req, mcp_req]))
        self.assertEqual(plan.configuration.method, METHOD_VECTOR)
        self.assertEqual(plan.instructions[0].configuration.method, METHOD_VECTOR)
        self.assertEqual(plan.instructions[1].configuration.method, METHOD_MCP)

    def test_explicit_mcp_configuration_is_accepted(self) -> None:
        requirement = "current information from the official UAE visit visa page"
        plan = create_retrieval_plan(
            _plan([requirement]),
            configuration=RetrievalConfiguration(
                method=METHOD_MCP,
                chunking_strategy="section",
                embedding_provider="bge",
                k=3,
            ),
        )
        self.assertEqual(plan.configuration.method, METHOD_MCP)
        self.assertEqual(plan.instructions[0].configuration.method, METHOD_MCP)

    def test_unknown_retrieval_method_is_still_rejected(self) -> None:
        with self.assertRaises(StrategyError):
            create_retrieval_plan(
                _plan(["documents for a UAE visit visa"]),
                configuration=RetrievalConfiguration(
                    method="hybrid",
                    chunking_strategy="section",
                    embedding_provider="bge",
                    k=5,
                ),
            )


class ToolTests(unittest.TestCase):
    def test_retrieve_official_information_uses_allowlisted_visit_visa_page(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        result = call_tool(
            TOOL_RETRIEVE,
            {"query": "jobseeker visit visa"},
            client=client,
            retrieved_at=ACCESS,
        )
        self.assertEqual(result.tool_name, TOOL_RETRIEVE)
        self.assertEqual(result.source_url, VISIT_VISA_URL)
        self.assertIn("Visit visa", result.source_title or "")
        self.assertEqual(result.retrieved_at, ACCESS)
        self.assertIn("jobseeker visit visa", result.content.lower())
        self.assertNotIn("invented", result.content.lower())

    def test_extract_structured_values_from_official_page_text(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        result = call_tool(
            TOOL_STRUCTURED,
            {"query": "extract values for visit visa durations"},
            client=client,
            retrieved_at=ACCESS,
        )
        labels = {(item.label, item.value, item.unit) for item in result.structured_values}
        self.assertIn(("duration", "30", "day"), labels)
        self.assertIn(("duration", "60", "day"), labels)
        self.assertIn(("duration", "90", "day"), labels)
        categories = {item.value for item in result.structured_values if item.label == "visa_category"}
        self.assertTrue(any("jobseeker visit visa" in value.lower() for value in categories))

    def test_compare_values_is_deterministic_and_does_not_use_an_llm(self) -> None:
        greater = call_tool(TOOL_COMPARE, {"query": "is 90 greater than 30"}, retrieved_at=ACCESS)
        added = call_tool(TOOL_COMPARE, {"query": "calculate 30 plus 60"}, retrieved_at=ACCESS)
        compared = call_tool(TOOL_COMPARE, {"query": "compare 90 and 30"}, retrieved_at=ACCESS)
        self.assertEqual(greater.calculation.result if greater.calculation else "", "true")
        self.assertEqual(added.calculation.result if added.calculation else "", "90")
        self.assertIsNotNone(compared.calculation)
        self.assertIn("left_greater=true", compared.calculation.result)
        self.assertIn("difference=60", compared.calculation.result)
        self.assertIn("Operator: gt", greater.content)
        self.assertEqual(greater.source_title, "Deterministic MCP calculation")

    def test_compare_values_rejects_division_by_zero(self) -> None:
        with self.assertRaises(McpError):
            call_tool(TOOL_COMPARE, {"query": "90 divided by 0"})

    def test_unknown_url_is_rejected(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        with self.assertRaises(McpError):
            call_tool(
                TOOL_RETRIEVE,
                {"url": "https://example.com/not-official"},
                client=client,
            )

    def test_unknown_tool_is_rejected(self) -> None:
        with self.assertRaises(McpError):
            call_tool("invented_government_api", {"query": "visa"})

    def test_fetch_failure_becomes_mcp_error(self) -> None:
        client = _client_for(status_code=500)
        self.addCleanup(client.close)
        with self.assertRaises(McpError):
            call_tool(TOOL_RETRIEVE, {"query": "visit visa"}, client=client)


class EvidenceIntegrationTests(unittest.TestCase):
    def test_mcp_result_converts_into_retrieval_hits_with_provenance(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        result = call_tool(
            TOOL_RETRIEVE,
            {"query": "jobseeker visit visa", "k": 2},
            client=client,
            retrieved_at=ACCESS,
        )
        hits = to_retrieved_evidence(result, k=2)
        self.assertGreaterEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit.rank, 1)
        self.assertEqual(hit.score, 1.0)
        self.assertEqual(hit.chunk.strategy, MCP_STRATEGY)
        self.assertEqual(hit.chunk.url, VISIT_VISA_URL)
        self.assertEqual(hit.chunk.access_time, ACCESS)
        self.assertIn("jobseeker", hit.chunk.text.lower())
        item = to_evidence(hit, "current information about jobseeker visit visa", retrieval_method="mcp")
        self.assertEqual(item.source_url, VISIT_VISA_URL)
        self.assertEqual(item.retrieval_method, "mcp")
        self.assertEqual(item.chunk.access_time, ACCESS)
        self.assertEqual(item.text, hit.chunk.text)
        self.assertIn(("tool", TOOL_RETRIEVE), item.metadata)

    def test_collect_evidence_uses_mcp_without_calling_vector_retriever(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        requirement = "current information from the official UAE visit visa page"
        plan = create_retrieval_plan(_plan([requirement]))
        self.assertEqual(plan.instructions[0].configuration.method, METHOD_MCP)
        collection = collect_evidence(
            FailIfCalledRetriever(),
            plan,
            client=client,
            retrieved_at=ACCESS,
        )
        self.assertGreaterEqual(len(collection.items), 1)
        item = collection.items[0]
        self.assertEqual(item.retrieval_method, "mcp")
        self.assertEqual(item.source_url, VISIT_VISA_URL)
        self.assertEqual(item.evidence_requirement, requirement)
        self.assertEqual(item.chunk.access_time, ACCESS)
        self.assertIn("visit visa", item.text.lower())

    def test_execute_instruction_dispatches_mcp(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        requirement = "compare 90 days and 30 days"
        plan = create_retrieval_plan(_plan([requirement]))
        hits = execute_instruction(
            FailIfCalledRetriever(),
            plan.instructions[0],
            client=client,
            retrieved_at=ACCESS,
        )
        self.assertEqual(len(hits), 1)
        self.assertIn("difference=60", hits[0].chunk.text)
        self.assertEqual(hits[0].chunk.strategy, MCP_STRATEGY)

    def test_mcp_evidence_can_satisfy_sufficiency(self) -> None:
        client = _client_for()
        self.addCleanup(client.close)
        requirement = "current information from the official UAE visit visa page"
        research_plan = _plan([requirement])
        collection = collect_evidence(
            FailIfCalledRetriever(),
            create_retrieval_plan(research_plan),
            client=client,
            retrieved_at=ACCESS,
        )
        result = assess_sufficiency(research_plan, collection)
        self.assertTrue(result.sufficient)
        self.assertEqual(result.satisfied_requirements, (requirement,))

    def test_execute_mcp_instruction_records_calculation_details(self) -> None:
        requirement = "calculate 30 plus 60"
        plan = create_retrieval_plan(_plan([requirement]))
        hits = execute_mcp_instruction(plan.instructions[0], retrieved_at=ACCESS)
        self.assertEqual(hits[0].chunk.text.count("Result: 90"), 1)
        metadata = dict(hits[0].metadata)
        self.assertEqual(metadata["operator"], "add")
        self.assertEqual(metadata["result"], "90")


if __name__ == "__main__":
    unittest.main()
