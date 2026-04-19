"""Shared constants for the laveries bot."""
from __future__ import annotations

NAF_CODE = "9601B"

BASE_URL = "https://www.societe.com"
SEARCH_URL = f"{BASE_URL}/cgi-bin/search"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36",
]

MIN_DELAY_SEC = 1.5
MAX_DELAY_SEC = 3.5
REQUEST_TIMEOUT_SEC = 15

KEYWORDS = [
    "laverie",
    "lavomatic",
    "lavomatique",
    "lavematic",
    "wash",
    "speed queen",
    "revolution",
    "lav'",
    "pressing self",
    "self-service",
    "selfservice",
]

EFFECTIF_ZERO = {"NN", "00", ""}
