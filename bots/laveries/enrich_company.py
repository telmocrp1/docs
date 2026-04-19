"""Step 2: fetch fiche + bilans for a single SIREN and extract CA history."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from selectolax.parser import HTMLParser

from . import config
from .scraper import Scraper

EFFECTIF_RE = re.compile(r"\b(NN|0{1,2}|\d{2})\b")
POSTAL_RE = re.compile(r"\b(\d{5})\b")
YEAR_RE = re.compile(r"(19|20)\d{2}")
AMOUNT_RE = re.compile(r"-?\d[\d\s\u00a0]*")


@dataclass
class CompanyDetails:
    siren: str
    denomination: str = ""
    adresse: str = ""
    code_postal: str = ""
    ville: str = ""
    effectif: str = ""
    date_creation: str = ""
    url_fiche: str = ""
    ca_history: list[dict] = field(default_factory=list)


def _text_of(tree: HTMLParser, selector: str) -> str:
    node = tree.css_first(selector)
    return node.text(strip=True) if node else ""


def _extract_label_value(tree: HTMLParser) -> dict[str, str]:
    """Parses <tr><td>label</td><td>value</td></tr> style fiches."""
    out: dict[str, str] = {}
    for row in tree.css("tr"):
        cells = row.css("td")
        if len(cells) < 2:
            continue
        label = cells[0].text(strip=True).lower()
        value = cells[1].text(strip=True)
        if label:
            out[label] = value
    return out


def _parse_fiche(html: str, siren: str, url: str) -> CompanyDetails:
    tree = HTMLParser(html)
    details = CompanyDetails(siren=siren, url_fiche=url)

    title = _text_of(tree, "h1")
    if title:
        details.denomination = title

    kv = _extract_label_value(tree)
    for key, val in kv.items():
        if "adresse" in key and not details.adresse:
            details.adresse = val
            m = POSTAL_RE.search(val)
            if m:
                details.code_postal = m.group(1)
                tail = val.split(m.group(1), 1)[-1].strip(" ,")
                details.ville = tail
        if "effectif" in key and not details.effectif:
            m = EFFECTIF_RE.search(val)
            details.effectif = m.group(1) if m else val
        if ("cr\u00e9ation" in key or "creation" in key) and not details.date_creation:
            details.date_creation = val
    return details


def _parse_int_amount(raw: str) -> int | None:
    if not raw:
        return None
    cleaned = raw.replace("\u00a0", " ").replace(" ", "").replace(",", ".")
    m = re.match(r"-?\d+(?:\.\d+)?", cleaned)
    if not m:
        return None
    try:
        return int(float(m.group(0)))
    except ValueError:
        return None


def _parse_bilans(html: str) -> list[dict]:
    tree = HTMLParser(html)
    history: list[dict] = []
    for table in tree.css("table"):
        rows = table.css("tr")
        if not rows:
            continue
        header_cells = [c.text(strip=True) for c in rows[0].css("th,td")]
        years = [YEAR_RE.search(c).group(0) for c in header_cells if YEAR_RE.search(c)]
        if not years:
            continue
        for row in rows[1:]:
            cells = row.css("td")
            if not cells:
                continue
            label = cells[0].text(strip=True).lower()
            if "chiffre" in label and "affaires" in label:
                values = [c.text(strip=True) for c in cells[1 : 1 + len(years)]]
                for year, raw in zip(years, values):
                    amount = _parse_int_amount(raw)
                    if amount is not None:
                        history.append({"annee": int(year), "ca": amount})
                break
        if history:
            break
    history.sort(key=lambda r: r["annee"], reverse=True)
    seen: set[int] = set()
    unique: list[dict] = []
    for row in history:
        if row["annee"] in seen:
            continue
        seen.add(row["annee"])
        unique.append(row)
    return unique


def enrich(scraper: Scraper, siren: str, fiche_url: str) -> CompanyDetails:
    html = scraper.get(fiche_url)
    details = _parse_fiche(html, siren=siren, url=fiche_url)

    bilans_url = fiche_url.replace(".html", "") + "/bilans-entreprise.html"
    try:
        bilans_html = scraper.get(bilans_url)
        details.ca_history = _parse_bilans(bilans_html)
    except Exception:
        details.ca_history = []
    return details


def _cli() -> None:
    import json
    import sys
    from dataclasses import asdict

    if len(sys.argv) < 2:
        print("usage: python -m bots.laveries.enrich_company <siren>", file=sys.stderr)
        sys.exit(1)
    siren = sys.argv[1]
    url = f"{config.BASE_URL}/societe/x-{siren}.html"
    with Scraper() as s:
        details = enrich(s, siren=siren, fiche_url=url)
    print(json.dumps(asdict(details), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    _cli()
