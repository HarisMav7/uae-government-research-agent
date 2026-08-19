"""Ingestion tests. HTTP is mocked; tests do not call u.ae."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from uae_government_research_agent.ingestion.document import DocumentMetadata
from uae_government_research_agent.ingestion.fetcher import FetchError, fetch_url
from uae_government_research_agent.ingestion.parse import parse_html
from uae_government_research_agent.ingestion.pipeline import ingest
from uae_government_research_agent.ingestion.raw_store import preserve_raw
from uae_government_research_agent.ingestion.source import SOURCE_NAME, VISIT_VISA_URL

VISIT_VISA_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Visit visa | The Official Platform of the UAE Government</title>
    <meta property="og:url" content="https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa" />
    <script>window.tracking = true;</script>
</head>
<body>
    <header>
        <nav>
            <a href="/en/">Home</a>
            <a href="/en/Help">Help</a>
        </nav>
        <main class="head-services">
            <ul class="breadcrumb">
                <li><a href="/en/information-and-services">Life in the UAE</a></li>
                <li>Visit visa</li>
            </ul>
            <h2>Visit visa</h2>
        </main>
    </header>
    <main id="mainContentContainer">
        <section class="services-subcard">
            <a href="/en/information-and-services/visa-and-emirates-id/Types-of-visas/Investor-visa/visit-visa-to-explore-investment-opportunities">
                <h6>Visit visa to explore investment opportunities</h6>
            </a>
            <a href="/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa/jobseeker-visit-visa">
                <h6>Jobseeker visit visa</h6>
            </a>
        </section>
    </main>
    <footer>
        <a href="/en/Footer/About-this-portal">About U.AE</a>
        <p>Footer chrome that must not appear in the clean document.</p>
    </footer>
    <script>alert("ignore");</script>
</body>
</html>
"""


def _client_for(status_code: int, html: str = VISIT_VISA_HTML) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code,
            text=html,
            headers={"content-type": "text/html; charset=utf-8"},
            request=request,
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


class FetchTests(unittest.TestCase):
    def test_successful_fetch_returns_raw_html(self) -> None:
        client = _client_for(200)
        self.addCleanup(client.close)

        raw = fetch_url(VISIT_VISA_URL, client=client)

        self.assertEqual(raw.status_code, 200)
        self.assertEqual(raw.requested_url, VISIT_VISA_URL)
        self.assertIn("text/html", raw.content_type)
        self.assertIn("Visit visa", raw.text)
        self.assertEqual(raw.content, raw.text.encode("utf-8"))

    def test_http_error_is_reported(self) -> None:
        client = _client_for(503, html="unavailable")
        self.addCleanup(client.close)

        with self.assertRaises(FetchError) as raised:
            fetch_url(VISIT_VISA_URL, client=client)

        self.assertEqual(raised.exception.status_code, 503)
        self.assertEqual(raised.exception.url, VISIT_VISA_URL)


class ParseTests(unittest.TestCase):
    def test_parse_extracts_main_content_and_drops_chrome(self) -> None:
        parsed = parse_html(VISIT_VISA_HTML, base_url=VISIT_VISA_URL)

        self.assertEqual(
            parsed.title,
            "Visit visa | The Official Platform of the UAE Government",
        )
        self.assertIn("Visit visa", parsed.text)
        self.assertIn("Visit visa to explore investment opportunities", parsed.text)
        self.assertIn("Jobseeker visit visa", parsed.text)
        self.assertIn(
            "https://u.ae/en/information-and-services/visa-and-emirates-id/"
            "Types-of-visas/Visit-visa/jobseeker-visit-visa",
            parsed.text,
        )
        self.assertNotIn("Help", parsed.text)
        self.assertNotIn("About U.AE", parsed.text)
        self.assertNotIn("Footer chrome", parsed.text)
        self.assertNotIn("window.tracking", parsed.text)
        self.assertNotIn("alert(", parsed.text)


class MetadataAndRawTests(unittest.TestCase):
    def test_metadata_is_preserved_on_ingest(self) -> None:
        access_time = datetime(2026, 8, 19, 16, 20, 55, tzinfo=timezone.utc)
        client = _client_for(200)
        self.addCleanup(client.close)

        with TemporaryDirectory() as tmp:
            document = ingest(
                VISIT_VISA_URL,
                raw_dir=Path(tmp),
                client=client,
                access_time=access_time,
            )

        self.assertIsInstance(document.metadata, DocumentMetadata)
        self.assertEqual(document.metadata.source, SOURCE_NAME)
        self.assertEqual(
            document.metadata.title,
            "Visit visa | The Official Platform of the UAE Government",
        )
        self.assertEqual(document.metadata.url, VISIT_VISA_URL)
        self.assertEqual(document.metadata.access_time, access_time)
        self.assertIn("Jobseeker visit visa", document.text)

    def test_raw_html_is_written_separately_from_clean_text(self) -> None:
        access_time = datetime(2026, 8, 19, 16, 20, 55, tzinfo=timezone.utc)
        client = _client_for(200)
        self.addCleanup(client.close)

        with TemporaryDirectory() as tmp:
            raw_dir = Path(tmp)
            document = ingest(
                VISIT_VISA_URL,
                raw_dir=raw_dir,
                client=client,
                access_time=access_time,
            )
            self.assertIsNotNone(document.raw_path)
            assert document.raw_path is not None
            self.assertTrue(document.raw_path.exists())
            self.assertEqual(document.raw_path.parent, raw_dir)
            raw_html = document.raw_path.read_text(encoding="utf-8")
            self.assertIn("<nav>", raw_html)
            self.assertIn("Footer chrome", raw_html)
            self.assertNotIn("<nav>", document.text)
            self.assertNotIn("Footer chrome", document.text)

    def test_preserve_raw_writes_response_bytes(self) -> None:
        raw = fetch_url(VISIT_VISA_URL, client=_client_for(200))
        access_time = datetime(2026, 8, 19, 12, 0, 0, tzinfo=timezone.utc)

        with TemporaryDirectory() as tmp:
            path = preserve_raw(raw, Path(tmp), access_time=access_time)
            self.assertEqual(path.read_bytes(), raw.content)
            self.assertTrue(path.name.endswith(".html"))
            self.assertIn("Visit-visa", path.name)


if __name__ == "__main__":
    unittest.main()
