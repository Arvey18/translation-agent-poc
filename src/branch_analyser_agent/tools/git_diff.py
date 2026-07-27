from __future__ import annotations

import base64
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TRANSLATION_HINT = re.compile(r"(translation|translations|locale|locales|i18n|lang|message)", re.IGNORECASE)
LANG_FILE = re.compile(r"^[a-z]{2}(-[A-Z]{2})?\.json$")


@dataclass(frozen=True)
class BranchDiffAnalyzeInput:
    local_repo_path: str
    source_branch: str = "test"
    target_branch: str = "dev"
    sample_limit: int = 10


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _build_auth_config(repo_source: str) -> list[str]:
    token = os.getenv("GIT_HTTP_TOKEN", "").strip() or os.getenv("GITHUB_TOKEN", "").strip()
    host = os.getenv("GIT_HTTP_HOST", "").strip()
    if not host and repo_source.startswith("https://github.com/"):
        host = "github.com"
    if not token or not host:
        return []
    if not repo_source.startswith(f"https://{host}/"):
        return []
    basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return ["-c", f"http.https://{host}/.extraheader=AUTHORIZATION: basic {basic}"]


def _run_git(repo_path: Path, auth_config: list[str], *args: str) -> str:
    cmd = ["git", *auth_config, "-C", str(repo_path), "--no-pager", *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=_git_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git command failed ({' '.join(args)}): {stderr}")
    return completed.stdout.strip()


def _is_translation_json(path: str) -> bool:
    if not path.lower().endswith(".json"):
        return False
    name = Path(path).name
    if LANG_FILE.match(name):
        return True
    return bool(TRANSLATION_HINT.search(path))


def analyze_branch_diff(payload: BranchDiffAnalyzeInput) -> dict[str, Any]:
    """Analyze git diff from source branch to target branch (default: test -> dev)."""
    repo_path = Path(payload.local_repo_path).resolve()
    if not (repo_path / ".git").exists():
        raise RuntimeError(f"local_repo_path is not a git repository: {repo_path}")

    repo_source = os.getenv("REPO_SOURCE", "").strip()
    auth_config = _build_auth_config(repo_source)

    _run_git(repo_path, auth_config, "fetch", "origin", payload.source_branch)
    _run_git(repo_path, auth_config, "fetch", "origin", payload.target_branch)

    source_ref = f"origin/{payload.source_branch}"
    target_ref = f"origin/{payload.target_branch}"
    _run_git(repo_path, auth_config, "rev-parse", "--verify", source_ref)
    _run_git(repo_path, auth_config, "rev-parse", "--verify", target_ref)

    changed_files = _run_git(repo_path, auth_config, "diff", "--name-only", f"{source_ref}..{target_ref}").splitlines()
    changed_files = [f for f in changed_files if f.strip()]
    translation_changed_files = [f for f in changed_files if _is_translation_json(f)]
    shortstat = _run_git(repo_path, auth_config, "diff", "--shortstat", f"{source_ref}..{target_ref}")

    return {
        "ok": True,
        "source_branch": payload.source_branch,
        "target_branch": payload.target_branch,
        "source_ref": source_ref,
        "target_ref": target_ref,
        "changed_file_count": len(changed_files),
        "changed_translation_file_count": len(translation_changed_files),
        "sample_changed_files": changed_files[: max(1, payload.sample_limit)],
        "sample_translation_changed_files": translation_changed_files[: max(1, payload.sample_limit)],
        "shortstat": shortstat,
        "can_proceed_analysis": len(changed_files) > 0,
    }

__all__ = ["BranchDiffAnalyzeInput", "analyze_branch_diff"]
