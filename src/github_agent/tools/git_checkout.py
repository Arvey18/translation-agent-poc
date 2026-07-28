from __future__ import annotations

from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, run_git


def git_checkout(local_repo_path: str, ref: str, auth: GitAuth | None = None, detach: bool = False) -> dict[str, Any]:
    """Check out an existing branch or ref (optionally detached)."""
    auth = auth or GitAuth()
    repo_path = Path(local_repo_path).resolve()
    args = ["checkout"]
    if detach:
        args.append("--detach")
    args.append(ref)
    run_git(repo_path, auth, *args)
    current = run_git(repo_path, auth, "rev-parse", "--abbrev-ref", "HEAD")
    return {"ok": True, "ref": ref, "detached": detach, "head": current}


__all__ = ["git_checkout"]
