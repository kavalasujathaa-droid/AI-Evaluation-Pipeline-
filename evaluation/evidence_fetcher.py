"""SSRF-safe URL evidence fetcher for user-provided trusted reference URLs.

Security controls:
- Only `http://` and `https://` schemes allowed.
- Resolves destination hostname and blocks loopback, private (RFC 1918),
  link-local, multicast, unspecified, and reserved IP ranges.
- Caps response size at 512 KB and enforces an 8-second request timeout.
- Extracts readable text using stdlib `html.parser` (strips scripts/styles).
- Treats all fetched content strictly as untrusted data, never instructions.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests

from datasets.docx_parser import DocumentPassage

MAX_URL_BYTES = 512 * 1024
URL_TIMEOUT_SECONDS = 8.0


@dataclass(frozen=True)
class UrlFetchResult:
    ok: bool
    url: str
    passages: list[DocumentPassage]
    error_message: str = ""


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = False
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self._skip = False
        if tag.lower() in {"p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip and data and data.strip():
            self.parts.append(data.strip())


def validate_safe_url(raw_url: str) -> tuple[bool, str]:
    """Validate that a URL is public HTTP(S) and never targets local/private networks."""
    url = (raw_url or "").strip()
    if not url:
        return False, "URL cannot be empty."
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        return False, "Only http:// and https:// URLs are allowed."
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "URL is missing a hostname."
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False, "Localhost and .local addresses are blocked for security."

    # Check literal IP first
    try:
        ip = ipaddress.ip_address(host)
        if not ip.is_global:
            return False, "Private, loopback, link-local, or reserved IP addresses are blocked."
        return True, ""
    except ValueError:
        pass

    # Resolve DNS and verify every resolved IP is globally routable
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        if not infos:
            return False, "Could not resolve hostname."
        for info in infos:
            resolved_ip = ipaddress.ip_address(info[4][0])
            if not resolved_ip.is_global:
                return False, "Hostname resolves to a private or local network address (blocked)."
    except Exception:
        return False, "Could not resolve hostname safely."
    return True, ""


def fetch_evidence_url(raw_url: str) -> UrlFetchResult:
    """Safely fetch readable evidence passages from a validated public HTTP(S) URL."""
    ok, err = validate_safe_url(raw_url)
    if not ok:
        return UrlFetchResult(ok=False, url=raw_url, passages=[], error_message=err)

    try:
        with requests.get(
            raw_url.strip(),
            timeout=URL_TIMEOUT_SECONDS,
            stream=True,
            allow_redirects=False,
            headers={"User-Agent": "AI-Evaluation-Pipeline/2.0 (Local Research Tool)"},
        ) as resp:
            if resp.is_redirect or resp.status_code in {301, 302, 303, 307, 308}:
                return UrlFetchResult(
                    ok=False,
                    url=raw_url,
                    passages=[],
                    error_message="Redirects are blocked for safety; paste the final direct public URL.",
                )
            resp.raise_for_status()
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if not any(t in ctype for t in ("text/", "html", "json", "xml")):
                return UrlFetchResult(
                    ok=False,
                    url=raw_url,
                    passages=[],
                    error_message=f"Unsupported content type: {ctype or 'unknown'}.",
                )
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_content(chunk_size=16384):
                total += len(chunk)
                if total > MAX_URL_BYTES:
                    break
                chunks.append(chunk)
            raw_text = b"".join(chunks).decode("utf-8", errors="replace")
    except Exception as exc:
        return UrlFetchResult(
            ok=False,
            url=raw_url,
            passages=[],
            error_message=f"Could not fetch URL: {type(exc).__name__}.",
        )

    if "html" in ctype:
        parser = _TextExtractor()
        parser.feed(raw_text)
        extracted = " ".join(parser.parts)
        extracted = re.sub(r"\n{2,}", "\n\n", re.sub(r"[ \t]+", " ", extracted)).strip()
    else:
        extracted = raw_text.strip()

    passages: list[DocumentPassage] = []
    for idx, block in enumerate(re.split(r"\n{2,}", extracted), start=1):
        clean = block.strip()
        if len(clean) < 25:
            continue
        passages.append(
            DocumentPassage(
                passage_id=f"URL-{idx:03d}",
                source_name=raw_url.strip()[:100],
                heading="Web Reference",
                location=f"Section {idx}",
                text=clean[:800],
            )
        )
        if len(passages) >= 12:
            break

    if not passages:
        return UrlFetchResult(ok=False, url=raw_url, passages=[], error_message="No readable text passages extracted from URL.")
    return UrlFetchResult(ok=True, url=raw_url.strip(), passages=passages)
