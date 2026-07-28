from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_diff(
    local_repo_path: str,
    ref_a: str,
    ref_b: str,
    auth: GitAuth | None = None,
    sample_limit: int = 10,
) -> dict[str, Any]:
    """Diff two refs (for example origin/test..origin/dev): changed files + shortstat.

    Generic file-level diff only - no domain-specific filtering. Callers that care
    about a specific file type (for example translation JSON) filter the result
    themselves.

    Caller is responsible for fetching ref_a/ref_b beforehand (see git_pull).
    """
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()

    changed_files = run_git(repo_path, auth, "diff", "--name-only", f"{ref_a}..{ref_b}").splitlines()
    changed_files = [f for f in changed_files if f.strip()]
    shortstat = run_git(repo_path, auth, "diff", "--shortstat", f"{ref_a}..{ref_b}")

    return {
        "ok": True,
        "ref_a": ref_a,
        "ref_b": ref_b,
        "changed_file_count": len(changed_files),
        "changed_files": changed_files,
        "sample_changed_files": changed_files[: max(1, sample_limit)],
        "shortstat": shortstat,
        "has_changes": len(changed_files) > 0,
    }


__all__ = ["git_diff"]
