"""Offline smoke test: feed fixture HTML into the pipeline and check the CSV.

Run with:  python -m bots.laveries.test_offline
"""
from __future__ import annotations

import csv
from pathlib import Path
from unittest.mock import patch

from . import run as run_mod
from .scraper import Scraper

SEARCH_HTML = """
<html><body>
<a href="/societe/laverie-du-port-123456789.html">LAVERIE DU PORT</a>
<a href="/societe/speed-queen-paris-234567890.html">SPEED QUEEN PARIS</a>
<a href="/societe/pressing-durand-345678901.html">PRESSING DURAND SARL</a>
<a href="/societe/wash-and-go-456789012.html">WASH AND GO</a>
</body></html>
"""

FICHE_LAVERIE = """
<html><body>
<h1>LAVERIE DU PORT</h1>
<table>
  <tr><td>Adresse</td><td>12 RUE DU PORT 13001 MARSEILLE</td></tr>
  <tr><td>Effectif</td><td>NN</td></tr>
  <tr><td>Date de cr\u00e9ation</td><td>2015-03-14</td></tr>
</table>
</body></html>
"""

FICHE_SPEED = """
<html><body>
<h1>SPEED QUEEN PARIS</h1>
<table>
  <tr><td>Adresse</td><td>5 AVENUE DE LA REPUBLIQUE 75011 PARIS</td></tr>
  <tr><td>Effectif</td><td>00</td></tr>
  <tr><td>Date de cr\u00e9ation</td><td>2019-07-01</td></tr>
</table>
</body></html>
"""

FICHE_PRESSING = """
<html><body>
<h1>PRESSING DURAND SARL</h1>
<table>
  <tr><td>Adresse</td><td>3 RUE DE LYON 69003 LYON</td></tr>
  <tr><td>Effectif</td><td>11</td></tr>
  <tr><td>Date de cr\u00e9ation</td><td>2001-01-10</td></tr>
</table>
</body></html>
"""

FICHE_WASH = """
<html><body>
<h1>WASH AND GO</h1>
<table>
  <tr><td>Adresse</td><td>10 RUE DE RIVOLI 75004 PARIS</td></tr>
  <tr><td>Effectif</td><td>01</td></tr>
  <tr><td>Date de cr\u00e9ation</td><td>2020-05-20</td></tr>
</table>
</body></html>
"""

BILANS_LAVERIE = """
<html><body>
<table>
  <tr><th>Poste</th><th>2023</th><th>2022</th><th>2021</th></tr>
  <tr><td>Chiffre d'affaires</td><td>85 000</td><td>72 000</td><td>60 000</td></tr>
</table>
</body></html>
"""

BILANS_SPEED = """
<html><body>
<table>
  <tr><th>Poste</th><th>2023</th><th>2022</th></tr>
  <tr><td>Chiffre d'affaires</td><td>120 000</td><td>135 000</td></tr>
</table>
</body></html>
"""

BILANS_WASH = """
<html><body>
<table>
  <tr><th>Poste</th><th>2023</th><th>2022</th></tr>
  <tr><td>Chiffre d'affaires</td><td>45 000</td><td>44 500</td></tr>
</table>
</body></html>
"""

RESPONSES = {
    "cgi-bin/search": SEARCH_HTML,
    "laverie-du-port-123456789.html": FICHE_LAVERIE,
    "laverie-du-port-123456789/bilans-entreprise.html": BILANS_LAVERIE,
    "speed-queen-paris-234567890.html": FICHE_SPEED,
    "speed-queen-paris-234567890/bilans-entreprise.html": BILANS_SPEED,
    "pressing-durand-345678901.html": FICHE_PRESSING,
    "pressing-durand-345678901/bilans-entreprise.html": "<html></html>",
    "wash-and-go-456789012.html": FICHE_WASH,
    "wash-and-go-456789012/bilans-entreprise.html": BILANS_WASH,
}


def fake_get(self: Scraper, url: str, params: dict | None = None) -> str:
    if params and "champs" in params and params.get("page", 1) > 1:
        return "<html></html>"
    for key, html in RESPONSES.items():
        if key in url:
            return html
    return "<html></html>"


def main() -> None:
    out_dir = Path(__file__).parent / "output"
    cache = out_dir / "companies_list.json"
    csv_path = out_dir / "laveries_9601B.csv"
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in (cache, csv_path):
        if p.exists():
            p.unlink()

    with patch.object(Scraper, "get", fake_get):
        run_mod.run(
            max_pages=1,
            out_path=csv_path,
            refresh_list=True,
            limit=None,
        )

    assert csv_path.exists(), "CSV not written"
    with csv_path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))

    by_name = {r["denomination"]: r for r in rows}

    assert "LAVERIE DU PORT" in by_name, f"missing LAVERIE DU PORT in {list(by_name)}"
    assert "SPEED QUEEN PARIS" in by_name
    assert "WASH AND GO" in by_name
    assert "PRESSING DURAND SARL" not in by_name, "pressing with headcount should be excluded"

    laverie = by_name["LAVERIE DU PORT"]
    assert laverie["ca_dernier"] == "85000", laverie
    assert laverie["annee_ca_dernier"] == "2023", laverie
    assert laverie["ca_n_1"] == "72000"
    assert laverie["ca_n_2"] == "60000"
    assert laverie["tendance"] == "hausse", laverie
    assert float(laverie["variation_pct"]) > 15

    speed = by_name["SPEED QUEEN PARIS"]
    assert speed["tendance"] == "baisse", speed
    assert speed["effectif"] == "00"

    wash = by_name["WASH AND GO"]
    assert wash["tendance"] == "stable", wash

    print("\n[offline smoke OK] \u2192", csv_path)
    print(f"  rows: {len(rows)}")
    for r in rows:
        print(
            f"  - {r['siren']} {r['denomination']:25s}"
            f" ca={r['ca_dernier'] or '-':>8s} trend={r['tendance']}"
        )


if __name__ == "__main__":
    main()
