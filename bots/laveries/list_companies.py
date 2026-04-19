"""Step 1: list every SIREN registered under NAF 9601B on societe.com."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from selectolax.parser import HTMLParser

from . import config
from .scraper import Scraper

SIREN_RE = re.compile(r"/societe/(?P<slug>[a-z0-9\-]+)-(?P<siren>\d{9})\.html")


@dataclass
class CompanyRef:
    siren: str
    denomination: str
    url: str


def _parse_page(html: str) -> list[CompanyRef]:
    tree = HTMLParser(html)
    seen: set[str] = set()
    refs: list[CompanyRef] = []
    for a in tree.css("a[href]"):
        href = a.attributes.get("href") or ""
        m = SIREN_RE.search(href)
        if not m:
            continue
        siren = m.group("siren")
        if siren in seen:
            continue
        seen.add(siren)
        text = (a.text() or "").strip()
        if not text:
            continue
        url = href if href.startswith("http") else f"{config.BASE_URL}{href}"
        refs.append(CompanyRef(siren=siren, denomination=text, url=url))
    return refs


def _has_next_page(html: str, current: int) -> bool:
    tree = HTMLParser(html)
    for a in tree.css("a[href]"):
        text = (a.text() or "").strip().lower()
        href = a.attributes.get("href") or ""
        if text in {"suivant", "suivante", ">", "»"}:
            return True
        if f"page={current + 1}" in href:
            return True
    return False


def fetch_all(
    scraper: Scraper,
    max_pages: int | None = None,
    naf: str = config.NAF_CODE,
) -> list[CompanyRef]:
    all_refs: dict[str, CompanyRef] = {}
    page = 1
    while True:
        params = {"champs": naf, "page": page}
        html = scraper.get(config.SEARCH_URL, params=params)
        page_refs = _parse_page(html)
        if not page_refs:
            break
        for ref in page_refs:
            all_refs.setdefault(ref.siren, ref)
        if not _has_next_page(html, page):
            break
        page += 1
        if max_pages is not None and page > max_pages:
            break
    return list(all_refs.values())


def load_or_fetch(
    cache_path: Path,
    scraper: Scraper,
    max_pages: int | None = None,
    refresh: bool = False,
) -> list[CompanyRef]:
    if cache_path.exists() and not refresh:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return [CompanyRef(**row) for row in data]
    refs = fetch_all(scraper, max_pages=max_pages)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps([asdict(r) for r in refs], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return refs
