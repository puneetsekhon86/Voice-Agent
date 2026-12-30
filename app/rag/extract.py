"""Load dynamic webpages with Playwright + asyncio, preserving all tags and links,
and track loaded URLs in local memory.
"""

from __future__ import annotations

import asyncio
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urljoin, urldefrag, urlparse

import httpx
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from app.config import settings

INGEST_SOURCE_URL = settings.INGEST_SOURCE_URL
INGEST_LANGUAGE = settings.INGEST_LANGUAGE or "en"
NON_ENGLISH_LOCALE_SEGMENTS = {
    "es", "pt", "ru", "zh", "fr", "de", "id", "ja", "ko", "ar", "tr", "vi",
    "pt-br", "zh-hans", "zh-hant", "es-es", "es-mx",
}
DEFAULT_EXCLUDE_PATTERNS = ("-old", "cookie")


def normalize_url(url: str) -> str:
    """Normalize a URL by removing URL fragments and trailing slashes."""
    clean_url, _ = urldefrag(url.strip())
    return clean_url.rstrip("/") or clean_url


@dataclass
class ExtractedTag:
    """A single HTML tag extracted from the rendered page."""

    name: str
    text: str
    attrs: dict[str, object] = field(default_factory=dict)


@dataclass
class ExtractedPage:
    """Rendered page content with all tags, resolved links, and metadata."""

    requested_url: str
    final_url: str
    language: str
    title: str
    html: str
    tags: list[ExtractedTag]
    links: list[str]
    loaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class LoadedURLMemory:
    """In-memory tracker of all URLs loaded during the process lifetime."""

    def __init__(self) -> None:
        self._pages: dict[str, ExtractedPage] = {}

    def has_loaded(self, url: str) -> bool:
        return normalize_url(url) in self._pages

    def get(self, url: str) -> ExtractedPage | None:
        return self._pages.get(normalize_url(url))

    def record(self, page: ExtractedPage) -> None:
        self._pages[normalize_url(page.requested_url)] = page
        self._pages[normalize_url(page.final_url)] = page

    def list_urls(self) -> list[str]:
        return sorted(self._pages.keys())

    def clear(self) -> None:
        self._pages.clear()

    def __len__(self) -> int:
        return len(self._pages)


# Module-level local memory tracking all URLs loaded in this process.
url_memory = LoadedURLMemory()


def _detect_language(soup: BeautifulSoup, default_language: str) -> str:
    html_tag = soup.find("html")
    if html_tag and html_tag.get("lang"):
        raw_lang = str(html_tag.get("lang")).strip().lower()
        if raw_lang:
            return raw_lang.split("-")[0]
    return default_language


def _extract_all_tags_and_links(
    html_content: str, base_url: str
) -> tuple[list[ExtractedTag], list[str], str, str]:
    soup = BeautifulSoup(html_content, "html.parser")
    language = _detect_language(soup, INGEST_LANGUAGE)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    tags: list[ExtractedTag] = []
    links: list[str] = []
    seen_links: set[str] = set()

    for element in soup.find_all(True):
        attrs = dict(element.attrs)
        if element.name == "a" and attrs.get("href"):
            raw_href = str(attrs["href"]).strip()
            if raw_href and not raw_href.startswith(("javascript:", "mailto:", "tel:")):
                resolved_href = normalize_url(urljoin(base_url, raw_href))
                attrs["href"] = resolved_href
                if resolved_href not in seen_links:
                    seen_links.add(resolved_href)
                    links.append(resolved_href)

        tags.append(
            ExtractedTag(
                name=element.name,
                text=element.get_text(" ", strip=True),
                attrs=attrs,
            )
        )

    return tags, links, language, title


async def _render_in_context(
    context,
    url: str,
    *,
    timeout_ms: int = 30_000,
    memory: LoadedURLMemory = url_memory,
) -> ExtractedPage:
    """Render a single URL using an existing Playwright browser context."""
    page = await context.new_page()
    try:
        response = await page.goto(
            url, wait_until="domcontentloaded", timeout=timeout_ms
        )
        if response is not None and response.status >= 400:
            raise RuntimeError(f"Failed to load {url}: HTTP {response.status}")

        # Give dynamic JS content a brief chance to finish network requests.
        try:
            await page.wait_for_load_state("networkidle", timeout=5_000)
        except Exception:
            pass

        final_url = page.url
        html_content = await page.content()
    finally:
        await page.close()

    if not html_content.strip():
        raise RuntimeError(f"Loaded empty HTML content for: {url}")

    tags, links, detected_language, title = _extract_all_tags_and_links(
        html_content, base_url=final_url
    )
    extracted = ExtractedPage(
        requested_url=url,
        final_url=final_url,
        language=detected_language,
        title=title,
        html=html_content,
        tags=tags,
        links=links,
    )
    memory.record(extracted)
    return extracted


