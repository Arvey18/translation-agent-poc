from __future__ import annotations

from typing import Any

from tools.branch_analysis.detect_changes import detect_translation_changes


def run_pattern_0b(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 5,
) -> dict[str, Any]:
    """Pattern 0B: compare source_branch vs target_branch, detect whether any
    translation-related change exists. Detection only - no scenario classification
    (that is handled by the separate analyse_and_branch tool).
    """
    detection = detect_translation_changes(local_repo_path, source_branch, target_branch, sample_limit)
    status = "changed" if detection["changed_translation_file_count"] else "no_changes"

    return {
        "ok": True,
        "status": status,
        "source_branch": detection["source_branch"],
        "target_branch": detection["target_branch"],
        "changed_translation_file_count": detection["changed_translation_file_count"],
        "sample_translation_changed_files": detection["sample_translation_changed_files"],
    }


__all__ = ["run_pattern_0b"]
