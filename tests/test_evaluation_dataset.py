"""Structural validation of the real official-source evaluation set."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "questions.json"

REQUIRED_FIELDS = (
    "question_id",
    "question",
    "category",
    "source_url",
    "source_title",
    "relevant_section",
    "relevant_evidence",
    "evidence_locator",
)

ALLOWED_HOSTS = {
    "u.ae",
    "www.u.ae",
    "gdrfad.gov.ae",
    "www.gdrfad.gov.ae",
    "icp.gov.ae",
    "www.icp.gov.ae",
}


class EvaluationDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(DATASET.read_text(encoding="utf-8"))
        cls.questions = cls.payload["questions"]

    def test_dataset_size_and_unique_ids(self) -> None:
        self.assertGreaterEqual(len(self.questions), 15)
        ids = [item["question_id"] for item in self.questions]
        self.assertEqual(len(ids), len(set(ids)))

    def test_each_question_has_official_source_and_evidence(self) -> None:
        for item in self.questions:
            with self.subTest(question_id=item.get("question_id")):
                for field in REQUIRED_FIELDS:
                    self.assertIn(field, item)
                    self.assertTrue(str(item[field]).strip(), msg=f"empty {field}")
                host = urlparse(item["source_url"]).netloc.lower()
                self.assertIn(host, ALLOWED_HOSTS)
                locator = item["evidence_locator"]
                self.assertIn("section", locator)
                self.assertIn("quote", locator)
                quote = locator["quote"].strip()
                self.assertGreaterEqual(len(quote), 20)
                self.assertIn(quote, item["relevant_evidence"])


if __name__ == "__main__":
    unittest.main()
