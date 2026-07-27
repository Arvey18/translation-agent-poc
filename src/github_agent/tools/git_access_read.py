from __future__ import annotations

import base64
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from github_agent.config import load_dotenv_if_present


TRANSLATION_HINT = re.compile(r"(translation|translations|locale|locales|i18n|lang|message)", re.IGNORECASE)
LANG_FILE = re.compile(r"^[a-z]{2}(-[A-Z]{2})?\.json$")


@dataclass(frozen=True)
class GitAccessReadInput:
    repo_source: str
    local_repo_path: str
    target_branch: str = "dev"
    sample_limit: int = 5


def _build_auth_config(repo_source: str) -> list[str]:
    # Prefer explicit git token, fallback to generic GitHub token.
    token = os.getenv("GIT_HTTP_TOKEN", "").strip() or os.getenv("GITHUB_TOKEN", "").strip()
    host = os.getenv("GIT_HTTP_HOST", "").strip()
    if not host and repo_source.startswith("https://github.com/"):
        host = "github.com"
    if not token or not host:
        return []
    if not repo_source.startswith(f"https://{host}/"):
        return []
    # Keep token out of URL/process args and pass a per-command auth header.
    basic = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    return ["-c", f"http.https://{host}/.extraheader=AUTHORIZATION: basic {basic}"]


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    # Prevent interactive prompts (Git Credential Manager / terminal prompts) in agent runs.
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _run_git(repo_path: Path, auth_config: list[str], *args: str) -> str:
    # Single helper for all git calls to keep behavior and error messages consistent.
    cmd = ["git", *auth_config, "-C", str(repo_path), "--no-pager", *args]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=_git_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git command failed ({' '.join(args)}): {stderr}")
    return completed.stdout.strip()


def _clone_if_needed(repo_source: str, local_repo_path: Path, auth_config: list[str]) -> None:
    # Reuse existing clone when possible; only clone on first run.
    if (local_repo_path / ".git").exists():
        return
    if local_repo_path.exists() and any(local_repo_path.iterdir()):
        raise RuntimeError(f"local_repo_path exists and is not a git repository: {local_repo_path}")
    local_repo_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", *auth_config, "--no-pager", "clone", repo_source, str(local_repo_path)]
    completed = subprocess.run(cmd, capture_output=True, text=True, check=False, env=_git_env())
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"git clone failed ({repo_source}): {stderr}")


def _ensure_origin_remote(repo_path: Path, auth_config: list[str], repo_source: str) -> None:
    # Auto-heal origin remote when local repo exists but remote is missing/wrong.
    existing = subprocess.run(
        ["git", *auth_config, "-C", str(repo_path), "--no-pager", "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=False,
        env=_git_env(),
    )
    if existing.returncode != 0:
        _run_git(repo_path, auth_config, "remote", "add", "origin", repo_source)
        return

    current_url = existing.stdout.strip()
    if current_url != repo_source:
        _run_git(repo_path, auth_config, "remote", "set-url", "origin", repo_source)


def _is_translation_json(path: str) -> bool:
    if not path.lower().endswith(".json"):
        return False
    name = Path(path).name
    if LANG_FILE.match(name):
        return True
    return bool(TRANSLATION_HINT.search(path))


def git_access_read(payload: GitAccessReadInput) -> dict[str, Any]:
    # Pattern 0A: open/refresh repository in read-only flow and discover translation files.
    repo_path = Path(payload.local_repo_path).resolve()
    auth_config = _build_auth_config(payload.repo_source)
    _clone_if_needed(payload.repo_source, repo_path, auth_config)
    _ensure_origin_remote(repo_path, auth_config, payload.repo_source)

    _run_git(repo_path, auth_config, "fetch", "origin", payload.target_branch)
    _run_git(repo_path, auth_config, "checkout", "--detach", f"origin/{payload.target_branch}")

    all_json = _run_git(repo_path, auth_config, "ls-files", "*.json").splitlines()
    translation_files = [p for p in all_json if _is_translation_json(p)]

    return {
        "ok": True,
        "branch": payload.target_branch,
        "checked_out_ref": f"origin/{payload.target_branch}",
        "file_count": len(translation_files),
        "sample_files": translation_files[: max(1, payload.sample_limit)],
    }


def git_access_read_tool(
    repo_source: str,
    local_repo_path: str,
    target_branch: str = "dev",
    sample_limit: int = 5,
) -> dict[str, Any]:
    """ADK tool wrapper for Pattern 0A."""
    load_dotenv_if_present()
    return git_access_read(
        GitAccessReadInput(
            repo_source=repo_source,
            local_repo_path=local_repo_path,
            target_branch=target_branch,
            sample_limit=sample_limit,
        )
    )
