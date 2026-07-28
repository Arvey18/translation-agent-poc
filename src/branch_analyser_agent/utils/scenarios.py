from __future__ import annotations

from pathlib import Path
from typing import Any

NEW_KEYS_IN_EXISTING_COMPONENT = "new_keys_in_existing_component"


def component_of(file_path: str) -> str:
    """Best-effort component/scope name from a translation file path (parent folder)."""
    parent = Path(file_path).parent
    return parent.name if parent.name and parent.name != "." else Path(file_path).stem


def detect_new_keys_in_existing_component(file_diffs: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Detect NEW_KEYS_IN_EXISTING_COMPONENT: every changed file with a real key/value
    difference is a component's en.json (new keys start in English, before Translator
    generates other locales), already existed in both refs, and the only change is one
    or more added keys - no removed or modified keys, no brand-new files.

    Files git flagged as changed but with no actual key/value difference (for example
    whitespace/formatting-only diffs in another locale file - JSON parsing ignores
    those) are skipped rather than disqualifying the whole match. Returns None if the
    pattern doesn't match.
    """
    if not file_diffs:
        return None

    total_new_keys = 0
    components: set[str] = set()
    new_keys_by_file: dict[str, dict[str, Any]] = {}

    for diff in file_diffs:
        has_real_change = bool(diff["new_keys"] or diff["removed_keys"] or diff["modified_keys"])
        if not has_real_change:
            continue

        if Path(diff["file"]).name != "en.json":
            return None
        if not diff["file_exists_in_source"] or not diff["file_exists_in_target"]:
            return None
        if diff["removed_keys"] or diff["modified_keys"]:
            return None

        total_new_keys += len(diff["new_keys"])
        components.add(component_of(diff["file"]))
        new_keys_by_file[diff["file"]] = diff["new_key_values"]

    if total_new_keys == 0:
        return None

    return {
        "scenario": NEW_KEYS_IN_EXISTING_COMPONENT,
        "scope": "-".join(sorted(components)) if components else "unknown",
        "new_keys_by_file": new_keys_by_file,
        "new_key_count": total_new_keys,
        "requires_translator": True,
    }


__all__ = [
    "NEW_KEYS_IN_EXISTING_COMPONENT",
    "component_of",
    "detect_new_keys_in_existing_component",
]
