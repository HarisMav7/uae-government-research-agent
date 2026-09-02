"""Evidence-grounded answer synthesis. Does not retrieve."""

from uae_government_research_agent.synthesis.errors import SynthesisError
from uae_government_research_agent.synthesis.result import GroundedStatement, SynthesizedAnswer
from uae_government_research_agent.synthesis.synthesize import synthesize_answer

__all__ = [
    "GroundedStatement",
    "SynthesizedAnswer",
    "SynthesisError",
    "synthesize_answer",
]
