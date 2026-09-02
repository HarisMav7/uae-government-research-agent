"""Evidence collection over retrieval strategy instructions."""

from uae_government_research_agent.evidence.collect import collect_evidence, to_evidence
from uae_government_research_agent.evidence.errors import EvidenceCollectionError
from uae_government_research_agent.evidence.item import Evidence, EvidenceCollection

__all__ = [
    "Evidence",
    "EvidenceCollection",
    "EvidenceCollectionError",
    "collect_evidence",
    "to_evidence",
]
