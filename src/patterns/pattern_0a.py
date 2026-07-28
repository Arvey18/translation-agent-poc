from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.tools.git_checkout import git_checkout
from github_agent.tools.git_clone import git_clone
from github_agent.utils.git_common import build_git_auth
from github_agent.tools.git_pull import git_pull
from shared.translation_files import list_translation_files


def run_pattern_0a(
    repo_source: str,
    local_repo_path: str,
    target_branch: str = "dev",
    sample_limit: int = 5,
) -> dict[str, Any]:
    """Pattern 0A: open/refresh repository read-only and discover translation files."""
    auth = build_git_auth(repo_source)

    git_clone(repo_source, local_repo_path, auth)
    git_pull(local_repo_path, target_branch, auth)
    git_checkout(local_repo_path, f"origin/{target_branch}", auth, detach=True)

    files = list_translation_files(Path(local_repo_path).resolve(), auth)

    return {
        "ok": True,
        "branch": target_branch,
        "checked_out_ref": f"origin/{target_branch}",
        "file_count": len(files),
        "sample_files": files[: max(1, sample_limit)],
    }


__all__ = ["run_pattern_0a"]
