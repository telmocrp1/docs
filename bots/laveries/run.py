"""Orchestrate the full pipeline and export a single clean CSV."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from . import config
from .enrich_company import CompanyDetails, enrich
from .filter_laveries import is_probable_laverie
from .list_companies import load_or_fetch
from .scraper import Scraper

OUTPUT_DIR = Path(__file__).parent / "output"
LIST_CACHE = OUTPUT_DIR / "companies_list.json"


def compute_trend(history: list[dict]) -> str:
    values = [row["ca"] for row in history[:3]]
    if len(values) < 2:
        return "inconnue"
    recent, previous = values[0], values[1]
    if previous == 0:
        return "inconnue"
    delta = (recent - previous) / previous
    if delta > 0.02:
        return "hausse"
    if delta < -0.02:
        return "baisse"
    return "stable"


def to_row(details: CompanyDetails) -> dict:
    history = details.ca_history
    ca_dernier = history[0]["ca"] if len(history) >= 1 else None
    annee_dernier = history[0]["annee"] if len(history) >= 1 else None
    ca_n_1 = history[1]["ca"] if len(history) >= 2 else None
    ca_n_2 = history[2]["ca"] if len(history) >= 3 else None
    ca_n_3 = history[3]["ca"] if len(history) >= 4 else None

    variation = None
    if ca_dernier is not None and ca_n_1 not in (None, 0):
        variation = round(100 * (ca_dernier - ca_n_1) / ca_n_1, 2)

    return {
        "siren": details.siren,
        "denomination": details.denomination,
        "adresse": details.adresse,
        "code_postal": details.code_postal,
        "ville": details.ville,
        "effectif": details.effectif,
        "date_creation": details.date_creation,
        "ca_dernier": ca_dernier,
        "annee_ca_dernier": annee_dernier,
        "ca_n_1": ca_n_1,
        "ca_n_2": ca_n_2,
        "ca_n_3": ca_n_3,
        "variation_pct": variation,
        "tendance": compute_trend(history),
        "url_fiche": details.url_fiche,
    }


def run(
    max_pages: int | None,
    out_path: Path,
    refresh_list: bool,
    limit: int | None,
) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with Scraper() as scraper:
        refs = load_or_fetch(
            LIST_CACHE,
            scraper=scraper,
            max_pages=max_pages,
            refresh=refresh_list,
        )
        print(f"[list] {len(refs)} entreprises NAF {config.NAF_CODE}")

        if limit:
            refs = refs[:limit]

        rows: list[dict] = []
        for ref in tqdm(refs, desc="enrich"):
            try:
                details = enrich(scraper, siren=ref.siren, fiche_url=ref.url)
            except Exception as e:
                tqdm.write(f"[skip] {ref.siren}: {e}")
                continue

            if not details.denomination:
                details.denomination = ref.denomination

            if not is_probable_laverie(details.denomination, details.effectif):
                continue

            rows.append(to_row(details))

    df = pd.DataFrame(rows)
    for col in ("ca_dernier", "annee_ca_dernier", "ca_n_1", "ca_n_2", "ca_n_3"):
        if col in df.columns:
            df[col] = df[col].astype("Int64")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, sep=";", index=False, encoding="utf-8-sig")
    print(f"[done] {len(df)} laveries \u2192 {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract laveries automatiques (NAF 9601B).")
    parser.add_argument("--max-pages", type=int, default=None, help="Max pages of the search to crawl.")
    parser.add_argument("--out", type=Path, default=OUTPUT_DIR / "laveries_9601B.csv")
    parser.add_argument("--refresh-list", action="store_true", help="Ignore cached companies list.")
    parser.add_argument("--limit", type=int, default=None, help="Enrich at most N companies (debug).")
    args = parser.parse_args()
    run(
        max_pages=args.max_pages,
        out_path=args.out,
        refresh_list=args.refresh_list,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
