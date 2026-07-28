from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI
from pydantic import BaseModel

from translator_agent.utils.locales import TARGET_LOCALES


class LocaleValue(BaseModel):
    locale: str
    value: str


class KeyTranslation(BaseModel):
    key: str
    translations: list[LocaleValue]


class TranslationResponse(BaseModel):
    keys: list[KeyTranslation]


def translate_keys(
    new_key_values: dict[str, str],
    target_locales: list[str] | None = None,
) -> dict[str, dict[str, str]]:
    """Generate translations for each new English key across target locales.

    Uses GitHub Models (GITHUB_MODELS_TOKEN) - a separate, narrowly-scoped credential
    from MODEL_API_KEY, used only for translation generation.

    Read-only: returns an in-memory payload {locale: {key: translated_value}}.
    Never writes files itself - see write_json_keys for that.
    """
    if not new_key_values:
        return {}

    locales = target_locales or list(TARGET_LOCALES)

    token = os.getenv("GITHUB_MODELS_TOKEN", "").strip()
    if not token:
        raise ValueError("GITHUB_MODELS_TOKEN is required for translation generation.")

    base_url = os.getenv("GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference").strip()
    model = os.getenv("GITHUB_MODELS_MODEL", "openai/gpt-4o-mini").strip()

    client = OpenAI(base_url=base_url, api_key=token)

    schema_hint = (
        '{"keys": [{"key": "<key name>", "translations": '
        '[{"locale": "<locale code>", "value": "<translated text>"}, ...]}, ...]}'
    )
    prompt = (
        "You are translating UI text keys from English into multiple target locales "
        "for a software product.\n\n"
        f"Target locale codes: {', '.join(locales)}\n\n"
        "English key/value pairs to translate (JSON):\n"
        f"{json.dumps(new_key_values)}\n\n"
        "Rules:\n"
        "- Translate the value naturally for each locale, respecting normal tone and "
        "conventions for that language - do not translate word-for-word if that reads "
        "unnaturally.\n"
        "- Preserve any placeholders/variables in the English value exactly as-is "
        "(for example {name}, %s, {{count}}) - do not translate or reformat them.\n"
        "- For right-to-left locales (ar, he, fa, ur), do not add directional marks "
        "unless the English source already contains them.\n"
        "- Keep well-known brand/product/technical terms in English if that is normal "
        "convention for the locale.\n"
        "- Return a translation for every key, for every target locale listed above.\n\n"
        f"Respond with ONLY valid JSON matching exactly this shape, no other text:\n{schema_hint}"
    )

    # No explicit temperature - some models (reasoning-family, for example gpt-5-mini)
    # only support their default value and reject any override.
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    parsed = TranslationResponse.model_validate_json(content)

    result: dict[str, dict[str, str]] = {locale: {} for locale in locales}
    for key_translation in parsed.keys:
        for locale_value in key_translation.translations:
            if locale_value.locale in result:
                result[locale_value.locale][key_translation.key] = locale_value.value

    return result


__all__ = ["translate_keys"]
