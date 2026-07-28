from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from github_agent.utils.git_common import GitAuth, ensure_origin_remote, git_env


def git_clone(repo_source: str, local_repo_path: str, auth: GitAuth | None = None) -> dict[str, Any]:
    """Clone repo_source into local_repo_path if it isn't already a git repo there.

    Reuses an existing clone when possible and heals the origin remote URL either way.
    """
    auth = auth or GitAuth(repo_source=repo_source)
    repo_path = Path(local_repo_path).resolve()
    cloned = False

    if (repo_path / ".git").exists():
        pass
    elif repo_path.exists() and any(repo_path.iterdir()):
        raise RuntimeError(f"local_repo_path exists and is not a git repository: {repo_path}")
    else:
        repo_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["git", *auth.extra_args, "--no-pager", "clone", repo_source, str(repo_path)]
        completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=git_env())
        if completed.returncode != 0:
            stderr = completed.stderr.strip()
            raise RuntimeError(f"git clone failed ({repo_source}): {stderr}")
        cloned = True

    ensure_origin_remote(repo_path, auth)
    return {"ok": True, "repo_path": str(repo_path), "cloned": cloned}


__all__ = ["git_clone"]
