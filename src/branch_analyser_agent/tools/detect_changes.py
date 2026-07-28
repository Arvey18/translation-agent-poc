from __future__ import annotations

from typing import Any

from github_agent.tools.git_diff import git_diff
from github_agent.tools.git_pull import git_pull
from github_agent.utils.git_common import build_git_auth
from shared.translation_files import is_translation_json


def detect_translation_changes(
    local_repo_path: str,
    source_branch: str = "test",
    target_branch: str = "dev",
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Compare source_branch vs target_branch (default test -> dev) for translation changes.

    git_diff itself is generic (any repo, any file type); the translation-file
    filtering below is this tool's own concern, not Git Agent's.
    """
    auth = build_git_auth()

    git_pull(local_repo_path, source_branch, auth)
    git_pull(local_repo_path, target_branch, auth)

    source_ref = f"origin/{source_branch}"
    target_ref = f"origin/{target_branch}"
    diff_result = git_diff(local_repo_path, source_ref, target_ref, auth, sample_limit)

    translation_changed_files = [f for f in diff_result["changed_files"] if is_translation_json(f)]

    return {
        "ok": True,
        "source_branch": source_branch,
        "target_branch": target_branch,
        "source_ref": source_ref,
        "target_ref": target_ref,
        "changed_file_count": diff_result["changed_file_count"],
        "changed_translation_file_count": len(translation_changed_files),
        "sample_changed_files": diff_result["sample_changed_files"],
        "translation_changed_files": translation_changed_files,
        "sample_translation_changed_files": translation_changed_files[: max(1, sample_limit)],
        "shortstat": diff_result["shortstat"],
    }


__all__ = ["detect_translation_changes"]
