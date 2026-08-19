"""Groq chat completions client for the Research Planner.

The rest of the planner talks to this module, not to Groq directly.
HTTPX is used so no extra LLM SDK is required.
"""

from __future__ import annotations

import os

import httpx

from uae_government_research_agent.planner.errors import PlanningError

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY_ENV = "GROQ_API_KEY"
GROQ_MODEL_ENV = "GROQ_MODEL"
# Used only when GROQ_MODEL is unset. Override with the environment variable.
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
_TIMEOUT = httpx.Timeout(30.0)


class GroqPlannerClient:
    """Minimal Groq chat client. Tests replace this object entirely."""

    def __init__(self, *, http_client: httpx.Client | None = None) -> None:
        self._http_client = http_client

    def complete(self, *, system: str, user: str) -> str:
        api_key = os.environ.get(GROQ_API_KEY_ENV, "").strip()
        if not api_key:
            raise PlanningError(
                f"{GROQ_API_KEY_ENV} is not set; cannot create a research plan."
            )
        model = os.environ.get(GROQ_MODEL_ENV, "").strip() or DEFAULT_GROQ_MODEL
        payload = {
            "model": model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        owns_client = self._http_client is None
        client = self._http_client or httpx.Client(timeout=_TIMEOUT)
        try:
            response = client.post(GROQ_CHAT_URL, json=payload, headers=headers)
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPError as exc:
            raise PlanningError("Groq request failed; cannot create a research plan.") from exc
        except ValueError as exc:
            raise PlanningError("Groq returned a non-JSON response.") from exc
        finally:
            if owns_client:
                client.close()

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise PlanningError("Groq response did not contain message content.") from exc
        if not isinstance(content, str) or not content.strip():
            raise PlanningError("Groq response did not contain message content.")
        return content
