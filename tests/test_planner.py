"""Research Planner tests. Groq is mocked; no live API calls."""

from __future__ import annotations

import json
import unittest

from uae_government_research_agent.planner import PlanningError, ResearchPlan, create_plan
from uae_government_research_agent.planner.prompts import SYSTEM_PROMPT

SIMPLE_QUESTION = "What documents are required for a UAE visit visa?"
MULTI_PART_QUESTION = (
    "What are the requirements, permitted stay duration, and application "
    "process for a UAE visit visa?"
)


class FakePlannerLLM:
    def __init__(self, output: str | object) -> None:
        self.output = output
        self.calls: list[dict[str, str]] = []

    def __call__(self, *, system: str, user: str) -> str:
        self.calls.append({"system": system, "user": user})
        if isinstance(self.output, str):
            return self.output
        return json.dumps(self.output)


def _valid_simple_plan() -> dict[str, object]:
    return {
        "objective": (
            "Establish what official sources state about documents that may "
            "be required for a UAE visit visa, if any such information is published."
        ),
        "evidence_requirements": [
            "Whether official sources list documents associated with a UAE visit visa",
            "Any published conditions or restrictions attached to those documents",
        ],
        "retrieval_strategy": (
            "Retrieve official UAE government visit visa material that addresses "
            "document requirements and related conditions."
        ),
    }


def _valid_multi_part_plan() -> dict[str, object]:
    return {
        "objective": (
            "Establish what official sources state about UAE visit visa "
            "requirements, permitted stay duration, and application process."
        ),
        "evidence_requirements": [
            "Eligibility or entry requirements published for a UAE visit visa",
            "Permitted stay duration published for a UAE visit visa",
            "Application process steps published for a UAE visit visa",
        ],
        "retrieval_strategy": (
            "Retrieve official UAE government visit visa material covering "
            "requirements, stay duration, and application process."
        ),
    }


class SimpleQuestionTests(unittest.TestCase):
    def test_returns_valid_structured_plan(self) -> None:
        llm = FakePlannerLLM(_valid_simple_plan())
        plan = create_plan(SIMPLE_QUESTION, complete=llm)

        self.assertIsInstance(plan, ResearchPlan)
        self.assertTrue(plan.objective)
        self.assertIsInstance(plan.evidence_requirements, list)
        self.assertGreaterEqual(len(plan.evidence_requirements), 1)
        self.assertTrue(all(isinstance(item, str) and item for item in plan.evidence_requirements))
        self.assertTrue(plan.retrieval_strategy)
        self.assertEqual(len(llm.calls), 1)
        self.assertEqual(llm.calls[0]["user"], SIMPLE_QUESTION)
        self.assertIn("Do not answer the question", llm.calls[0]["system"])
        self.assertEqual(llm.calls[0]["system"], SYSTEM_PROMPT)


class MultiPartQuestionTests(unittest.TestCase):
    def test_preserves_multiple_information_needs(self) -> None:
        llm = FakePlannerLLM(_valid_multi_part_plan())
        plan = create_plan(MULTI_PART_QUESTION, complete=llm)

        self.assertGreaterEqual(len(plan.evidence_requirements), 3)
        combined = " ".join(plan.evidence_requirements).lower()
        self.assertTrue(
            any(token in combined for token in ("requirement", "eligibility")),
            msg="expected a requirement-related evidence item",
        )
        self.assertTrue(
            any(token in combined for token in ("stay", "duration")),
            msg="expected a stay-duration evidence item",
        )
        self.assertTrue(
            any(token in combined for token in ("application", "process")),
            msg="expected an application-process evidence item",
        )
        self.assertEqual(llm.calls[0]["user"], MULTI_PART_QUESTION)
        self.assertIn("Break complex or multi-part questions", llm.calls[0]["system"])


class MalformedOutputTests(unittest.TestCase):
    def test_non_json_output_raises_planning_error(self) -> None:
        llm = FakePlannerLLM("The documents required are a passport and a photo.")
        with self.assertRaises(PlanningError):
            create_plan(SIMPLE_QUESTION, complete=llm)

    def test_missing_fields_raise_planning_error(self) -> None:
        llm = FakePlannerLLM({"objective": "Find visa facts"})
        with self.assertRaises(PlanningError):
            create_plan(SIMPLE_QUESTION, complete=llm)

    def test_empty_evidence_list_raises_planning_error(self) -> None:
        llm = FakePlannerLLM(
            {
                "objective": "Establish official visit visa document information.",
                "evidence_requirements": ["  ", ""],
                "retrieval_strategy": "Retrieve official visit visa material.",
            }
        )
        with self.assertRaises(PlanningError):
            create_plan(SIMPLE_QUESTION, complete=llm)

    def test_llm_failure_becomes_planning_error(self) -> None:
        def boom(*, system: str, user: str) -> str:
            raise RuntimeError("network down")

        with self.assertRaises(PlanningError):
            create_plan(SIMPLE_QUESTION, complete=boom)


class EmptyQuestionTests(unittest.TestCase):
    def test_empty_question_is_rejected_without_llm(self) -> None:
        llm = FakePlannerLLM(_valid_simple_plan())
        with self.assertRaises(PlanningError):
            create_plan("", complete=llm)
        self.assertEqual(llm.calls, [])


class WhitespaceQuestionTests(unittest.TestCase):
    def test_whitespace_question_is_rejected_without_llm(self) -> None:
        llm = FakePlannerLLM(_valid_simple_plan())
        with self.assertRaises(PlanningError):
            create_plan("   ", complete=llm)
        self.assertEqual(llm.calls, [])


if __name__ == "__main__":
    unittest.main()
