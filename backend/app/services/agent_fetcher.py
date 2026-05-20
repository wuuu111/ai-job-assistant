from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup


MAX_HTML_BYTES = 1_000_000
FETCH_TIMEOUT_SECONDS = 12
USER_AGENT = "ApplyAIJobAssistantBot/0.1 (+local MVP; public pages only)"


@dataclass
class FetchResult:
    url: str
    status: str
    html: str | None = None
    error_message: str | None = None


def fetch_public_html(url: str) -> FetchResult:
    try:
        with httpx.Client(timeout=FETCH_TIMEOUT_SECONDS, follow_redirects=True) as client:
            response = client.get(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
        content_type = response.headers.get("content-type", "")
        if response.status_code >= 400:
            return FetchResult(url=url, status="fetch_failed", error_message=f"HTTP {response.status_code}")
        if "text/html" not in content_type:
            return FetchResult(url=url, status="fetch_failed", error_message="URL did not return HTML")
        content = response.content[: MAX_HTML_BYTES + 1]
        if len(content) > MAX_HTML_BYTES:
            return FetchResult(url=url, status="fetch_failed", error_message="HTML response exceeded size limit")
        return FetchResult(url=url, status="success", html=content.decode(response.encoding or "utf-8", errors="ignore"))
    except httpx.TimeoutException:
        return FetchResult(url=url, status="fetch_failed", error_message="Fetch timed out")
    except Exception as exc:
        return FetchResult(url=url, status="fetch_failed", error_message=str(exc)[:500])


def extract_job_text(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    title = (soup.title.string or "").strip() if soup.title else ""
    heading = ""
    h1 = soup.find("h1")
    if h1:
        heading = h1.get_text(" ", strip=True)

    text = soup.get_text("\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 2]
    deduped: list[str] = []
    seen: set[str] = set()
    for line in lines:
        normalized = line.lower()
        if normalized not in seen:
            deduped.append(line)
            seen.add(normalized)
    raw_jd = "\n".join(deduped[:500]).strip()
    return {
        "title": heading or title or "Imported Job",
        "raw_jd": raw_jd,
    }


def company_from_url(url: str) -> str:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return host.split(".")[0].replace("-", " ").title() if host else "Imported Company"
