from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI
from pydantic import BaseModel

# All 9 known scenario types, described for the model.
# Only NEW_KEYS_IN_EXISTING_COMPONENT has a deterministic validator today (see
# branch_analyser_agent/utils/scenarios.py) - the AI is told about the rest so it can
# name them, but analyse_and_branch will refuse to act on anything unvalidated.
SCENARIO_DESCRIPTIONS = """\
- new_component: a brand new component folder with new locale files appears
- new_keys_in_existing_component: new keys added to a component's en.json file (only en.json, not other locale files), which already existed in both branches, nothing else changed
- english_value_changed: an existing key's value changed in the English/reference locale file
- language_only_value_change: an existing key's value changed in a non-English locale file only, English unchanged
- key_rename_update: an old key was removed and a new key added with equivalent content (a rename)
- key_deletion: one or more keys were removed with no replacement
- component_removal: an entire component's locale files were all deleted
- new_language_onboarding: a brand new locale file appears for an existing component
- language_removal: an entire locale file was deleted for an existing component
- unknown: the change doesn't clearly match any of the above, or matches more than one ambiguously\
"""


class ScenarioClassification(BaseModel):
    scenario: str
    scope: str
    confidence: str
    reasoning: str


def _summarize_for_prompt(file_diffs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Key names/counts only, not full text values - keeps the prompt small and cheap.
    return [
        {
            "file": d["file"],
            "file_exists_in_source": d["file_exists_in_source"],
            "file_exists_in_target": d["file_exists_in_target"],
            "new_key_count": len(d["new_keys"]),
            "removed_key_count": len(d["removed_keys"]),
            "modified_key_count": len(d["modified_keys"]),
            "new_keys_sample": d["new_keys"][:5],
            "removed_keys_sample": d["removed_keys"][:5],
            "modified_keys_sample": d["modified_keys"][:5],
        }
        for d in file_diffs
    ]


def classify_scenario_with_ai(file_diffs: list[dict[str, Any]]) -> dict[str, Any]:
    """AI-led scenario classification from a key-level diff summary.

    This is a candidate classification only. Callers must still confirm it against a
    deterministic detector before acting on it - this function never creates a branch
    or writes anything itself.

    Uses GitHub Models (GITHUB_MODELS_TOKEN) - the same credential and endpoint as
    Translator Agent's translate_keys, since MODEL_API_KEY (Gemini) has no usable
    quota on this project's account.
    """
    token = os.getenv("GITHUB_MODELS_TOKEN", "").strip()
    if not token:
        raise ValueError("GITHUB_MODELS_TOKEN is required for AI scenario classification.")

    base_url = os.getenv("GITHUB_MODELS_BASE_URL", "https://models.github.ai/inference").strip()
    model = os.getenv("GITHUB_MODELS_MODEL", "openai/gpt-4o-mini").strip()

    client = OpenAI(base_url=base_url, api_key=token)
    payload = _summarize_for_prompt(file_diffs)

    schema_hint = (
        '{"scenario": "<one of the known scenario types, exact match>", '
        '"scope": "<short scope label, for example the component name>", '
        '"confidence": "<high|medium|low>", "reasoning": "<one sentence>"}'
    )
    prompt = (
        "You classify a translation repository change into exactly one scenario type.\n\n"
        f"Known scenario types:\n{SCENARIO_DESCRIPTIONS}\n\n"
        "Per-file key-level diff summary (JSON):\n"
        f"{json.dumps(payload)}\n\n"
        "Return the single scenario name (must match one of the known scenario types "
        "exactly) that best fits, a short scope label (for example the component name), "
        "a confidence level (high/medium/low), and one sentence of reasoning.\n\n"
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
    result = ScenarioClassification.model_validate_json(content)
    return result.model_dump()


__all__ = ["classify_scenario_with_ai", "SCENARIO_DESCRIPTIONS"]
