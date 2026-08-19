"""GroqPlannerClient tests. Uses a dummy env value and mocked HTTP only."""

from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

import httpx

from uae_government_research_agent.planner.errors import PlanningError
from uae_government_research_agent.planner.groq_client import (
    GROQ_API_KEY_ENV,
    GROQ_MODEL_ENV,
    GroqPlannerClient,
)


def _groq_http_client(status_code: int, body: dict | str) -> httpx.Client:
    payload = body if isinstance(body, str) else json.dumps(body)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code,
            text=payload,
            headers={"content-type": "application/json"},
            request=request,
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


class GroqPlannerClientTests(unittest.TestCase):
    def test_missing_api_key_raises_planning_error(self) -> None:
        env = {k: v for k, v in os.environ.items() if k not in {GROQ_API_KEY_ENV, GROQ_MODEL_ENV}}
        with patch.dict(os.environ, env, clear=True):
            client = GroqPlannerClient(http_client=_groq_http_client(200, {}))
            with self.assertRaises(PlanningError) as raised:
                client.complete(system="s", user="q")
        self.assertIn(GROQ_API_KEY_ENV, str(raised.exception))

    def test_reads_message_content_from_mocked_groq_response(self) -> None:
        groq_body = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "objective": "Establish official visit visa document information.",
                                "evidence_requirements": ["Published document requirements"],
                                "retrieval_strategy": "Retrieve official visit visa material.",
                            }
                        )
                    }
                }
            ]
        }
        dummy = "test-placeholder-not-a-real-secret"
        with patch.dict(
            os.environ,
            {GROQ_API_KEY_ENV: dummy, GROQ_MODEL_ENV: "test-model"},
        ):
            http_client = _groq_http_client(200, groq_body)
            self.addCleanup(http_client.close)
            text = GroqPlannerClient(http_client=http_client).complete(system="s", user="q")
        self.assertIn("evidence_requirements", text)

    def test_http_error_becomes_planning_error(self) -> None:
        dummy = "test-placeholder-not-a-real-secret"
        with patch.dict(
            os.environ,
            {GROQ_API_KEY_ENV: dummy, GROQ_MODEL_ENV: "test-model"},
        ):
            http_client = _groq_http_client(500, {"error": "unavailable"})
            self.addCleanup(http_client.close)
            with self.assertRaises(PlanningError):
                GroqPlannerClient(http_client=http_client).complete(system="s", user="q")


if __name__ == "__main__":
    unittest.main()
