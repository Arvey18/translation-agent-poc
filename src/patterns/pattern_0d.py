from __future__ import annotations

from typing import Any

from branch_analyser_agent.tools.analyse_and_branch import classify_new_keys
from translator_agent.tools.deterministic_locales import generate_la_values
from translator_agent.tools.translate_keys import translate_keys


def run_pattern_0d(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Pattern 0D: translation dry-run. Classifies real detected changes between
    source_branch and target_branch (no branch created), then generates a
    translation preview for the detected new keys - no files written, nothing
    committed, nothing pushed.
    """
    classification = classify_new_keys(local_repo_path, source_branch, target_branch, sample_limit)

    if not classification["scenario_detected"]:
        return {
            "ok": classification["ok"],
            "scenario_detected": False,
            "preview": None,
            "message": classification["message"],
        }

    # Translate per source file rather than flattening everything into one dict first -
    # two different components can add a same-named key, and merging them into a single
    # flat dict before translating would let one silently overwrite the other.
    preview: dict[str, dict[str, dict[str, str]]] = {}
    try:
        for file, new_keys in classification["new_keys_by_file"].items():
            preview[file] = translate_keys(new_keys)
            preview[file]["la"] = generate_la_values(new_keys)
            preview[file]["en"] = dict(new_keys)
    except Exception as exc:
        return {
            "ok": False,
            "scenario_detected": True,
            "scenario": classification["scenario"],
            "scope": classification["scope"],
            "preview": None,
            "message": f"Translation dry-run failed: {exc}",
        }

    locale_count = len({locale for locales in preview.values() for locale in locales})

    return {
        "ok": True,
        "scenario_detected": True,
        "scenario": classification["scenario"],
        "scope": classification["scope"],
        "new_key_count": classification["new_key_count"],
        "preview_file_count": len(preview),
        "preview_locale_count": locale_count,
        "preview": preview,
        "message": (
            f"Dry-run translated {classification['new_key_count']} key(s) across "
            f"{len(preview)} file(s) into {locale_count} locale(s) - preview only, "
            "nothing written or committed."
        ),
    }


__all__ = ["run_pattern_0d"]