async def load_page(
    url: str = INGEST_SOURCE_URL,
    *,
    language: str = INGEST_LANGUAGE,
    timeout_ms: int = 30_000,
    force_reload: bool = False,
    memory: LoadedURLMemory = url_memory,
) -> ExtractedPage:
    """Render a dynamic webpage with Playwright and return all tags and links.

    Skips re-fetching if the URL is already tracked in `memory` unless `force_reload=True`.
    """
    if not force_reload:
        cached = memory.get(url)
        if cached is not None:
            return cached

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            context = await browser.new_context(
                locale=language,
                extra_http_headers={"Accept-Language": f"{language},en;q=0.9"},
            )
            return await _render_in_context(
                context, url, timeout_ms=timeout_ms, memory=memory
            )
        finally:
            await browser.close()


async def load_pages(
    urls: list[str],
    *,
    language: str = INGEST_LANGUAGE,
    timeout_ms: int = 30_000,
    force_reload: bool = False,
    skip_errors: bool = True,
    memory: LoadedURLMemory = url_memory,
) -> list[ExtractedPage]:
    """Load multiple URLs reusing a single Chromium browser instance.

    When `skip_errors=True`, individual page timeouts/HTTP errors are logged and skipped
    instead of aborting the entire batch.
    """
    results: list[ExtractedPage] = []
    urls_to_fetch: list[str] = []

    for url in urls:
        if not force_reload and memory.has_loaded(url):
            cached = memory.get(url)
            if cached is not None:
                results.append(cached)
        else:
            urls_to_fetch.append(url)

    if not urls_to_fetch:
        return results

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            context = await browser.new_context(
                locale=language,
                extra_http_headers={"Accept-Language": f"{language},en;q=0.9"},
            )
            for url in urls_to_fetch:
                try:
                    extracted = await _render_in_context(
                        context, url, timeout_ms=timeout_ms, memory=memory
                    )
                    results.append(extracted)
                except Exception as exc:
                    if not skip_errors:
                        raise
                    print(f"[warn] Skipping failed URL {url}: {exc}")
        finally:
            await browser.close()

    return results


def _matches_language_path(url: str, language: str) -> bool:
    """Filter sitemap URLs by locale path segment (e.g. skip /es/, /ru/ for 'en')."""
    path_segments = [seg.lower() for seg in urlparse(url).path.split("/") if seg]
    first_segment = path_segments[0] if path_segments else ""
    target = language.strip().lower().split("-")[0]

    if target == "en":
        return first_segment not in NON_ENGLISH_LOCALE_SEGMENTS
    return first_segment == target


def fetch_sitemap_urls(
    sitemap_url: str,
    *,
    language: str = INGEST_LANGUAGE,
    max_urls: int | None = 25,
    exclude_patterns: tuple[str, ...] = DEFAULT_EXCLUDE_PATTERNS,
    timeout_s: float = 20.0,
) -> list[str]:
    """Fetch and parse `<loc>` page URLs from an XML sitemap, filtered by language.

    Steps:
    1. Download the XML sitemap with `httpx.get(...)` (following redirects).
    2. Parse all `<loc>` elements using stdlib `xml.etree.ElementTree`.
    3. Filter by target `language` path segment, skip URLs matching `exclude_patterns`
       (default: `("-old", "cookie")`), deduplicate via `normalize_url`,
       and cap at `max_urls` (or return all when `max_urls=None`).
    """
    if max_urls is not None and max_urls < 1:
        raise ValueError("max_urls must be at least 1 or None")

    response = httpx.get(
        sitemap_url,
        follow_redirects=True,
        timeout=timeout_s,
        headers={
            "Accept-Language": f"{language},en;q=0.9",
            "User-Agent": "EnterpriseVoiceAgentCrawler/1.0",
        },
    )
    response.raise_for_status()

    root = ET.fromstring(response.text)
    urls: list[str] = []
    seen: set[str] = set()

    for elem in root.iter():
        if not elem.tag.endswith("loc") or not elem.text:
            continue
        candidate = normalize_url(elem.text)
        if not candidate.startswith(("http://", "https://")):
            continue
        if not _matches_language_path(candidate, language):
            continue
        lowered_path = urlparse(candidate).path.lower()
        if any(pat in lowered_path for pat in exclude_patterns):
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        urls.append(candidate)
        if max_urls is not None and len(urls) >= max_urls:
            break

    return urls
    


async def _main() -> None:
    page = await load_page(INGEST_SOURCE_URL, language=INGEST_LANGUAGE)
    print(f"Requested URL : {page.requested_url}")
    print(f"Final URL     : {page.final_url}")
    print(f"Title         : {page.title}")
    print(f"Language      : {page.language}")
    print(f"Total tags    : {len(page.tags)}")
    print(f"Total links   : {len(page.links)}")
    print(f"Tracked URLs  : {url_memory.list_urls()}")
    if page.links:
        print("Sample links  :")
        for link in page.links[:10]:
            print(f"  - {link}")


if __name__ == "__main__":
    asyncio.run(_main())
