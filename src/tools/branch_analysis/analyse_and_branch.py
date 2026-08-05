from __future__ import annotations

import os
from typing import Any

from tools.branch_analysis.classify_scenario import classify_scenario_with_ai
from tools.branch_analysis.detect_changes import detect_translation_changes
from tools.branch_analysis.key_diff import diff_translation_file_keys
from tools.branch_analysis.utils.branch_naming import format_feature_branch
from tools.branch_analysis.utils.scenarios import (
    NEW_KEYS_IN_EXISTING_COMPONENT,
    detect_new_keys_in_existing_component,
)
from tools.git.git_branch import git_create_branch
from tools.git.git_clone import git_clone
from tools.git.utils.git_common import build_git_auth


def classify_new_keys(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Detect test vs dev changes and classify the scenario. Read-only: does not
    create a branch or write anything - shared by analyse_and_branch (which adds
    branch creation on top) and any caller that needs detection/classification
    without creating a branch.

    This is the entry point for an analysis run, so it ensures the repo is cloned
    (a no-op if it already exists at local_repo_path) before doing anything else.

    Classification is AI-led: the model proposes a scenario from the key-level diff
    (via the configured AI gateway, same credential path as translation generation), then a deterministic
    detector must confirm it before anything acts on it.
    """
    repo_source = os.getenv("REPO_SOURCE", "").strip()
    if not repo_source:
        raise ValueError("REPO_SOURCE is required in .env to access the repository.")
    git_clone(repo_source, local_repo_path)

    detection = detect_translation_changes(local_repo_path, source_branch, target_branch, sample_limit)

    if not detection["changed_translation_file_count"]:
        return {
            "ok": True,
            "scenario_detected": False,
            "detection": detection,
            "message": (
                f"No translation-related changes detected between {source_branch} and {target_branch}."
            ),
        }

    auth = build_git_auth()
    file_diffs = [
        diff_translation_file_keys(local_repo_path, detection["source_ref"], detection["target_ref"], file, auth)
        for file in detection["translation_changed_files"]
    ]

    # AI classification (gate 1) - proposes a scenario; the deterministic detector
    # below (gate 2) must still confirm it before anything acts on it.
    try:
        ai_classification = classify_scenario_with_ai(file_diffs)
    except Exception as exc:
        return {
            "ok": False,
            "scenario_detected": False,
            "message": f"AI scenario classification failed: {exc}",
        }

    if ai_classification["scenario"] != NEW_KEYS_IN_EXISTING_COMPONENT:
        return {
            "ok": True,
            "scenario_detected": False,
            "ai_classification": ai_classification,
            "file_diffs": file_diffs,
            "message": (
                f"AI classified this as '{ai_classification['scenario']}', which doesn't have a "
                "supported detector yet. "
                f"Can you check your changes again in the {target_branch} branch?"
            ),
        }

    classification = detect_new_keys_in_existing_component(file_diffs)

    if classification is None:
        return {
            "ok": True,
            "scenario_detected": False,
            "ai_classification": ai_classification,
            "file_diffs": file_diffs,
            "message": (
                "Deterministic validation did not confirm new_keys_in_existing_component. "
                f"Can you check your changes again in the {target_branch} branch?"
            ),
        }

    return {
        "ok": True,
        "scenario_detected": True,
        "scenario": classification["scenario"],
        "scope": classification["scope"],
        "ai_confidence": ai_classification["confidence"],
        "new_keys_by_file": classification["new_keys_by_file"],
        "new_key_count": classification["new_key_count"],
        "requires_translator": classification["requires_translator"],
        "target_ref": detection["target_ref"],
    }


def analyse_and_branch(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Classify (see classify_new_keys) and - if both gates pass - create the run
    branch using the standard naming format. Stops there: no content is written,
    nothing is committed, pushed, or opened as a PR (that's a separate step).
    """
    classification = classify_new_keys(local_repo_path, source_branch, target_branch, sample_limit)

    if not classification["scenario_detected"]:
        return {
            "ok": classification["ok"],
            "scenario_detected": False,
            "branch_created": False,
            "detection": classification.get("detection"),
            "ai_classification": classification.get("ai_classification"),
            "file_diffs": classification.get("file_diffs"),
            "message": classification["message"],
        }

    branch_name = format_feature_branch(classification["scenario"], classification["scope"])
    branch_result = git_create_branch(local_repo_path, branch_name, classification["target_ref"])

    return {
        "ok": True,
        "scenario_detected": True,
        "scenario": classification["scenario"],
        "scope": classification["scope"],
        "ai_confidence": classification["ai_confidence"],
        "new_keys_by_file": classification["new_keys_by_file"],
        "new_key_count": classification["new_key_count"],
        "requires_translator": classification["requires_translator"],
        "branch_created": True,
        "branch": branch_result["branch"],
        "message": f"Detected {classification['scenario']} ({classification['scope']}). Branch ready: {branch_result['branch']}.",
    }


__all__ = ["classify_new_keys", "analyse_and_branch"]
