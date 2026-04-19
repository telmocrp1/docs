"""HTTP layer: throttled, retried societe.com fetcher."""
from __future__ import annotations

import random
import time

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from . import config


class ScrapeError(Exception):
    pass


class Scraper:
    def __init__(self) -> None:
        self._client = httpx.Client(
            timeout=config.REQUEST_TIMEOUT_SEC,
            follow_redirects=True,
            headers={"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "Scraper":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=8),
        retry=retry_if_exception_type((httpx.TransportError, ScrapeError)),
    )
    def _get(self, url: str, params: dict | None = None) -> str:
        headers = {"User-Agent": random.choice(config.USER_AGENTS)}
        resp = self._client.get(url, params=params, headers=headers)
        if resp.status_code in (429, 503):
            raise ScrapeError(f"blocked status {resp.status_code} on {url}")
        resp.raise_for_status()
        return resp.text

    def get(self, url: str, params: dict | None = None) -> str:
        html = self._get(url, params=params)
        time.sleep(random.uniform(config.MIN_DELAY_SEC, config.MAX_DELAY_SEC))
        return html
