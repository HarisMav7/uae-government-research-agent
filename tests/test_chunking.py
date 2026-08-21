"""Chunking layer tests. No live API or embedding calls."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking import (
    STRATEGY_NAMES,
    Chunk,
    ChunkingError,
    chunk_document,
)
from uae_government_research_agent.ingestion.document import CleanDocument, DocumentMetadata

ACCESS = datetime(2026, 8, 19, 16, 20, 55, tzinfo=timezone.utc)
URL = "https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa"

VISIT_HTML = """<!DOCTYPE html>
<html>
<head><title>Visit visa | The Official Platform of the UAE Government</title></head>
<body>
<header>
<nav><a href="/en/">Home</a></nav>
<main class="head-services"><h2>Visit visa</h2></main>
</header>
<main id="mainContentContainer">
<section>
<h3>Visit visa types</h3>
<p>The UAE publishes visit visa categories for applicants.</p>
<p>Each category may have its own conditions.</p>
<table>
<tr><th>Category</th><th>Stay</th></tr>
<tr><td>Tourist</td><td>30 days</td></tr>
<tr><td>Family</td><td>90 days</td></tr>
</table>
<ul>
<li>Jobseeker visit visa</li>
<li>Visit visa to explore investment opportunities</li>
</ul>
</section>
</main>
<footer>About U.AE</footer>
</body>
</html>
"""


def _document(text: str) -> CleanDocument:
    return CleanDocument(
        text=text,
        metadata=DocumentMetadata(
            source="The Official Platform of the UAE Government",
            title="Visit visa | The Official Platform of the UAE Government",
            url=URL,
            access_time=ACCESS,
        ),
    )


class EmptyAndSmallTests(unittest.TestCase):
    def test_empty_document_returns_no_chunks(self) -> None:
        for strategy in STRATEGY_NAMES:
            with self.subTest(strategy=strategy):
                chunks = chunk_document(_document(""), strategy=strategy)
                self.assertEqual(chunks, [])

    def test_small_document_is_a_single_paragraph_chunk(self) -> None:
        chunks = chunk_document(_document("Visit visa information."), strategy="paragraph")
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].text, "Visit visa information.")


class ParagraphAndSentenceTests(unittest.TestCase):
    def test_multiple_paragraphs(self) -> None:
        text = "First paragraph about eligibility.\n\nSecond paragraph about stay duration."
        chunks = chunk_document(_document(text), strategy="paragraph")
        self.assertEqual(len(chunks), 2)
        self.assertIn("eligibility", chunks[0].text)
        self.assertIn("stay duration", chunks[1].text)

    def test_sentence_level_splits_sentences(self) -> None:
        text = "Eligibility is published. Stay duration is published. Apply through official channels."
        chunks = chunk_document(_document(text), strategy="sentence")
        self.assertGreaterEqual(len(chunks), 3)
        self.assertTrue(any("Eligibility" in chunk.text for chunk in chunks))


class HeadingAndHtmlTests(unittest.TestCase):
    def test_section_strategy_keeps_heading_context(self) -> None:
        chunks = chunk_document(
            _document("Visit visa types\nThe UAE publishes visit visa categories."),
            strategy="section",
            html=VISIT_HTML,
        )
        self.assertTrue(chunks)
        self.assertTrue(any(chunk.section and "Visit visa" in chunk.section for chunk in chunks))
        self.assertFalse(any("About U.AE" in chunk.text for chunk in chunks))
        self.assertFalse(any(chunk.text == "Home" for chunk in chunks))

    def test_html_structure_is_used_when_provided(self) -> None:
        chunks = chunk_document(
            _document("fallback text only"),
            strategy="document_specific",
            html=VISIT_HTML,
            document_type="html",
        )
        joined = " ".join(chunk.text for chunk in chunks)
        self.assertIn("visit visa categories", joined.lower())
        self.assertNotIn("fallback text only", joined)


class LongTextAndOverlapTests(unittest.TestCase):
    def test_long_text_is_split(self) -> None:
        words = " ".join(f"word{i:03d}" for i in range(80))
        chunks = chunk_document(_document(words), strategy="fixed_length", max_chars=80)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk.text) <= 80 for chunk in chunks))

    def test_sliding_window_overlap(self) -> None:
        text = " ".join(f"token{i:02d}" for i in range(30))
        chunks = chunk_document(
            _document(text),
            strategy="sliding_window",
            max_chars=40,
            overlap=12,
        )
        self.assertGreater(len(chunks), 1)
        shared = False
        for left, right in zip(chunks, chunks[1:]):
            left_tail = set(left.text.split()[-3:])
            right_head = set(right.text.split()[:3])
            if left_tail & right_head:
                shared = True
                break
        self.assertTrue(shared, msg="expected overlapping tokens between adjacent windows")


class MetadataAndIdTests(unittest.TestCase):
    def test_metadata_is_preserved(self) -> None:
        chunks = chunk_document(_document("A published visit visa note."), strategy="sentence")
        self.assertEqual(len(chunks), 1)
        chunk = chunks[0]
        self.assertIsInstance(chunk, Chunk)
        self.assertEqual(chunk.source, "The Official Platform of the UAE Government")
        self.assertEqual(chunk.title, "Visit visa | The Official Platform of the UAE Government")
        self.assertEqual(chunk.url, URL)
        self.assertEqual(chunk.access_time, ACCESS)
        self.assertEqual(chunk.source_document_id, "en-information-and-services-visa-and-emirates-id-Types-of-visas-Visit-visa")
        self.assertEqual(chunk.strategy, "sentence")

    def test_chunk_ids_are_stable_and_unique(self) -> None:
        text = "Alpha sentence. Beta sentence. Gamma sentence."
        chunks = chunk_document(_document(text), strategy="sentence")
        ids = [chunk.chunk_id for chunk in chunks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all("::sentence::" in item for item in ids))
        again = chunk_document(_document(text), strategy="sentence")
        self.assertEqual([c.chunk_id for c in again], ids)
        self.assertEqual([c.text for c in again], [c.text for c in chunks])


class StrategySelectionTests(unittest.TestCase):
    def test_all_named_strategies_run(self) -> None:
        text = "Visit visa heading\n\nApplicants must verify published requirements. Stay duration is listed separately."
        for strategy in STRATEGY_NAMES:
            with self.subTest(strategy=strategy):
                chunks = chunk_document(_document(text), strategy=strategy, html=VISIT_HTML)
                self.assertIsInstance(chunks, list)
                self.assertTrue(all(chunk.strategy == strategy for chunk in chunks))

    def test_invalid_strategy_raises(self) -> None:
        with self.assertRaises(ChunkingError) as raised:
            chunk_document(_document("text"), strategy="adaptive_ai")
        self.assertIn("Unknown chunking strategy", str(raised.exception))
        self.assertIn("paragraph", str(raised.exception))

    def test_unsupported_document_type_raises(self) -> None:
        with self.assertRaises(ChunkingError) as raised:
            chunk_document(
                _document("text"),
                strategy="document_specific",
                document_type="pdf",
            )
        self.assertIn("pdf", str(raised.exception))
        self.assertIn("HTML", str(raised.exception))


class StructuredContentTests(unittest.TestCase):
    def test_table_kept_as_one_unit(self) -> None:
        chunks = chunk_document(
            _document("Category Stay Tourist 30 days"),
            strategy="structured",
            html=VISIT_HTML,
        )
        tables = [chunk for chunk in chunks if "Tourist" in chunk.text and "30 days" in chunk.text]
        self.assertTrue(tables)
        self.assertTrue(any("Family" in chunk.text and "90 days" in chunk.text for chunk in tables))
        self.assertTrue(any(" | " in chunk.text for chunk in tables))

    def test_list_kept_together(self) -> None:
        chunks = chunk_document(_document("list"), strategy="structured", html=VISIT_HTML)
        lists = [chunk for chunk in chunks if "Jobseeker visit visa" in chunk.text]
        self.assertTrue(lists)
        self.assertTrue(any("investment opportunities" in chunk.text for chunk in lists))


class SemanticInjectionTests(unittest.TestCase):
    def test_injected_detector_is_used(self) -> None:
        class EverySentence:
            def split(self, sentences: list[str]) -> list[list[str]]:
                return [[sentence] for sentence in sentences]

        text = "First topic stays here. Completely different second topic. Third topic again."
        chunks = chunk_document(
            _document(text),
            strategy="semantic",
            semantic_detector=EverySentence(),
        )
        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(chunk.strategy == "semantic" for chunk in chunks))

    def test_default_semantic_detector_needs_no_api(self) -> None:
        text = (
            "Visit visa documents are listed on the official page. "
            "The same page mentions visit visa documents again. "
            "Unrelated astronomy discussion about Mars rocks. "
            "Further astronomy claims about Mars rocks continue."
        )
        chunks = chunk_document(_document(text), strategy="semantic")
        self.assertGreaterEqual(len(chunks), 1)
        self.assertTrue(all(chunk.strategy == "semantic" for chunk in chunks))


class HybridTests(unittest.TestCase):
    def test_hybrid_respects_size_after_structure(self) -> None:
        long_para = " ".join(["Published requirement statement."] * 40)
        html = f"<html><body><h2>Rules</h2><p>{long_para}</p></body></html>"
        chunks = chunk_document(
            _document(long_para),
            strategy="hybrid",
            html=html,
            max_chars=80,
        )
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk.text) <= 80 for chunk in chunks))
        self.assertTrue(any(chunk.section == "Rules" for chunk in chunks))


if __name__ == "__main__":
    unittest.main()
