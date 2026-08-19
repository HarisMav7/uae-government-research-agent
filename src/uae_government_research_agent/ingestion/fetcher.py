"""HTTP retrieval for a configured source URL."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

USER_AGENT = "uae-government-research-agent/0.0.0"
DEFAULT_TIMEOUT = httpx.Timeout(30.0)


class FetchError(Exception):
    """Raised when the source cannot be retrieved."""

    def __init__(
        self,
        message: str,
        *,
        url: str,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.url = url
        self.status_code = status_code


@dataclass(frozen=True)
class RawResponse:
    requested_url: str
    url: str
    status_code: int
    content_type: str
    encoding: str | None
    content: bytes
    text: str


def fetch_url(url: str, *, client: httpx.Client | None = None) -> RawResponse:
    """Request ``url`` and return the raw HTTP response content.

    ``client`` is accepted so tests can supply a mock transport. When omitted,
    a short-lived client is created with a timeout and redirect following.
    """
    owns_client = client is None
    if owns_client:
        client = httpx.Client(
            timeout=DEFAULT_TIMEOUT,
            follow_redirects=True,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            },
        )
    assert client is not None
    try:
        response = client.get(url)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise FetchError(
            f"HTTP {exc.response.status_code} for {url}",
            url=str(exc.request.url),
            status_code=exc.response.status_code,
        ) from exc
    except httpx.HTTPError as exc:
        raise FetchError(f"Failed to fetch {url}: {exc}", url=url) from exc
    finally:
        if owns_client:
            client.close()

    content_type = response.headers.get("content-type", "")
    return RawResponse(
        requested_url=url,
        url=str(response.url),
        status_code=response.status_code,
        content_type=content_type,
        encoding=response.encoding,
        content=response.content,
        text=response.text,
    )
