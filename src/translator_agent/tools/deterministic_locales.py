from __future__ import annotations

from typing import Any


def generate_la_values(new_key_values: dict[str, Any]) -> dict[str, str]:
    """la.json is a deterministic test locale: every value equals its own key,
    never a real translation and never AI-generated. The actual English text is
    ignored entirely - only the key names matter here.
    """
    return {key: key for key in new_key_values}


__all__ = ["generate_la_values"]
