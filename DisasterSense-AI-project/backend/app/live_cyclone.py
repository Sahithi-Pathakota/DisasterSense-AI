"""Read the latest official IMD cyclone advisory for the live dashboard."""

import re
import ssl
from functools import lru_cache
from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from pypdf import PdfReader
import truststore


IMD_ARCHIVE_URL = "https://mausam.imd.gov.in/responsive/cyclone_bulletin_archive.php"
SYSTEM_SSL_CONTEXT = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


class _AdvisoryLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = dict(attrs).get("href", "")
        if "cyclone_pdf/" in href and href.lower().endswith(".pdf"):
            self.hrefs.append(urljoin(IMD_ARCHIVE_URL, href))


def _get_text(url: str, limit: int | None = None) -> bytes:
    request = Request(url, headers={"User-Agent": "DisasterSenseAI-StudentPrototype/1.0"})
    with urlopen(request, timeout=15, context=SYSTEM_SSL_CONTEXT) as response:
        return response.read(limit) if limit else response.read()


def _parse_forecast_points(text: str) -> list[dict]:
    points = []
    pattern = re.compile(
        r"(\d{2}\.\d{2}\.\d{2}/\d{4})\s+"
        r"(\d{1,2}\.\d)/(\d{1,3}\.\d)\s+"
        r"([\d–-]+)\s+gusting to\s+([\d–-]+)\s+"
        r"(Very Severe Cyclonic Storm|Severe Cyclonic Storm|Cyclonic Storm|"
        r"Deep Depression|Depression|Well Marked Low Pressure Area)",
        flags=re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        points.append({
            "valid_ist": match.group(1),
            "latitude": float(match.group(2)),
            "longitude": float(match.group(3)),
            "wind_kmph": match.group(4).replace("–", "-"),
            "gust_kmph": match.group(5).replace("–", "-"),
            "category": match.group(6),
        })
    return points


@lru_cache(maxsize=1)
def _fetch_latest_advisory_cached() -> dict:
    archive = _get_text(IMD_ARCHIVE_URL).decode("utf-8", errors="replace")
    links = _AdvisoryLinks()
    links.feed(archive)
    advisory_url = next((url for url in links.hrefs if urlparse(url).hostname == "mausam.imd.gov.in"), None)
    if not advisory_url:
        raise RuntimeError("No official IMD cyclone advisory PDF was found in its latest bulletin archive")

    pdf_data = _get_text(advisory_url)
    reader = PdfReader(BytesIO(pdf_data))
    text = "\n".join(page.extract_text() or "" for page in reader.pages[:4])
    compact = " ".join(text.split())

    title_match = re.search(r"(?:Very Severe|Severe|Cyclonic) Cyclonic Storm\s*[―–-]?\s*([A-Za-z]+)", compact, re.IGNORECASE)
    if not title_match:
        title_match = re.search(r"Sub:\s*([^\[]+)", compact, re.IGNORECASE)
    name = title_match.group(1).strip() if title_match else "Current cyclone"

    advisory_match = re.search(r"TROPICAL CYCLONE ADVISORY NO\.\s*(\d+)", compact, re.IGNORECASE)
    issued_match = re.search(r"ISSUED AT\s+(\d{4}\s*UTC OF\s*\d{2}\.\d{2}\.\d{4})", compact, re.IGNORECASE)
    points = _parse_forecast_points(compact)

    track_sentence = re.search(
        r"(Thereafter, it is very likely to move northwestwards and cross Andhra Pradesh.*?\d{4} UTC of \d{2}\.\d{2}\.\d{4}\.)",
        compact,
        re.IGNORECASE,
    )
    if not track_sentence:
        track_sentence = re.search(r"(.{0,180}cross Andhra Pradesh.{0,280})", compact, re.IGNORECASE)

    storm_status = re.search(r"\[(Cyclone (?:Warning|Alert) for [^\]]+?)\]", compact, re.IGNORECASE)
    current = points[0] if points else None
    return {
        "storm_name": name,
        "advisory_number": advisory_match.group(1) if advisory_match else None,
        "issued_at_utc": issued_match.group(1) if issued_match else "See official bulletin",
        "status": storm_status.group(1).strip() if storm_status else (current["category"] if current else "See official bulletin"),
        "current_position": {"latitude": current["latitude"], "longitude": current["longitude"]} if current else None,
        "forecast_track": points,
        "forecast_summary": track_sentence.group(1).strip() if track_sentence else "Open the official bulletin for the full forecast.",
        "source_name": "India Meteorological Department (IMD), RSMC New Delhi",
        "source_url": advisory_url,
        "archive_url": IMD_ARCHIVE_URL,
        "retrieved_from_live_archive": True,
    }


def fetch_latest_advisory() -> dict:
    """Fetch current official source, refreshing the small process cache."""
    _fetch_latest_advisory_cached.cache_clear()
    return _fetch_latest_advisory_cached()
