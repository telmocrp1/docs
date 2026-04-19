"""Filter NAF 9601B companies down to probable laundromats."""
from __future__ import annotations

from . import config


def matches_name(denomination: str) -> bool:
    name = denomination.lower()
    return any(kw in name for kw in config.KEYWORDS)


def matches_effectif(effectif: str | None) -> bool:
    if effectif is None:
        return True
    return effectif.strip().upper() in config.EFFECTIF_ZERO


def is_probable_laverie(denomination: str, effectif: str | None = None) -> bool:
    """Keep the company if keyword OR zero-headcount matches."""
    return matches_name(denomination) or matches_effectif(effectif)
